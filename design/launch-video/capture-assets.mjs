// Capture the product shots in assets/ from the made-up demo data, at 2x (3840x2160 screens and crops).
// Needs a demo world from tools/showcase/make_demo.py served on 127.0.0.1:8811, and headless Chrome:
//   node --experimental-websocket capture-assets.mjs <world dir> assets <chrome debugging port>
import fs from "fs";
const [,, WORLD, OUT, PORT] = process.argv;
const TOKEN = fs.readFileSync(WORLD + "/data/sessionpulse/token", "utf8").trim();
const sleep = ms => new Promise(r => setTimeout(r, ms));
const t = await (await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, {method: "PUT"})).json();
const ws = new WebSocket(t.webSocketDebuggerUrl); let id = 0; const P = {};
const send = (m, p = {}) => new Promise(r => { const i = ++id; P[i] = r; ws.send(JSON.stringify({id: i, method: m, params: p})); });
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && P[d.id]) P[d.id](d.result || d.error); };
await new Promise(r => ws.onopen = r);
const js = async e => { const r = await send("Runtime.evaluate", {expression: e, awaitPromise: true, returnByValue: true}); if (r?.exceptionDetails) console.log("ERR", JSON.stringify(r.exceptionDetails).slice(0, 400)); return r?.result?.value; };
const shot = async (n, clip) => { const p = {format: "png", captureBeyondViewport: true}; if (clip) p.clip = {...clip, scale: 1};
  const s = await send("Page.captureScreenshot", p); fs.writeFileSync(`${OUT}/${n}.png`, Buffer.from(s.data, "base64")); };
const el = async (sel, pad = 0) => js(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return null; e.scrollIntoView({block: "center"}); const r = e.getBoundingClientRect();
  return {x: r.left + scrollX - ${pad}, y: r.top + scrollY - ${pad}, width: r.width + ${2 * pad}, height: r.height + ${2 * pad}}; })()`);
const crop = async (n, sel, pad = 0) => { const c = await el(sel, pad); await sleep(400); if (c) await shot(n, c); else console.log("missing", sel); };
await send("Emulation.setDeviceMetricsOverride", {width: 1920, height: 1080, deviceScaleFactor: 2, mobile: false});
await send("Page.navigate", {url: `http://127.0.0.1:8811/?token=${TOKEN}`}); await sleep(3500);
await js(`localStorage.clear(); setTheme("dark"); setSide(false, false); true`);
const page = async (h) => { await js(`location.hash = "${h}"; scrollTo(0, 0); true`); await sleep(2200); };
await page("#/"); await shot("screen-overview");
await crop("card-next-up", ".need.hero"); await crop("panel-needs-you", '[data-k="needs"]');
await crop("card-handoff", ".hcard"); await crop("panel-pick-up", '[data-k="pickup"]'); await crop("row-stats", "#ov-stats");
await page("#/brief"); await js(`setTab("day"); true`); await sleep(1200); await js(`scrollTo(0,0); true`); await shot("screen-brief-today");
await crop("panel-goals", '[data-k="goals"]'); await crop("card-morning-brief", ".dig"); await crop("panel-today", '[data-k="today"]');
await page("#/brain"); await sleep(1500); await shot("screen-brain"); await crop("panel-brain-graph", '[data-k="graph"]');
await page("#/tasks/board"); await shot("screen-tasks-board");
await js(`setTheme("jarvis"); true`); await page("#/"); await shot("screen-overview-jarvis");
process.exit(0);
