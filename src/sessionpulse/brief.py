"""Brief: ask Claude about your own work.

A question is answered by one `claude -p` call (with every tool turned off) that sees a compact
context pack built here: the sessions in the range the question asks about (project, when, hours,
what was asked, which tools ran, and the follow-up summary when there is one), your to-dos, and
time per day. Transcripts are never sent. Secrets in the text are masked first.

Answers cite sessions as [s:<id8>] and to-dos as [t:<id>]; only ids that were in the pack are kept,
so a link never points at something made up. Suggested changes come back as actions the page shows
as buttons; nothing changes until you click one.
"""
import json
import os
import re
import secrets
import threading
from datetime import date, datetime, timedelta

from . import followups, goals, todos

PACK_CHARS = 90_000     # about 25k tokens of context
HISTORY = 4             # earlier questions and answers sent along, for follow-ups
KEEP = 200              # exchanges kept in chats.json
QUESTION_MAX = 2000
ANSWER_MAX = 12_000

SYSTEM = """You are the assistant inside Session Pulse, a local dashboard of a developer's Claude Code \
sessions. Answer questions about their work: what got done, what is open or blocked, where time went, \
what to do next, standups, weekly reviews and plans.

Use only the data in the message. It lists sessions (with an id like s:1a2b3c4d), to-dos (t:<id>), \
the developer's goals for the week (g:<id>) and hours per day. If the data doesn't show something, say so plainly; never invent work, numbers or dates. \
Session summaries were written by a model from the transcript, so treat them as summaries, not quotes.

Cite what you rely on inline as [s:1a2b3c4d], [t:d003] or [g:ab12cd34], using ids from the data only.

Write for a busy developer: short, specific, plain English, no hype, no exclamation marks. Lead with the \
answer. Use short paragraphs or "- " bullets and **bold** for a few key words; no headings, tables or code \
fences unless asked. Dates as "Mon 30 Nov". Keep it under about 250 words unless asked for more.

When the answer naturally suggests a change, add it to "actions" (at most 3): {"type": "add_task", "text": ..., \
"project": ...} for a new to-do, {"type": "done_task", "id": "<t: id without the prefix>"} for one the data \
shows is finished, {"type": "add_goal", "text": ..., "project": ...} for a goal this week (only when asked \
about goals or plans; short, outcome-shaped, reachable in a week), or {"type": "done_goal", "id": "<g: id \
without the prefix>"} for a goal the data shows is met. Otherwise leave "actions" empty."""

SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "actions": {"type": "array", "maxItems": 3, "items": {
            "type": "object",
            "properties": {"type": {"type": "string", "enum": ["add_task", "done_task", "add_goal", "done_goal"]},
                           "text": {"type": "string"}, "project": {"type": "string"}, "id": {"type": "string"}},
            "required": ["type"]}},
    },
    "required": ["answer", "actions"],
}

SUGGESTIONS = ("What did I get done today?", "Write my standup for today.", "What's blocked, and on what?",
               "Where did my time go this week?", "What should I do first tomorrow?",
               "Summarize my week for a review.")

_busy = threading.Lock()
_file_lock = threading.Lock()


# ---------- the range a question asks about ----------
def span(question, today=None):
    """(first day, last day, label) for the question: today, yesterday, this/last week, this/last month,
    "last N days"; two weeks when it doesn't say."""
    today = today or date.today()
    q = question.lower()
    monday = today - timedelta(days=today.weekday())
    if m := re.search(r"\b(?:last|past) (\d{1,3}) days?\b", q):
        n = max(1, min(int(m.group(1)), 365))
        return today - timedelta(days=n - 1), today, f"the last {n} days"
    if "yesterday" in q:
        d = today - timedelta(days=1)
        return d, d, "yesterday"
    if "last week" in q:
        return monday - timedelta(days=7), monday - timedelta(days=1), "last week"
    if "last month" in q:
        end = today.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end, "last month"
    if "this month" in q or "month" in q:
        return today.replace(day=1), today, "this month"
    if re.search(r"\b(week|weekly|standup|retro|review)\b", q) and "today" not in q:
        return min(monday, today - timedelta(days=6)), today, "the last 7 days"
    if re.search(r"\b(today|tonight|this morning|tomorrow|now|right now)\b", q):
        return today - timedelta(days=1), today, "today and yesterday"
    return today - timedelta(days=13), today, "the last 14 days"


