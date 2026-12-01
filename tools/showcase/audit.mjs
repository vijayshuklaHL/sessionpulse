// UI audit screenshots from the demo server (made-up data only).
// Usage: node --experimental-websocket audit.mjs <world dir> <out dir> <cdp port> [only]
// Start the demo server and headless Chrome as run.sh does; shots cover desktop and phone, dark and light,
// and print any horizontal overflow.
import fs from "fs";
import path from "path";

const [,, WORLD, OUT, PORT] = process.argv;
let ONLY = process.argv[5];
const BASE = "http://127.0.0.1:8811";
const TOKEN = fs.readFileSync(path.join(WORLD, "data/sessionpulse/token"), "utf8").trim();
const sleep = ms => new Promise(r => setTimeout(r, ms));
fs.mkdirSync(OUT, {recursive: true});
const t = await (await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, {method: "PUT"})).json();
const ws = new WebSocket(t.webSocketDebuggerUrl);
let id = 0; const P = {};
const send = (m, p = {}) => new Promise(r => { const i = ++id; P[i] = r; ws.send(JSON.stringify({id: i, method: m, params: p})); });
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && P[d.id]) P[d.id](d.result || d.error); };
await new Promise(r => ws.onopen = r);
const js = async e => { const r = await send("Runtime.evaluate", {expression: e, awaitPromise: true, returnByValue: true});
  if (r?.exceptionDetails) console.log("JS error:", JSON.stringify(r.exceptionDetails).slice(0, 300)); return r?.result?.value; };

await send("Page.enable");
await send("Page.addScriptToEvaluateOnNewDocument", {source: `(() => { const f = window.fetch.bind(window);
  window.fetch = async (...a) => { const r = await f(...a); if (!String(a[0]).includes("/api/data") || !r.ok) return r;
    const j = await r.json(); j.followups = {enabled: true, running: false, last_error: null,
      last_run: new Date(Date.now() - 120e3).toISOString()}; return new Response(JSON.stringify(j), {headers: {"Content-Type": "application/json"}}); }; })()`});

const sizes = {desk: [1440, 900, false], phone: [390, 844, true]};
async function shot(name, size, theme, setup, full = false) {
  if (ONLY && !name.includes(ONLY)) return;
  const [w, h, mobile] = sizes[size];
  await send("Emulation.setDeviceMetricsOverride", {width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile});
  await js(`closeWhy?.(); DISMISSING = null; document.documentElement.dataset.theme = "${theme}"; true`);
  await sleep(300);
  const msg = await js(`(async () => { ${setup} })()`);
  if (msg) console.log(name, msg);
  await sleep(700);
  let params = {format: "png"};
  if (full) {
    const m = await send("Page.getLayoutMetrics");
    params = {format: "png", captureBeyondViewport: true,
      clip: {x: 0, y: 0, width: w, height: Math.min(m.cssContentSize.height, 9000), scale: 1}};
  }
  const s = await send("Page.captureScreenshot", params);
  const file = path.join(OUT, `${name}-${size}-${theme}.png`);
  fs.writeFileSync(file, Buffer.from(s.data, "base64"));
  const overflow = await js(`document.documentElement.scrollWidth - innerWidth`);
  console.log("wrote", path.basename(file), overflow > 0 ? `HORIZONTAL OVERFLOW ${overflow}px` : "");
}

await send("Emulation.setDeviceMetricsOverride", {width: 1440, height: 900, deviceScaleFactor: 1, mobile: false});
await send("Page.navigate", {url: `${BASE}/?token=${TOKEN}`});
await sleep(3000);
await js(`clearInterval(TIMER); true`);  // no refreshes while a shot is set up

const go = (hash, extra = "") => `location.hash = ${JSON.stringify(hash)}; await new Promise(r => setTimeout(r, 300)); scrollTo(0, 0); ${extra}`;
const liveWithBrief = `DATA.sessions.filter(s => isLive(s) && DATA.briefs[s.id])[0]?.id || DATA.sessions.find(s => DATA.briefs[s.id]).id`;
const session = `const id = ${liveWithBrief}; location.hash = "#/session/" + id; await new Promise(r => setTimeout(r, 300)); scrollTo(0, 0);`;
const dismiss = go("#/tasks/list", `const i = DATA.todos.find(i => i.source === "session" && isOpen(i)); askDismiss(i.id);
  document.querySelector('[data-reason]').closest("li").scrollIntoView({block: "center"});`);
const why = go("#/", `openWhy(DATA.todos.find(i => i.evidence && isOpen(i)).id);
  await new Promise(r => setTimeout(r, 200)); document.querySelector("[data-excerpt]")?.click();
  await new Promise(r => setTimeout(r, 800));`);

if (ONLY === "matrix") {  // the sizes from the Open Design handoff: overflow check plus a screenshot each
  const M = {"360x800": [360, 800, true], "390x844": [390, 844, true], "430x932": [430, 932, true], "600x960": [600, 960, true],
    "820x1180": [820, 1180, true], "1024x768": [1024, 768, false], "1366x768": [1366, 768, false], "1440x900": [1440, 900, false], "1920x1080": [1920, 1080, false]};
  Object.assign(sizes, M);
  const pages = {overview: go("#/"), session: session, board: go("#/tasks/review"), analytics: go("#/analytics")};
  const keep = ONLY; ONLY = undefined;
  for (const size of Object.keys(M)) for (const [name, setup] of Object.entries(pages)) await shot(`m-${name}`, size, "dark", setup);
  ONLY = keep; process.exit(0);
}
for (const theme of ["dark", "light"]) {
  await shot("1-overview", "desk", theme, go("#/"), true);
  await shot("3-session", "desk", theme, session, true);
}
await shot("2-sessions", "desk", "dark", go("#/sessions"), true);
await shot("4-tasks-list", "desk", "dark", go("#/tasks/list"));
await shot("5-tasks-board", "desk", "dark", go("#/tasks/board"), true);
await shot("5-tasks-review", "desk", "dark", go("#/tasks/review"));
await shot("6-analytics", "desk", "dark", go("#/analytics"), true);
await shot("6-analytics", "phone", "dark", go("#/analytics"), true);
await shot("7-settings", "desk", "dark", go("#/settings"));
await shot("8-dismiss", "desk", "dark", dismiss);
await shot("9-why", "desk", "dark", why);
await shot("1-overview", "phone", "dark", go("#/"), true);
await shot("3-session", "phone", "dark", session, true);
await shot("5-tasks-board", "phone", "dark", go("#/tasks/board"));
await shot("9-why", "phone", "dark", why);
process.exit(0);
