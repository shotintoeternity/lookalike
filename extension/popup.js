// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
const api = globalThis.browser || chrome, $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; };
const plural = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
const frames = new Map(), place = new Map();
let port, waiting = true, loading = false;

function item(f, frame, i) {
  const li = el("li");
  if (f.where) li.append(el("div", "where", f.where));
  li.append(el("div", "word", f.text), el("div", "", f.why));
  if (f.message) li.append(el("div", "", "Hidden message:"), el("div", "secret", f.message));
  if (f.detail) li.append(el("div", "detail", f.detail));
  if (f.places) {
    const b = el("button", "", f.places > 1 ? `Show on page (${f.places} places)` : "Show on page"), key = `${frame} ${i}`;
    b.type = "button"; b.dataset.key = [frame, f.level, f.where, f.text, f.why].join("|");
    b.setAttribute("aria-label", `${b.textContent}: ${f.text}`);
    b.addEventListener("click", () => { const n = place.get(key) || 0; place.set(key, n + 1); port.postMessage({ show: frame, item: i, place: n }); });
    li.append(b);
  }
  return li;
}

function draw() {
  const all = [...frames.values()], found = all.flatMap(f => f.items.map((x, i) => [x, f.id, i]));
  const alerts = found.filter(([x]) => x.level === "alert"), notes = found.filter(([x]) => x.level !== "alert");
  const main = all.find(f => f.top), more = all.reduce((n, f) => n + f.more, 0);
  const sub = [], held = document.activeElement?.dataset.key, failed = all.some(f => f.failed);
  if (loading && !alerts.length && !main) $("status").textContent = "This page is still loading";
  else if (!all.length) {
    $("status").textContent = waiting ? "Checking" : "This page can't be checked";
    if (!waiting) sub.push("If you just added this extension, reload the page. Browser pages and stores never allow it.");
  } else if (all.every(f => !f.on)) $("status").textContent = "Not checking this page";
  else if (all.some(f => f.on && !f.done)) $("status").textContent = "Checking";
  else if (alerts.length) $("status").textContent = `${plural(alerts.length, "thing")} to look at closely`;
  else if (failed) $("status").textContent = "This page could not be fully checked";
  else {
    $("status").textContent = "Nothing found by these checks";
    sub.push("That does not prove the page is safe. A plain English address can still be a fake.");
  }
  if (all.some(f => f.cut)) sub.push("This page is very long, so only the first part was checked.");
  if (more) sub.push(`${more} more are not listed.`);
  if (main && !main.marks) sub.push("This browser is too old to mark them on the page.");
  $("sub").textContent = sub.join(" ");
  $("sub").hidden = !sub.length;
  const fill = (ul, list) => ul.replaceChildren(...list.map(x => item(...x)));
  fill($("alerts"), alerts);
  $("alerts").hidden = !alerts.length;
  fill($("notes").querySelector("ul"), notes);
  $("notes").hidden = !notes.length;
  $("notes").querySelector("summary").textContent = `${notes.length} more that ${notes.length === 1 ? "is" : "are"} probably harmless`;
  // The list was made again, so give the keyboard its button back.
  if (held && document.activeElement?.dataset.key !== held) [...document.querySelectorAll("button")].find(b => b.dataset.key === held)?.focus({ preventScroll: true });
}

async function main() {
  const [tab] = await api.tabs.query({ active: true, currentWindow: true });
  let site = "";
  try { const u = new URL(tab.url); site = u.hostname || u.protocol; } catch { /* a page that no extension may read */ }
  let { off = [], paused = false } = await api.storage.local.get(["off", "paused"]);
  const settings = () => { $("site").checked = !off.includes(site); $("site").disabled = paused; $("all").checked = !paused; };
  $("site-row").hidden = !site || !/^(https?|file):/.test(tab.url);
  $("site-name").textContent = `Check ${site === "file:" ? "files on this computer" : site}`;
  settings();
  $("site").addEventListener("change", async e => { off = off.filter(s => s !== site); if (!e.target.checked) off.push(site); await api.storage.local.set({ off }); settings(); });
  $("all").addEventListener("change", async e => { paused = !e.target.checked; await api.storage.local.set({ paused }); settings(); });

  // Every frame of the page answers for itself. A frame that starts later is reached by connecting again.
  const connect = () => {
    if (port) port.disconnect();
    const answered = new Set();
    port = api.tabs.connect(tab.id);
    port.onMessage.addListener(m => { answered.add(m.id); if (JSON.stringify(m) === JSON.stringify(frames.get(m.id))) return; frames.set(m.id, m); draw(); });
    port.onDisconnect.addListener(() => { void api.runtime.lastError; frames.clear(); draw(); });
    const mine = port;
    setTimeout(() => { if (port !== mine) return; const gone = [...frames.keys()].filter(k => !answered.has(k)); for (const k of gone) frames.delete(k); if (gone.length) draw(); }, 1000);
  };
  connect();
  api.runtime.onMessage.addListener((m, from) => { if (!m.start || !from.tab || from.tab.id !== tab.id) return; if (from.frameId === 0) frames.clear(); connect(); });
  const wait = async () => {
    const t = await api.tabs.get(tab.id).catch(() => null), now = !!t && t.status === "loading";
    if (now !== loading) { loading = now; draw(); }
    if (now) setTimeout(wait, 500);
  };
  wait();
  setTimeout(() => { waiting = false; draw(); }, 1200);
}
main();
