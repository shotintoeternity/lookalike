// node tests/extension.test.js chrome|edge|firefox [folder for pictures]
// Set BROWSER to the program to start if it is not in the usual Windows folder.
// Loads the built extension in a real browser with a throwaway profile. Pages are answered from memory, nothing goes to the network.
const { spawn } = require("child_process"), fs = require("fs"), os = require("os"), path = require("path"), assert = require("assert");
const which = process.argv[2] || "chrome", pictures = process.argv[3], root = path.join(__dirname, "..");
const EXE = process.env.BROWSER || { chrome: "C:/Program Files/Google/Chrome/Application/chrome.exe", edge: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", firefox: "C:/Program Files/Mozilla Firefox/firefox.exe" }[which];
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "lookalike-test-")), sleep = ms => new Promise(r => setTimeout(r, ms));
const page = fs.readFileSync(path.join(__dirname, "page.html"), "utf8"), tricks = fs.readFileSync(path.join(__dirname, "tricks.html"), "utf8"), ext = path.join(root, "dist", which === "firefox" ? "extension-firefox" : "extension-chrome");
const big = n => "<p>" + Array.from({ length: n }, (_, i) => `<span>Слово ${i} и ещё немного текста</span> plain words here`).join("</p><p>") + "</p>";
const answer = url => url.includes("/plain") ? "<p>Only plain English here.</p>" : url.includes("/big") ? big(20000) : url.includes("/tricks") ? tricks : page;
const PROBE = `JSON.stringify([...CSS.highlights].map(([k, h]) => [k, [...h].map(r => r.startContainer.nodeType === 1 ? r.startContainer.textContent : r.startContainer.data.slice(r.startOffset, r.startContainer === r.endContainer ? r.endOffset : undefined))]))`;
const WHERE = `JSON.stringify([...(CSS.highlights.get("lookalike-fake") || [])].map(r => (r.startContainer.nodeType === 1 ? r.startContainer : r.startContainer.parentElement).closest("[id]").id))`;
let child;
process.exitCode = 1;  // until the end is reached, so a browser that quits early is a failure

async function chromium() {
  child = spawn(EXE, [`--user-data-dir=${profile}`, "--headless=new", ...(process.platform === "linux" ? ["--no-sandbox"] : []), "--remote-debugging-pipe", "--enable-unsafe-extension-debugging", "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-component-update", "--window-size=900,900", "about:blank"], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"] });
  let n = 0, rest = ""; const waiting = new Map(), on = [];
  child.stdio[4].on("data", d => { rest += d; let i; while ((i = rest.indexOf("\0")) >= 0) { const m = JSON.parse(rest.slice(0, i)); rest = rest.slice(i + 1); if (m.id) { const w = waiting.get(m.id); waiting.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); } else on.forEach(f => f(m)); } });
  const send = (method, params = {}, sessionId) => new Promise((a, b) => { waiting.set(++n, [a, b]); child.stdio[3].write(JSON.stringify({ id: n, method, params, sessionId }) + "\0"); });
  const { id } = await send("Extensions.loadUnpacked", { path: ext });
  const errors = [];
  on.push(m => { if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); });
  on.push(m => { if (m.method === "Fetch.requestPaused") send("Fetch.fulfillRequest", { requestId: m.params.requestId, responseCode: 200, responseHeaders: [{ name: "Content-Type", value: "text/html; charset=utf-8" }], body: Buffer.from(answer(m.params.request.url)).toString("base64") }, m.sessionId).catch(() => {}); });
  const open = async (url, fake = true) => {
    const { targetId } = await send("Target.createTarget", { url: "about:blank" }), { sessionId: s } = await send("Target.attachToTarget", { targetId, flatten: true });
    await send("Runtime.enable", {}, s); await send("Page.enable", {}, s);
    if (fake) await send("Fetch.enable", { patterns: [{ urlPattern: "http*" }] }, s);
    await send("Page.navigate", { url }, s);
    const run = async e => { const r = await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true }, s); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
    return { run, go: url => send("Page.navigate", { url }, s), front: () => send("Target.activateTarget", { targetId }), size: (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }, s), dark: () => send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "dark" }] }, s),
      shot: async f => { const r = await send("Page.captureScreenshot", {}, s); fs.writeFileSync(path.join(pictures, f), Buffer.from(r.data, "base64")); }, close: () => send("Target.closeTarget", { targetId }) };
  };
  return { open, base: `chrome-extension://${id}`, errors };
}

