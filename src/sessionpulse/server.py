"""The dashboard's HTTP server.

Transcripts contain everything typed into Claude Code, so the server:
  * binds to 127.0.0.1 only;
  * rejects any Host header other than 127.0.0.1/localhost, which stops
    DNS-rebinding pages in your browser from reading it (any port, so an SSH
    tunnel such as -L 18765:127.0.0.1:8765 works);
  * needs a token (from <data_dir>/token). Open /?token=… once, via
    `sessionpulse open` or the panel menu, and it is kept as an HttpOnly,
    SameSite=Strict cookie, so other local users and other sites can't read it.
"""
import hmac
import json
import shutil
import subprocess
import threading
from datetime import date
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__, brief, config, followups, reader, todos

COOKIE = "sessionpulse"

DENIED = b"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Session Pulse</title><link rel="icon" href="/brand/favicon.svg">
<body style="margin:0;min-height:100vh;background:#090c12;color:#eef0f2;font:15px system-ui,sans-serif">
<main style="max-width:640px;margin:0 auto;padding:10vh 16px 32px">
<img src="/brand/session-pulse-none-animated.svg" alt="" style="width:100%;height:auto;border-radius:14px;display:block">
<h1 style="font-size:20px;margin:28px 0 8px">Session Pulse needs its access link</h1>
<p style="color:#8695a5;margin:0">Open the dashboard from the panel icon, or run
<code style="color:#eef0f2">sessionpulse open</code> in a terminal.</p></main>"""


SPEAK_MAX = 600  # characters per line of the briefing


def speaker():
    """The system's speech service (speech-dispatcher), if installed. Chrome on Linux offers only online voices,
    so the briefing is spoken here instead, on this machine, and the text never leaves it."""
    return shutil.which("spd-say")


def piper_voice(cfg):
    """(piper, model, sample rate) when a Piper voice is configured and installed, else None.
    Piper is a separate program (GPL); Session Pulse only runs it."""
    model = Path(cfg.voice_model).expanduser() if cfg.voice_model else None
    if not model or not model.is_file():
        return None
    exe = cfg.piper_command or shutil.which("piper") or str(Path.home() / ".local/share/piper-venv/bin/piper")
    if not (shutil.which(exe) or Path(exe).is_file()):
        return None
    try:
        rate = int(json.loads(Path(str(model) + ".json").read_text())["audio"]["sample_rate"])
    except (OSError, ValueError, KeyError, TypeError):
        rate = 22050
    return exe, model, rate


def player(rate):
    """A command that plays raw 16-bit mono audio from stdin."""
    for name, args in (("pw-play", ["--rate", str(rate), "--channels", "1", "--format", "s16", "-"]),
                       ("paplay", ["--raw", f"--rate={rate}", "--format=s16le", "--channels=1"]),
                       ("aplay", ["-q", "-r", str(rate), "-f", "S16_LE", "-c", "1", "-t", "raw"])):
        exe = shutil.which(name)
        if exe:
            return [exe, *args]
    return None


_playing, _play_lock = [], threading.Lock()  # the line being spoken, so Stop can end it


def can_speak(cfg):
    return bool((piper_voice(cfg) and player(22050)) or speaker())


def speak(cfg, text):
    """Say one line and return when it has been spoken (or stopped)."""
    voice = piper_voice(cfg)
    play_cmd = voice and player(voice[2])
    if not play_cmd:
        subprocess.run([speaker(), "-w", "-l", "en", "-t", "male1", "-r", "-5", "-p", "-15", "--", text],
                       capture_output=True, timeout=120)
        return
    synth = subprocess.Popen([voice[0], "-m", str(voice[1]), "--output-raw"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    play = subprocess.Popen(play_cmd, stdin=synth.stdout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    synth.stdout.close()
    with _play_lock:
        _playing[:] = [synth, play]
    try:
        synth.stdin.write(text.encode())
        synth.stdin.close()
    except BrokenPipeError:
        pass
    try:
        play.wait(timeout=120)
    except subprocess.TimeoutExpired:
        play.kill()
    synth.wait()


def hush():
    with _play_lock:
        for p in _playing:
            if p.poll() is None:
                p.kill()
        _playing.clear()
    if speaker():
        subprocess.run([speaker(), "-C"], capture_output=True, timeout=10)


def make_handler(cfg: config.Config, tok: str):
    def local_host(value):
        name, _, port = (value or "").rpartition(":")
        return name in ("127.0.0.1", "localhost") and port.isdigit()

    page = resources.files("sessionpulse").joinpath("static/dashboard.html").read_bytes()
    # Illustrations and the favicon: public (the sign-in page shows one), and only these files.
    brand = {f.name: f.read_bytes() for f in resources.files("sessionpulse").joinpath("static/brand").iterdir()
             if f.name.endswith(".svg")}

    class Handler(BaseHTTPRequestHandler):
        server_version = "SessionPulse"

        def log_message(self, *a):
            pass

        def send(self, code, body, ctype, headers=(), cache="no-store"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def authed(self):
            c = SimpleCookie(self.headers.get("Cookie", ""))
            got = c[COOKIE].value if COOKIE in c else ""
            return hmac.compare_digest(got.encode(), tok.encode())

        def do_GET(self):
            if not local_host(self.headers.get("Host")):
                return self.send(421, b"wrong host", "text/plain")
            url = urlparse(self.path)
            if url.path.startswith("/brand/"):
                name = url.path.removeprefix("/brand/")
                if name not in brand:
                    return self.send(404, b"not found", "text/plain")
                return self.send(200, brand[name], "image/svg+xml", cache="max-age=86400")
            given = parse_qs(url.query).get("token", [""])[0]
            if given:
                if not hmac.compare_digest(given.encode(), tok.encode()):
                    return self.send(403, DENIED, "text/html; charset=utf-8")
                cookie = f"{COOKIE}={tok}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"
                return self.send(303, b"", "text/plain", [("Set-Cookie", cookie), ("Location", "/")])
            if not self.authed():
                return self.send(403, DENIED, "text/html; charset=utf-8")
            if url.path == "/api/data":
                with reader.lock:
                    data = reader.snapshot(cfg)
                data["followups"] = {"enabled": cfg.followups, **followups.status,
                                     "week": followups.usage_totals(cfg, 7), "failing": len(followups.failing(cfg))}
                ids = {s["id"] for s in data["sessions"]}
                data["briefs"] = {k: v for k, v in followups.load_briefs(cfg).items() if k in ids}
                data["version"] = __version__
                data["call_me"] = cfg.call_me
                data["speech"] = can_speak(cfg)
                data["brief_chat"] = {"enabled": cfg.brief_chat, "model": cfg.brief_model,
                                      "suggestions": brief.SUGGESTIONS}
                return self.send(200, json.dumps(data).encode(), "application/json")
            if url.path == "/api/chats":
                return self.send(200, json.dumps(brief.load_chats(cfg)).encode(), "application/json")
            if url.path == "/api/excerpt":
                return self.excerpt(parse_qs(url.query))
            if url.path == "/api/export":
                return self.export(parse_qs(url.query))
            if url.path in ("/", "/index.html"):
                return self.send(200, page, "text/html; charset=utf-8")
            self.send(404, b"not found", "text/plain")

        def excerpt(self, q):
            """A few turns of a session's transcript around one turn: where a follow-up came from."""
            sid, uuid = q.get("session", [""])[0], q.get("uuid", [""])[0]
            if not sid or not uuid or len(sid) > 64 or len(uuid) > 64:
                return self.send(400, b'{"error": "session and uuid are required"}', "application/json")
            with reader.lock:
                sess = next((s for s in reader.snapshot(cfg)["sessions"] if s["id"] == sid), None)
            try:
                turns = followups.excerpt(sess["transcript"], uuid) if sess and sess.get("transcript") else None
            except OSError:
                turns = None
            if turns is None:
                return self.send(404, b'{"error": "that part of the transcript is gone"}', "application/json")
            return self.send(200, json.dumps({"session": sid, "project": sess.get("project"), "cwd": sess.get("cwd"),
                                              "turns": turns}).encode(), "application/json")

        def export(self, q):
            """The to-do list as a file to save (it's only formatted here, never sent anywhere)."""
            fmt, status = q.get("format", ["md"])[0], q.get("status", ["open"])[0]
            project = q["project"][0] if q.get("project") else None
            try:
                body = todos.export(todos.load(cfg), fmt, project, status)
            except ValueError as exc:
                return self.send(400, json.dumps({"error": str(exc)}).encode(), "application/json")
            ctype = {"md": "text/markdown", "csv": "text/csv", "json": "application/json"}[fmt]
            name = f"sessionpulse-todos-{date.today().isoformat()}.{fmt}"
            return self.send(200, body.encode(), f"{ctype}; charset=utf-8",
                             [("Content-Disposition", f'attachment; filename="{name}"')])

        def do_POST(self):
            # Writes need, on top of the cookie: a JSON content type (a plain cross-site
            # form can't send one without a CORS preflight, which we never answer) and,
            # when the browser sends one, an Origin equal to the address the request
            # went to, so another local page (e.g. 127.0.0.1:3000) can't post here.
            if not local_host(self.headers.get("Host")):
                return self.send(421, b"wrong host", "text/plain")
            if not self.authed():
                return self.send(403, b"forbidden", "text/plain")
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{self.headers.get('Host')}":
                return self.send(403, b"bad origin", "text/plain")
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                return self.send(415, b"expected application/json", "text/plain")
            path = urlparse(self.path).path
            if path not in ("/api/todos", "/api/speak", "/api/ask"):
                return self.send(404, b"not found", "text/plain")
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if not 0 < n <= 16384:
                return self.send(413, b"bad length", "text/plain")
            if path == "/api/speak":
                return self.speak(self.rfile.read(n))
            if path == "/api/ask":
                return self.ask(self.rfile.read(n))
            try:
                items = todos.apply(cfg, json.loads(self.rfile.read(n)))
            except ValueError as exc:
                return self.send(400, json.dumps({"error": str(exc)}).encode(), "application/json")
            self.send(200, json.dumps(items).encode(), "application/json")

        def speak(self, raw):
            """{"text": "..."} speaks one line and answers when it's done; {"stop": true} cancels."""
            if not can_speak(cfg):
                return self.send(501, b'{"error": "no voice: set voice_model (Piper) or install speech-dispatcher"}', "application/json")
            try:
                body = json.loads(raw)
            except ValueError:
                body = None
            if isinstance(body, dict) and body.get("stop"):
                hush()
                return self.send(200, b"{}", "application/json")
            text = body.get("text") if isinstance(body, dict) else None
            if not isinstance(text, str) or not text.strip() or len(text) > SPEAK_MAX:
                return self.send(400, b'{"error": "text: 1 to 600 characters"}', "application/json")
            speak(cfg, " ".join(text.split()))
            return self.send(200, b"{}", "application/json")

        def ask(self, raw):
            """{"question": "..."} answers from your sessions and to-dos (one `claude -p` call);
            {"clear": true} forgets the conversation."""
            try:
                body = json.loads(raw)
            except ValueError:
                body = None
            if not isinstance(body, dict):
                return self.send(400, b'{"error": "expected an object"}', "application/json")
            if body.get("clear"):
                brief.clear_chats(cfg)
                return self.send(200, b"[]", "application/json")
            if not cfg.brief_chat:
                return self.send(403, b'{"error": "Brief chat is off: set brief_chat = true in config.toml"}',
                                 "application/json")
            with reader.lock:
                snap = reader.snapshot(cfg)
            try:
                entry = brief.ask(cfg, snap, body.get("question"))
            except ValueError as exc:
                return self.send(400, json.dumps({"error": str(exc)}).encode(), "application/json")
            except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
                code = 409 if "already answering" in str(exc) else 502
                return self.send(code, json.dumps({"error": str(exc)[:400]}).encode(), "application/json")
            return self.send(200, json.dumps(entry).encode(), "application/json")

    return Handler


def make_server(cfg: config.Config):
    return ThreadingHTTPServer(("127.0.0.1", cfg.port), make_handler(cfg, config.token(cfg)))


def open_url(cfg: config.Config):
    return f"{cfg.url}/?token={config.token(cfg)}"
