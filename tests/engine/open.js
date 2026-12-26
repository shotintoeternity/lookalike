// node tests/engine/open.js safari|ios|android|chrome|edge|firefox [folder for pictures]
// (run tests/device/make.py, and tests/engine/make.py build/engine, first)
// Opens the two test pages in the browser as a person would, with no driver, and the pages send their results back.
// HEADLESS=1 opens no window. ios needs a started simulator, android a started emulator or a connected phone with Chrome.
const fs = require("fs"), http = require("http"), os = require("os"), path = require("path"), { spawn, execFileSync } = require("child_process");
const { report, row } = require("./report.js");
const [which, pictures] = process.argv.slice(2), root = path.join(__dirname, "../.."), dirs = { device: path.join(root, "build/device"), engine: path.join(root, "build/engine") };
const data = JSON.parse(fs.readFileSync(path.join(dirs.engine, "data.json"), "utf8")), sleep = ms => new Promise(r => setTimeout(r, ms));
const WAIT = { ios: 240, android: 420 }[which] || 120, apple = which === "safari" || which === "ios";
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lookalike-open-")), here = process.platform;
const APPS = { chrome: { win32: "C:/Program Files/Google/Chrome/Application/chrome.exe", darwin: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", linux: "google-chrome" },
  edge: { win32: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", darwin: "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", linux: "microsoft-edge" },
  firefox: { win32: "C:/Program Files/Mozilla Firefox/firefox.exe", darwin: "/Applications/Firefox.app/Contents/MacOS/firefox", linux: "firefox" } };
const send = "const send = x => fetch('/done' + location.pathname, { method: 'POST', body: JSON.stringify(x) });";
const pages = {
  // The page people open on their own device, plus a line that sends its result back.
  "/device/": () => fs.readFileSync(path.join(dirs.device, "index.html"), "utf8") + `<script>{ ${send} const wait = setInterval(() => { const t = document.getElementById("title").textContent; if (t !== "Testing this device") { clearInterval(wait); send({ title: t, code: document.getElementById("code").textContent, rows: [...document.querySelectorAll("#out > div")].map(d => [d.querySelector("dt").textContent, d.querySelector("b").textContent]) }); } }, 200); }</script>`,
  "/engine/": () => `<!doctype html><meta charset=utf-8><title>engine</title><body lang=en>Measuring<script>${fs.readFileSync(path.join(__dirname, "measure.js"), "utf8")}
    ${send} (async () => { const d = await (await fetch("data.json")).json(); const got = { ua: navigator.userAgent, page: [], canvas: [] };
      for (const f of d.fonts) { got.page.push(...await measure({ ...d, fonts: [f] })); ${which === "android" ? "" : "got.canvas.push(...await measure({ ...d, fonts: [f], canvas: true }));"} } send(got); })().catch(e => send({ error: String(e) }));</script>` };
const TYPES = { ".html": "text/html", ".json": "application/json", ".woff2": "font/woff2", ".ttf": "font/ttf" };
let waiting = {}, child;
const server = http.createServer((q, r) => {
  const url = new URL(q.url, "http://localhost").pathname;
  if (q.method === "POST") { const parts = []; q.on("data", d => parts.push(d)).on("end", () => { r.end(); if (url === `/done/${waiting.name}/`) waiting.done(JSON.parse(Buffer.concat(parts))); }); return; }
  if (url === `/${waiting.name}/`) { waiting.next = which === "ios" ? Date.now() + 100000 : Infinity; waiting.came = true; }  // it has the page, so wait; an iPhone can still lose it
  if (pages[url]) return r.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }).end(pages[url]());
  const [, dir, name] = url.split("/"), f = dirs[dir] && name && path.join(dirs[dir], path.basename(name));
  if (!f || !fs.existsSync(f)) return r.writeHead(404).end();
  r.writeHead(200, { "Content-Type": TYPES[path.extname(f)] || "text/plain" }); fs.createReadStream(f).pipe(r);
});
const run = (f, ...a) => execFileSync(f, a, { stdio: ["ignore", "pipe", "inherit"], maxBuffer: 1 << 26, timeout: 90000 });
function open(url) {
  if (which === "safari") return run("open", "-a", "Safari", url);
  if (which === "ios") return run("xcrun", "simctl", "openurl", "booted", url);
  if (which === "android") return run("adb", "shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url, "com.android.chrome");
  const app = process.env.BROWSER || APPS[which][here];
  if (child) child.kill();
  child = spawn(app, which === "firefox" ? [...(process.env.HEADLESS ? ["--headless"] : []), "--no-remote", "--profile", fs.mkdtempSync(path.join(profile, "f")), url]
    : [`--user-data-dir=${fs.mkdtempSync(path.join(profile, "c"))}`, "--no-first-run", "--no-default-browser-check", ...(process.env.HEADLESS ? ["--headless=new"] : []), ...(here === "linux" ? ["--no-sandbox"] : []), url], { stdio: "ignore" });
  child.on("error", e => { console.error(String(e)); process.exit(1); });
}
function picture(name) {
  if (!pictures) return;
  fs.mkdirSync(pictures, { recursive: true }); const f = path.join(pictures, `${which}-${name}.png`);
  try {
    if (which === "ios") {
      const shot = (to, ...screen) => execFileSync("xcrun", ["simctl", "io", "booted", "screenshot", ...screen, to], { stdio: "pipe", timeout: 90000 });
      try { shot(f); } catch (e) {
        // A phone that folds has two screens, and simctl lists them instead of choosing one.
        const screens = [...String(e.stderr).matchAll(/--display[= ](\d+)/g)]; if (!screens.length) throw e;
        for (const [, n] of screens) shot(f.replace(".png", `-screen${n}.png`), `--display=${n}`);
      }
    }
    else if (which === "android") {
      // Chrome shows new people a tip over the page.
      const m = String(run("adb", "exec-out", "uiautomator", "dump", "/dev/tty")).match(/text="No thanks"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
      if (m) { run("adb", "shell", "input", "tap", String((+m[1] + +m[3]) >> 1), String((+m[2] + +m[4]) >> 1)); execFileSync("sleep", ["3"]); }
      fs.writeFileSync(f, run("adb", "exec-out", "screencap", "-p"));
    }
    else if (here === "darwin") run("screencapture", "-x", f);
  } catch (e) { console.log("no picture:", e.message); }
}
async function ask(port, name) {
  let got; waiting = { name, next: 0, done: x => got = x };
  // A phone that has only just started can refuse a page or lose it, so ask again if it never came for the page.
  const end = Date.now() + WAIT * 1000, phone = which === "ios" || which === "android";
  while (!got && Date.now() < end) {
    if (Date.now() > waiting.next) {
      if (waiting.came) console.log("the page came but sent nothing, asking again");
      try { open(`http://localhost:${port}/${name}/`); } catch (e) { if (!phone) throw e; console.log("asking again:", e.message.split("\n")[0]); }
      waiting.next = phone ? Date.now() + 75000 : Infinity;
    }
    await sleep(200);
  }
  if (!got) { picture(`${name}-stuck`); throw new Error(`${which}: the ${name} page sent nothing in ${WAIT} seconds`); }
  if (got.error) throw new Error(got.error);
  await sleep(2500); picture(name); return got;
}
server.listen(0, async () => {
  const { port } = server.address(); let fine = false;
  try {
    if (which === "android") run("adb", "reverse", `tcp:${port}`, `tcp:${port}`);
    const d = await ask(port, "device");
    console.log(d.title + "\n" + d.code);
    for (const [k, v] of d.rows) { const [a, b] = v.split(" of ").map(Number); row(which, `test page, ${k.toLowerCase()}`, a, b); }
    const e = await ask(port, "engine"); console.log(e.ua);
    // Safari measures a page word by word but draws whole lines, so its canvas counts.
    fine = d.title === "The font works on this device" & report(which, data, apple ? e.canvas : e.page);
    if (e.canvas.length) { console.log("\nThe other way of measuring, for comparison only:"); delete process.env.GITHUB_STEP_SUMMARY;
    report(`${which} ${apple ? "page" : "canvas"}`, data, apple ? e.page : e.canvas); }
  } catch (e) { console.error(String(e)); }
  if (child) { child.kill(); await sleep(1000); }
  try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); } catch {}
  process.exit(fine ? 0 : 1);
});