async function firefox() {
  fs.writeFileSync(path.join(profile, "user.js"), ["browser.shell.checkDefaultBrowser", "datareporting.policy.dataSubmissionEnabled", "app.update.enabled", "browser.aboutwelcome.enabled", "app.normandy.enabled"].map(k => `user_pref("${k}", false);`).join("\n") + `\nuser_pref("extensions.webextensions.uuids", '{"lookalike-check@example.invalid":"11111111-2222-4333-8444-555555555555"}');\nuser_pref("remote.system-access-check.enabled", false);\n`);
  child = spawn(EXE, ["--headless", "--no-remote", "--profile", profile, "--remote-debugging-port=0", "--remote-allow-system-access", "--width=900", "--height=900", "about:blank"], { stdio: ["ignore", "ignore", "pipe"], env: { ...process.env, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS: "1" } });
  const address = await new Promise((a, b) => { let t = ""; child.stderr.on("data", d => { t += d; const m = t.match(/ws:\/\/[\d.:]+/); if (m) a(m[0]); }); setTimeout(() => b(new Error("no Firefox: " + t)), 40000); });
  const ws = new WebSocket(address + "/session"); await new Promise((a, b) => { ws.onopen = a; ws.onerror = b; });
  let n = 0; const waiting = new Map(), on = [], errors = [];
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = waiting.get(m.id); waiting.delete(m.id); m.type === "error" ? w[1](new Error(`${w[2]} ${m.error}: ${m.message}`)) : w[0](m.result); } else on.forEach(f => f(m)); };
  const send = (method, params = {}) => new Promise((a, b) => { waiting.set(++n, [a, b, method]); ws.send(JSON.stringify({ id: n, method, params })); });
  await send("session.new", { capabilities: {} });
  await send("session.subscribe", { events: ["network.beforeRequestSent", "log.entryAdded"] });
  await send("network.addIntercept", { phases: ["beforeRequestSent"], urlPatterns: [{ type: "pattern", protocol: "https" }] });
  on.push(m => { if (m.method === "network.beforeRequestSent" && m.params.isBlocked) send("network.provideResponse", { request: m.params.request.request, statusCode: 200, headers: [{ name: "Content-Type", value: { type: "string", value: "text/html; charset=utf-8" } }], body: { type: "base64", value: Buffer.from(answer(m.params.request.url)).toString("base64") } }).catch(() => {}); });
  on.push(m => { if (m.method === "log.entryAdded" && m.params.level === "error") errors.push(m.params.text); });
  await send("webExtension.install", { extensionData: { type: "path", path: ext } });
  const open = async url => {
    let context;
    if (url.startsWith("moz-extension:")) {  // only the browser's own window may open one
      const win = (await send("browsingContext.getTree", { "moz:scope": "chrome" })).contexts[0].context, old = new Set((await send("browsingContext.getTree")).contexts.map(c => c.context));
      const r = await send("script.evaluate", { expression: `gBrowser.addTrustedTab(${JSON.stringify(url)}); 1`, target: { context: win }, awaitPromise: true });
      if (r.type === "exception") throw new Error(r.exceptionDetails.text);
      context = await until(async () => ((await send("browsingContext.getTree")).contexts.find(c => !old.has(c.context)) || {}).context, "the popup page");
    } else context = (await send("browsingContext.create", { type: process.platform === "linux" ? "window" : "tab" })).context;
    const go = url => send("browsingContext.navigate", { context, url, wait: "complete" });
    if (!url.startsWith("moz-extension:")) await go(url); else await sleep(500);
    return { go, front: () => send("browsingContext.activate", { context }), size: (width, height) => send("browsingContext.setViewport", { context, viewport: { width, height } }), dark: async () => {},
      run: async e => { const r = await send("script.evaluate", { expression: e, target: { context }, awaitPromise: true }); if (r.type === "exception") throw new Error(r.exceptionDetails.text); return r.result.value; },
      shot: async f => { const r = await send("browsingContext.captureScreenshot", { context }); fs.writeFileSync(path.join(pictures, f), Buffer.from(r.data, "base64")); }, close: () => send("browsingContext.close", { context }) };
  };
  return { open, base: "moz-extension://11111111-2222-4333-8444-555555555555", errors };
}

async function until(f, what, ms = 8000) {
  const end = Date.now() + ms; let last;
  do { try { last = await f(); if (last) return last; } catch (e) { last = e; } await sleep(100); } while (Date.now() < end);
  throw new Error(`waited for ${what}: ${last}`);
}