# ---------- the context pack ----------
def _day(stamp):
    try:
        return datetime.fromisoformat(stamp).astimezone().date()
    except (TypeError, ValueError):
        return None


def _short(text, n):
    text = " ".join(todos.redact(str(text or "")).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _when(stamp):
    try:
        return datetime.fromisoformat(stamp).astimezone().strftime("%a %d %b %H:%M")
    except (TypeError, ValueError):
        return "?"


def _project(p):
    return (p or "").rsplit("/", 1)[-1] or "(no project)"


def pack(cfg, snap, question, today=None, rng=None):
    """The text Claude sees, and what it holds: {"text", "sessions": {id8: id}, "tasks": {id}, "goals": {id},
    "range"}. `rng` = (first, last, label) overrides the range read from the question."""
    first, last, label = rng or span(question, today)
    today = today or date.today()
    briefs = followups.load_briefs(cfg)
    want = re.findall(r"[a-z0-9][a-z0-9._-]{2,}", question.lower())

    def in_range(s):
        a, b = _day(s.get("start")), _day(s.get("end") or s.get("start"))
        return a and b and a <= last and b >= first

    sessions = [s for s in snap.get("sessions", []) if in_range(s)]
    # A project named in the question: its sessions go first, so they survive the size limit.
    sessions.sort(key=lambda s: (not any(w in (s.get("project") or "").lower() for w in want),
                                 -(datetime.fromisoformat(s["end"]).timestamp() if s.get("end") else 0)))
    out = [f"Today is {today.strftime('%a %d %b %Y')}. The question is about {label} "
           f"({first.strftime('%a %d %b')} to {last.strftime('%a %d %b')})."]
    if cfg.call_me:
        out.append(f"The developer likes to be called {cfg.call_me}.")

    # hours per day per project, from the sessions in range
    per = {}
    for s in sessions:
        for d, h in (s.get("hours_by_day") or {}).items():
            dd = _day(d + "T12:00:00") if len(d) == 10 else _day(d)
            if dd and first <= dd <= last and h:
                per.setdefault(dd, {}).setdefault(_project(s.get("project")), 0)
                per[dd][_project(s.get("project"))] += h
    if per:
        out.append("\n## Hours with Claude per day")
        for d in sorted(per):
            parts = ", ".join(f"{p} {h:.1f}h" for p, h in sorted(per[d].items(), key=lambda x: -x[1]))
            out.append(f"{d.strftime('%a %d %b')}: {sum(per[d].values()):.1f}h ({parts})")

    # to-dos: all open ones, and the ones finished in range
    items = todos.load(cfg)
    open_ = [i for i in items if todos.is_open(i)]
    done = [i for i in items if i.get("done_at") and (d := _day(i["done_at"])) and first <= d <= last]
    tasks = {}

    def task_line(i):
        tasks[i["id"]] = i
        bits = [f"t:{i['id']}", _project(i.get("project"))]
        if i.get("kind") and i["kind"] != "task":
            bits.append(i["kind"])
        if i.get("status"):
            bits.append("to review" if i["status"] == todos.DETECTED else i["status"])
        if i.get("doing"):
            bits.append("in progress")
        if i.get("done_at"):
            bits.append("done " + _when(i["done_at"]))
        else:
            bits.append("added " + _when(i.get("created")))
        line = f"- [{' · '.join(bits)}] {_short(i.get('text'), 200)}"
        if i.get("detail"):
            line += f" ({_short(i['detail'], 160)})"
        return line

    tail, goal_ids = [], set()
    G = goals.current(cfg, today)
    last_week = goals.week_of(today - timedelta(weeks=1))
    for title, gs in ((f"Goals for this week ({G['week']}, from {G['start']})", G["goals"]),
                      ("Last week's goals", [g for g in goals.load(cfg) if g.get("week") == last_week])):
        if gs:
            tail.append(f"\n## {title}")
            for g in gs:
                goal_ids.add(g["id"])
                bits = [f"g:{g['id']}"] + ([_project(g["project"])] if g.get("project") else [])
                bits.append("done " + _when(g["done_at"]) if g.get("done_at") else "not done yet")
                tail.append(f"- [{' · '.join(bits)}] {_short(g['text'], 200)}")
    if not G["goals"]:
        tail.append("\n## Goals for this week\n(none set)")
    if open_:
        tail.append(f"\n## Open to-dos ({len(open_)})")
        tail += [task_line(i) for i in sorted(open_, key=lambda i: i.get("created") or "", reverse=True)[:80]]
    if done:
        tail.append(f"\n## To-dos finished in range ({len(done)})")
        tail += [task_line(i) for i in sorted(done, key=lambda i: i["done_at"], reverse=True)[:60]]

    # sessions, newest first, until the pack is full
    used = {}
    budget = PACK_CHARS - sum(map(len, out)) - sum(map(len, tail)) - 400
    lines = [f"\n## Sessions in range ({len(sessions)})"]
    for s in sessions:
        sid = s["id"][:8]
        tools = ", ".join(f"{k} {v}" for k, v in sorted((s.get("tool_names") or {}).items(), key=lambda x: -x[1])[:6])
        block = [f"### s:{sid} · {_project(s.get('project'))} · {_when(s.get('start'))} to {_when(s.get('end'))}"
                 f" · {s.get('hours') or 0:.1f}h · {s.get('prompts') or 0} prompts · {s.get('state') or 'ended'}"]
        if s.get("title"):
            block.append(f"title: {_short(s['title'], 120)}")
        block.append(f"first ask: {_short(s.get('first_prompt'), 240)}")
        if s.get("last_prompt") and s.get("last_prompt") != s.get("first_prompt"):
            block.append(f"last ask: {_short(s['last_prompt'], 240)}")
        if tools:
            block.append(f"tools: {tools}")
        b = (briefs.get(s["id"]) or {}).get("brief") or {}
        if b.get("goal"):
            block.append(f"summary goal: {_short(b['goal'], 200)}")
        for k in ("done", "open"):
            if b.get(k):
                block.append(f"summary {k}: " + "; ".join(_short(x, 140) for x in b[k][:8]))
        for k in ("blocked", "next"):
            if b.get(k):
                block.append(f"summary {k}: {_short(b[k], 200)}")
        text = "\n".join(block)
        if len(text) + 1 > budget:
            lines.append(f"(… {len(sessions) - len(used)} older sessions left out for size)")
            break
        budget -= len(text) + 1
        lines.append(text)
        used[sid] = s["id"]
    if not sessions:
        lines.append("(no sessions in this range)")
    text = "\n".join(out + lines + tail)
    projects = {_project(p): p for p in (x.get("project") for x in [*snap.get("sessions", []), *items]) if p}
    return {"text": text, "sessions": used, "tasks": set(tasks), "goals": goal_ids, "range": label, "projects": projects,
            "first": first.isoformat(), "last": last.isoformat()}


# ---------- asking ----------
def _chats_path(cfg):
    return cfg.data / "chats.json"


def load_chats(cfg):
    try:
        c = json.loads(_chats_path(cfg).read_text())
        return c if isinstance(c, list) else []
    except (OSError, ValueError):
        return []


def _save_chats(cfg, chats):
    cfg.data.mkdir(parents=True, exist_ok=True)
    tmp = _chats_path(cfg).with_suffix(".tmp")
    tmp.write_text(json.dumps(chats[-KEEP:], indent=1))
    os.chmod(tmp, 0o600)
    os.replace(tmp, _chats_path(cfg))


def clear_chats(cfg):
    with _file_lock:
        _save_chats(cfg, [])


REF = re.compile(r"\[(s|t|g):([A-Za-z0-9]{2,12})\]")


def clean_answer(answer, pk):
    """The answer with citations of unknown ids removed, and the ones it used."""
    refs = {"sessions": {}, "tasks": [], "goals": []}

    def keep(m):
        kind, ident = m.group(1), m.group(2)
        if kind == "s" and ident[:8] in pk["sessions"]:
            refs["sessions"][ident[:8]] = pk["sessions"][ident[:8]]
            return f"[s:{ident[:8]}]"
        for k, have, name in (("t", pk["tasks"], "tasks"), ("g", pk.get("goals", ()), "goals")):
            if kind == k and ident in have:
                if ident not in refs[name]:
                    refs[name].append(ident)
                return m.group(0)
        return ""
    text = REF.sub(keep, str(answer or ""))[:ANSWER_MAX].strip()
    return re.sub(r"[ \t]+([.,;:])", r"\1", re.sub(r"[ \t]{2,}", " ", text)), refs


def clean_actions(actions, pk):
    out = []
    for a in actions if isinstance(actions, list) else []:
        if not isinstance(a, dict):
            continue
        if a.get("type") == "add_task" and isinstance(a.get("text"), str) and a["text"].strip():
            proj = _short(a.get("project"), 200)  # Claude sees short names: map back to the full project
            out.append({"type": "add_task", "text": _short(a["text"], todos.MAX_TEXT),
                        "project": pk.get("projects", {}).get(_project(proj), proj) or None})
        elif a.get("type") == "done_task" and str(a.get("id", "")).removeprefix("t:") in pk["tasks"]:
            out.append({"type": "done_task", "id": str(a["id"]).removeprefix("t:")})
        elif a.get("type") == "add_goal" and isinstance(a.get("text"), str) and a["text"].strip():
            proj = _short(a.get("project"), 200)
            out.append({"type": "add_goal", "text": _short(a["text"], goals.MAX_TEXT),
                        "project": pk.get("projects", {}).get(_project(proj), proj) or None})
        elif a.get("type") == "done_goal" and str(a.get("id", "")).removeprefix("g:") in pk.get("goals", ()):
            out.append({"type": "done_goal", "id": str(a["id"]).removeprefix("g:")})
    return out[:3]


def ask(cfg, snap, question, run=None, today=None):
    """Answer one question and keep the exchange. `run` stands in for claude in tests.
    Raises ValueError for a bad question and RuntimeError when claude fails or one is already running."""
    question = " ".join(str(question or "").split())
    if not question or len(question) > QUESTION_MAX:
        raise ValueError(f"ask a question of 1 to {QUESTION_MAX} characters")
    if not _busy.acquire(blocking=False):
        raise RuntimeError("already answering a question")
    try:
        pk = pack(cfg, snap, question, today)
        history = load_chats(cfg)[-HISTORY:]
        prompt = [pk["text"]]
        if history:
            prompt.append("\n## Earlier in this conversation")
            for h in history:
                prompt.append(f"Q: {_short(h.get('q'), 400)}\nA: {_short(h.get('a'), 1200)}")
        prompt.append(f"\n## Question\n{todos.redact(question)}")
        usage = {}
        out = (run or _claude(cfg, usage))("\n".join(prompt))
        answer, refs = clean_answer(out.get("answer"), pk)
        if not answer:
            raise RuntimeError("claude returned an empty answer")
        entry = {"id": secrets.token_hex(4), "q": question, "a": answer, "at": datetime.now().astimezone().isoformat(timespec="seconds"),
                 "refs": refs, "actions": clean_actions(out.get("actions"), pk), "range": pk["range"],
                 "used": {"sessions": len(pk["sessions"]), "tasks": len(pk["tasks"]), "chars": len(pk["text"])},
                 "model": cfg.brief_model,
                 "tokens": sum(int(usage.get(k) or 0) for k in followups.USAGE_KEYS),
                 "ms": int(usage.get("ms") or 0)}
        with _file_lock:
            chats = load_chats(cfg)
            chats.append(entry)
            _save_chats(cfg, chats)
        return entry
    finally:
        _busy.release()


def _claude(cfg, usage):
    return lambda p: followups.ask_claude(cfg, p, system=SYSTEM, schema=SCHEMA, usage=usage,
                                          model=cfg.brief_model, ledger="brief")


def mark_applied(cfg, where, ident, index):
    """Remember that suggestion `index` of a chat answer (where="chat", ident = its id or time) or of a
    digest (where="day"|"week", ident = its key) was used, so its button stays done after a reload."""
    if not isinstance(index, int) or not 0 <= index < 3:
        raise ValueError("index: 0 to 2")
    with _file_lock:
        if where == "chat":
            items = load_chats(cfg)
            hit = next((c for c in items if ident in (c.get("id"), c.get("at"))), None)
        elif where in DIGESTS:
            items = load_digests(cfg)
            hit = next((d for d in items.get(where, []) if d.get("key") == ident), None)
        else:
            raise ValueError("where: chat, day or week")
        if hit is None:
            raise ValueError("no such answer")
        if index not in hit.setdefault("applied", []):
            hit["applied"].append(index)
        (_save_chats if where == "chat" else _save_digests)(cfg, items)
    return hit


# ---------- the morning brief and the week in review ----------
DIGESTS = ("day", "week")
KEEP_DIGESTS = {"day": 14, "week": 8}
_digest_locks = {k: threading.Lock() for k in DIGESTS}


def _digests_path(cfg):
    return cfg.data / "digests.json"


def load_digests(cfg):
    try:
        d = json.loads(_digests_path(cfg).read_text())
        return {k: [x for x in d.get(k, []) if isinstance(x, dict)] for k in DIGESTS} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_digests(cfg, d):
    cfg.data.mkdir(parents=True, exist_ok=True)
    tmp = _digests_path(cfg).with_suffix(".tmp")
    tmp.write_text(json.dumps({k: d.get(k, [])[-KEEP_DIGESTS[k]:] for k in DIGESTS}, indent=1))
    os.chmod(tmp, 0o600)
    os.replace(tmp, _digests_path(cfg))


def digest_key(kind, today=None):
    today = today or date.today()
    return today.isoformat() if kind == "day" else goals.week_of(today)


def latest_digests(cfg):
    """The newest morning brief and week in review, each with "fresh": written for today / this week."""
    d, out = load_digests(cfg), {}
    for k in DIGESTS:
        if d.get(k):
            out[k] = {**d[k][-1], "fresh": d[k][-1].get("key") == digest_key(k)}
    return out


def _digest_ask(kind, today):
    if kind == "day":
        back = 3 if today.weekday() == 0 else 1  # on Monday, look back over the weekend to Friday
        first = today - timedelta(days=back)
        label = "since Friday" if back == 3 else "since yesterday"
        q = (f"Write my morning brief for {today.strftime('%a %d %b')}. Use these parts, each starting with its title "
             f"in bold on a line of its own: **{label.capitalize()}** (one or two sentences on what got done), "
             "**Open and blocked** (\"- \" bullets, most important first, say what each is waiting on), "
             "**Top 3 for today** (a numbered list 1. 2. 3., each with a short reason, taking this week's goals into "
             "account). Under 220 words. Suggest to-dos only for clear gaps.")
        return (first, today, label), q
    monday = goals.week_start(today)
    q = (f"Write my week in review for the week of {monday.strftime('%a %d %b')} (so far, if the week isn't over). "
         "Use these parts, each starting with its title in bold on a line of its own: **Shipped** (\"- \" bullets of "
         "what got done), **Where the time went** (hours by project, biggest first), **Goals** (each goal for this week: "
         "hit, partly or missed, with the evidence; if none were set, say so in one line), **Carry over** "
         "(\"- \" bullets of what is still open for next week). Under 300 words.")
    return (monday, today, "this week"), q


def write_digest(cfg, snap, kind, run=None, today=None, force=False):
    """Write (or return the already written) morning brief ("day") or week in review ("week")."""
    if kind not in DIGESTS:
        raise ValueError("kind: day or week")
    today = today or date.today()
    key = digest_key(kind, today)
    have = load_digests(cfg).get(kind, [])
    if have and have[-1].get("key") == key and not force:
        return {**have[-1], "fresh": True}
    if not _digest_locks[kind].acquire(blocking=False):
        raise RuntimeError("already writing it")
    try:
        rng, q = _digest_ask(kind, today)
        pk = pack(cfg, snap, q, today, rng)
        usage = {}
        out = (run or _claude(cfg, usage))(pk["text"] + f"\n\n## Request\n{q}")
        text, refs = clean_answer(out.get("answer"), pk)
        if not text:
            raise RuntimeError("claude returned an empty brief")
        entry = {"key": key, "kind": kind, "text": text, "refs": refs, "actions": clean_actions(out.get("actions"), pk),
                 "at": datetime.now().astimezone().isoformat(timespec="seconds"), "range": pk["range"],
                 "used": {"sessions": len(pk["sessions"]), "tasks": len(pk["tasks"])}, "model": cfg.brief_model,
                 "tokens": sum(int(usage.get(k) or 0) for k in followups.USAGE_KEYS), "ms": int(usage.get("ms") or 0)}
        with _file_lock:
            d = load_digests(cfg)
            d[kind] = [x for x in d.get(kind, []) if x.get("key") != key] + [entry]
            _save_digests(cfg, d)
        return {**entry, "fresh": True}
    finally:
        _digest_locks[kind].release()
