// Render an Open Design motion composition (HTML with a GSAP master timeline in window.__timelines)
// to an MP4, frame by frame, with headless Chrome and ffmpeg. Deterministic: each frame is a seek.
//
//   google-chrome --headless=new --remote-debugging-port=9350 --user-data-dir=/tmp/rc about:blank &
//   node --experimental-websocket render.mjs <folder with index.html or file.html> out.mp4 [fps=30] [port=9350]
//
// The page's folder is served on a local port so fonts and assets load as they do in Open Design.
// The soundtrack (<audio id="soundtrack">) is muxed in, trimmed to the film, with a short fade out.
import fs from "fs";
import http from "http";
import path from "path";
import {spawn} from "child_process";

const [,, input, out = "out.mp4", fpsArg = "30", portArg = "9350"] = process.argv;
if (!input) { console.error("usage: render.mjs <html file or folder> <out.mp4> [fps] [chrome port]"); process.exit(2); }
const FPS = +fpsArg, W = 1920, H = 1080;
const file = fs.statSync(input).isDirectory() ? path.join(input, fs.existsSync(path.join(input, "index.html")) ? "index.html" : "example.html") : input;
const root = path.dirname(path.resolve(file));
const TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".ttf": "font/ttf", ".woff2": "font/woff2",
  ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".json": "application/json"};
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(new URL(req.url, "http://x").pathname));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, {"Content-Type": TYPES[path.extname(p)] || "application/octet-stream"}); fs.createReadStream(p).pipe(res);
}).listen(0, "127.0.0.1");
await new Promise(r => server.on("listening", r));
const url = `http://127.0.0.1:${server.address().port}/${path.basename(file)}`;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const tab = await (await fetch(`http://127.0.0.1:${portArg}/json/new?about:blank`, {method: "PUT"})).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl); let id = 0; const P = {};
const send = (m, p = {}) => new Promise(r => { const i = ++id; P[i] = r; ws.send(JSON.stringify({id: i, method: m, params: p})); });
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && P[d.id]) P[d.id](d.result || d.error); };
await new Promise(r => ws.onopen = r);
const js = async e => { const r = await send("Runtime.evaluate", {expression: e, awaitPromise: true, returnByValue: true});
  if (r?.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails).slice(0, 300)); return r?.result?.value; };

await send("Emulation.setDeviceMetricsOverride", {width: W, height: H, deviceScaleFactor: 1, mobile: false});
await send("Page.navigate", {url}); await sleep(1500);
await js(`document.fonts.ready.then(() => true)`); await sleep(800);
const info = await js(`(() => { const T = window.__timelines || {}, tl = T.main || Object.values(T)[0];
  if (!tl) return null; window.__TL = tl; tl.pause(0);
  const a = document.querySelector("#soundtrack"); if (a) { a.muted = true; a.pause(); }
  return {duration: tl.duration(), audio: a ? a.getAttribute("src") : null, audioDur: a ? +a.dataset.duration || null : null}; })()`);
if (!info) { console.error("no GSAP timeline in window.__timelines"); process.exit(1); }
const dur = info.audioDur ? Math.min(info.duration, info.audioDur) || info.duration : info.duration;
const frames = Math.round(dur * FPS);
console.log(`${path.basename(file)}: ${dur.toFixed(2)} s at ${FPS} fps = ${frames} frames${info.audio ? ", audio " + info.audio : ", silent"}`);

const audio = info.audio && fs.existsSync(path.join(root, info.audio)) ? path.join(root, info.audio) : null;
const args = ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-"];
if (audio) args.push("-i", audio, "-map", "0:v", "-map", "1:a", "-af", `afade=t=out:st=${Math.max(0, dur - 0.6)}:d=0.6`, "-c:a", "aac", "-b:a", "192k");
args.push("-t", String(dur), "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out);
const ff = spawn("ffmpeg", args, {stdio: ["pipe", "inherit", "inherit"]});

const t0 = Date.now();
for (let i = 0; i < frames; i++) {
  await js(`(window.__TL.seek(${i / FPS}, false), new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))`);
  const s = await send("Page.captureScreenshot", {format: "jpeg", quality: 95, clip: {x: 0, y: 0, width: W, height: H, scale: 1}});
  if (!ff.stdin.write(Buffer.from(s.data, "base64"))) await new Promise(r => ff.stdin.once("drain", r));
  if (i % FPS === 0) process.stdout.write(`\r${(i / FPS).toFixed(0)} / ${dur.toFixed(0)} s`);
}
ff.stdin.end();
await new Promise(r => ff.on("close", r));
console.log(`\rdone: ${out} (${((Date.now() - t0) / 1000).toFixed(0)} s to render)`);
await fetch(`http://127.0.0.1:${portArg}/json/close/${tab.id}`).catch(() => {});
server.close(); process.exit(0);