(async () => {
  const b = which === "firefox" ? await firefox() : await chromium();
  const site = await b.open("https://mail.example/");
  const marks = async () => Object.fromEntries(JSON.parse(await site.run(PROBE)));
  await until(async () => (await marks())["lookalike-fake"], "marks");
  await sleep(800);
  let m = await marks();
  console.log(which, JSON.stringify(m));
  assert(m["lookalike-fake"].includes("\u0430") && m["lookalike-fake"].includes("\u03bf"), "fake letters");
  assert(m["lookalike-fake"].includes("our terms"), "link with a fake address");
  assert(m["lookalike-fake"].includes("\u0456"), "closed shadow tree");
  assert(m["lookalike-hidden"].includes("d") && m["lookalike-hidden"].includes("m"), "letters beside a hidden one");
  assert(!JSON.stringify(m).includes("В"), "real Russian stays plain");
  const before = m["lookalike-fake"].length;
  if (pictures) await site.shot(`ext-${which}-page.png`);

  // The popup page works on the tab in front, so hand it the test page instead.
  const popup = await b.open(`${b.base}/popup.html`, false);
  const api = which === "firefox" ? "browser" : "chrome";
  const show = async () => popup.run(`(async () => {
    const [tab] = (await ${api}.tabs.query({})).filter(t => /mail\\.example/.test(t.url));
    frames.clear(); if (port) port.disconnect();
    ${api}.tabs.query = async () => [tab]; await main(); await new Promise(r => setTimeout(r, 500));
    return JSON.stringify({ status: $("status").textContent, sub: $("sub").textContent, site: $("site-name").textContent, alerts: [...document.querySelectorAll("#alerts li")].map(l => l.innerText), notes: [...document.querySelectorAll("#notes li .word")].map(l => l.textContent), badge: await ${api}.action.getBadgeText({ tabId: tab.id }), title: await ${api}.action.getTitle({ tabId: tab.id }) });
  })()`).then(JSON.parse);
  await popup.size(380, 900).catch(() => {});  // Firefox does not allow it for an extension page
  await site.front(); await sleep(300);
  let p = await show();
  console.log(p);
  for (const w of ["send the file", "mic", "\u0430pple", "Where a link goes", "title of this page", "\u043e\u043egle", "netfl\u0456x"]) assert(p.alerts.join("\n").includes(w), "in the popup: " + w);
  assert.equal(p.badge, String(p.alerts.length));
  assert(p.notes.some(t => t.includes("𝗕")) && !p.alerts.join().includes("𝗕"), "styled letters are a note");
  if (pictures) { await popup.front().catch(() => {}); await sleep(200); try { await popup.shot(`ext-${which}-popup.png`); await popup.dark(); await popup.shot(`ext-${which}-popup-dark.png`); } catch (e) { console.log("no picture:", e.message); } await site.front(); }
  await popup.run(`[...document.querySelectorAll("#alerts button")].at(-1).click()`);
  await until(async () => (await marks())["lookalike-shown"] || p.alerts.at(-1).includes("\u0430pple"), "the place shown");

  // Later changes: new text, and a box that opens.
  await site.run(`document.getElementById("later").textContent = "New: \\u0430mazon.com"; 1`);
  await until(async () => (await marks())["lookalike-fake"].length === before + 1, "new text");
  await site.run(`document.getElementById("hiddenbox").style.display = "block"; 1`);
  await until(async () => (await marks())["lookalike-fake"].length === before + 2, "opened box");
  await site.run(`document.getElementById("one").textContent = "gone"; 1`);
  await until(async () => (await marks())["lookalike-fake"].length === before + 1, "removed text");

  // Off for the site, and on again.
  await popup.run(`$("site").click(); 1`);
  await until(async () => !Object.keys(await marks()).length, "switched off");
  await sleep(300);
  p = await show(); assert.equal(p.status, "Not checking this page"); assert.equal(p.badge, "");
  await popup.run(`$("site").click(); 1`);
  await until(async () => (await marks())["lookalike-fake"], "switched on");

  await site.go("https://mail.example/plain"); await sleep(1200);
  p = await show(); assert.equal(p.status, "Nothing found by these checks"); assert.equal(p.badge, "");
  await site.go("https://xn--pypal-4ve.com/plain"); await sleep(1200);
  const own = await popup.run(`(async () => { const t = (await ${api}.tabs.query({})); return 1; })()`);
  // Pages made to hide a fake from the check, and text that only looks odd.
  await site.go("https://mail.example/tricks");
  const where = async () => [...new Set(JSON.parse(await site.run(WHERE)))].sort(), wanted = async list => until(async () => { const w = await where(); if (list.every(x => w.includes(x))) return true; throw new Error("missing " + list.filter(x => !w.includes(x))); }, "tricks");
  await wanted(["infields", "zero", "inline", "label", "sign", "kelvin", "footer", "mail", "form", "deep"]);
  assert(!(await where()).some(x => ["quiet", "link", "checked", "state"].includes(x)), "quiet: " + await where());
  await site.run(`document.getElementById("link").setAttribute("href", "https://xn--pypal-4ve.com/"); 1`); await wanted(["link"]);
  await site.run(`document.getElementById("box").checked = true; document.getElementById("checked").scrollIntoView(); 1`); await wanted(["checked"]);
  await site.run(`document.getElementById("state").dataset.state = "open"; 1`); await wanted(["state"]);
  p = await show(); assert(p.alerts.join("\n").includes("Where a form sends what you type")); assert.equal(p.sub.includes("fully"), false);
  await site.go("https://mail.example/big");
  const t = Date.now(); await until(async () => /Nothing|closely/.test((p = await show()).status), "a very long page", 20000);
  console.log("very long page:", Date.now() - t, "ms", p.sub);
  assert.deepEqual(b.errors.filter(e => !/favicon/.test(e)), []);
  console.log(which, "passed");
})().then(() => 0, e => { console.error(which, "FAILED", e); return 1; }).then(async code => {
  child.kill(); await sleep(1500); if (process.platform === "win32") try { require("child_process").execFileSync("taskkill", ["/pid", child.pid, "/t", "/f"], { stdio: "ignore" }); } catch {}
  try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); } catch {}
  process.exit(code);
});
