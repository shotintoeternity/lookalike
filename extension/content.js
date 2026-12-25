// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
// Reads the text of the page, asks the shared rules about it, and marks what they find. It paints over the text without changing the page.
// It sends nothing anywhere: only a count goes to the button, and the list goes to the popup when that is open.
(() => {
  const api = chrome;  // a page can make its own "browser" with an id, but not its own chrome
  const { makeReport, calmer, plainText } = lookalikeReport;
  const MOST = 400000, MARKS = 2000, ITEMS = 300;
  const id = Math.random().toString(36).slice(2), top = window === window.top;
  const NEVER = new Set(["TEXTAREA", "SELECT", "IFRAME", "CANVAS", "VIDEO", "AUDIO"]), NOTHING = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "HEAD", "LINK", "META"]);
  const BREAKS = new Set(["A", "BR", "HR", "IMG", "INPUT", "BUTTON", "LABEL"]);
  const INLINE = new Set(["inline", "contents", "ruby"]);
  let tool = null, on = false, items = [], cut = false, done = false, ports = new Set(), started = false;
  let timer = 0, cost = 0, last = 0, late = [], failed = false;
  const shown = new IntersectionObserver(all => { if (all.some(e => e.isIntersecting)) soon(); });

  // The text of the page in blocks. A word split over <b> and <i> stays one word, separate boxes do not join.
  function collect() {
    const blocks = [], links = [], roots = [], todo = [];
    let segments = [{ text: "", parts: [] }], size = 0;
    late = []; tinyNode = null; cut = false; shown.disconnect();
    const push = ({ text, parts }) => {
      if (!/\S/.test(text)) return;
      const odd = !plainText(text);
      if (odd && size + text.length > MOST) { cut = true; text = text.slice(0, MOST - size); parts = parts.filter(p => p.at < text.length); }
      if (text) { blocks.push({ text, parts }); if (odd) size += text.length; }
    };
    const one = s => /^\p{L}$/u.test(s.text);
    // A box in the line ends the word, unless it or its neighbor is one single letter.
    const end = () => {
      let now = segments[0], last = now;
      for (const s of segments.slice(1)) {
        if (!s.parts.length) continue;
        if (one(s) || one(last)) { const at = now.text.length; now = { text: now.text + s.text, parts: now.parts.concat(s.parts.map(p => ({ node: p.node, at: p.at + at }))) }; }
        else { push(now); now = s; }
        last = s;
      }
      push(now);
      segments = [{ text: "", parts: [] }];
    };
    const soft = () => { if (segments[segments.length - 1].parts.length) segments.push({ text: "", parts: [] }); };
    const children = parent => { const list = []; for (let n = firstOf(parent); n; n = nextOf(n)) list.push(n); for (let i = list.length; i--;) todo.push(list[i]); };
    const visit = node => {
      const type = typeOf(node);
      if (type === 3) {  // letters too small to see are left out, and do not end the word
        if (node.data && !tiny(parentOf(node))) { const s = segments[segments.length - 1]; s.parts.push({ node, at: s.text.length }); s.text += node.data; }
        return;
      }
      if (type !== 1) return;
      const tag = nameOf(node).toUpperCase();
      if (NEVER.has(tag)) { end(); return; }
      const style = getComputedStyle(node), display = style.display;
      const to = target(node, tag);
      if (to && (display !== "none" || tag === "AREA")) links.push([node, to, tag]);
      if (NOTHING.has(tag) && (display === "none" || node instanceof SVGElement || !node.checkVisibility())) return;
      if (display === "none") { shown.observe(node); return; }
      const line = display.startsWith("inline-") || display === "inline" && (tag === "A" || tag === "LABEL");
      const gap = line && [style.marginLeft, style.marginRight, style.paddingLeft, style.paddingRight].some(x => parseFloat(x) > 0);
      const stop = line && !gap ? soft : BREAKS.has(tag) || !INLINE.has(display) ? end : null;
      if (stop) { stop(); todo.push(stop); }
      children(node);
      const shadow = shadowOf(node);
      if (shadow) { roots.push(shadow); end(); todo.push(end); children(shadow); }
      else if (nameOf(node).includes("-") && late.length < 3000) late.push(node);
    };
    if (document.documentElement) todo.push(document.documentElement);
    while (todo.length) { const n = todo.pop(); if (typeof n === "function") n(); else visit(n); }
    end();
    if (top && document.title) blocks.push({ text: String(document.title), parts: [], title: true });
    return { blocks, links, roots };
  }
  // A form shows its fields as properties, so a field may be called "nodeType". Ask the browser itself.
  const own = (C, k) => { const g = Object.getOwnPropertyDescriptor(C.prototype, k).get; return n => g.call(n); };
  const typeOf = own(Node, "nodeType"), firstOf = own(Node, "firstChild"), nextOf = own(Node, "nextSibling"), parentOf = own(Node, "parentNode"), nameOf = own(Element, "localName"), shadowIn = own(Element, "shadowRoot");
  const attribute = (n, k) => Element.prototype.getAttribute.call(n, k);
  let tinyNode = null, tinyIs = false;
  function tiny(parent) {
    if (parent === tinyNode) return tinyIs;
    tinyNode = parent;
    return tinyIs = typeOf(parent) === 1 && parseFloat(getComputedStyle(parent).fontSize) < 2;
  }
  // The site a link, form or mail address leads to, when its name needs a look.
  function target(node, tag) {
    const raw = tag === "A" || tag === "AREA" ? attribute(node, "href") ?? node.getAttributeNS("http://www.w3.org/1999/xlink", "href") : tag === "FORM" ? attribute(node, "action") : tag === "BUTTON" || tag === "INPUT" ? attribute(node, "formaction") : null;
    if (!raw) return null;
    try {
      const u = new URL(raw, document.baseURI);
      const hosts = u.protocol === "mailto:" ? decodeURIComponent(u.pathname).split(",").map(a => new URL("https://" + a.split("@").pop().trim()).hostname) : [u.hostname];
      return hosts.find(h => /xn--/i.test(h)) || null;
    } catch { return null; }
  }
  const HOSTS = new Set("article aside blockquote body div footer h1 h2 h3 h4 h5 h6 header main nav p section span".split(" "));
  function shadowOf(node) {
    const open = shadowIn(node), name = nameOf(node);
    if (open) return open;
    if (!name.includes("-") && !HOSTS.has(name)) return null;
    try { return api.dom ? api.dom.openOrClosedShadowRoot(node) : node.openOrClosedShadowRoot; } catch { return null; }
  }

  function range(block, a, b) {
    const find = at => { let lo = 0, hi = block.parts.length - 1; while (lo < hi) { const m = lo + hi + 1 >> 1; if (block.parts[m].at <= at) lo = m; else hi = m - 1; } return block.parts[lo]; };
    if (!block.parts.length || b <= a) return null;
    const from = find(a), to = find(b - 1);
    // A live Range would slow down every later change of the page.
    return new StaticRange({ startContainer: from.node, startOffset: a - from.at, endContainer: to.node, endOffset: b - to.at });
  }

  function look() {
    const start = performance.now();
    failed = false;
    try { scan(); } catch (e) { failed = true; console.debug(e); }
    cost = performance.now() - start;
    last = performance.now();
    done = true;
    report();
  }
  function scan() {
    const fake = [], hidden = [], out = new Map();
    const { blocks, links, roots } = collect();
    if (blocks.some(b => !plainText(b.text)) || links.length || top && /xn--/i.test(location.hostname)) {
      tool ||= makeReport(checkText, JSON.parse(lookalikeData));
      const put = (f, ranges, where) => {
        const key = f.kind === "hidden" && f.level !== "alert" ? "layout|" + f.name : [f.level, f.kind, f.word || f.near, f.name, f.message, f.kind === "sign" || f.kind === "space" ? f.chars.join("") : "", where].join("|");
        if (out.has(key)) { out.get(key).ranges.push(...ranges); return; }
        out.set(key, { level: f.level === "alert" ? "alert" : "note", lone: !!f.lone, text: short(f.kind === "hidden" ? f.near : f.word), why: short(tool.why({ ...f, reads: f.reads && short(f.reads) }), 400), message: f.message ? short(f.message, 1000) : null, detail: tool.describe(f), where, ranges });
      };
      if (top) { const f = tool.address(location.hostname); if (f) put(f, [], "The address of this page"); }
      for (const [a, host, tag] of links) {
        const f = tool.address(host);
        if (!f) continue;
        const r = new StaticRange({ startContainer: a, startOffset: 0, endContainer: a, endOffset: a.childNodes.length });
        put(f, [r], tag === "A" || tag === "AREA" ? "Where a link goes" : "Where a form sends what you type");
        if (f.level === "alert") fake.push(r);
      }
      for (const found of tool.checkBlocks(blocks.map(b => b.text))) {
        if (found.kind === "ascii" || found.level === "word" && !found.lone) continue;  // plain letters, and words of a language that is on the page
        const groups = { alert: [], note: [], word: [] };
        for (const p of found.places) {
          const text = blocks[p[0]].text;
          groups[calmer(found, text.slice(0, p[1]).slice(-4), text.slice(p[2], p[2] + 40)).level].push(p);
        }
        for (const [level, places] of Object.entries(groups)) {
          if (!places.length) continue;
          const ranges = [];
          for (const [n, a, b] of places) {
            const block = blocks[n], r = range(block, a, b);
            if (r) ranges.push(r);
            if (!r || level !== "alert") continue;
            if (found.kind === "hidden") {  // nothing to color there, so color the letters on both sides
              const left = block.text.slice(0, a).match(/\S(?=\s*$)/u), right = block.text.slice(b).match(/^\s*(\S)/u);
              for (const x of [left && range(block, left.index, left.index + left[0].length), right && range(block, b + right[0].length - right[1].length, b + right[0].length)]) if (x) hidden.push(x);
            } else {
              const odd = new Set(found.chars);
              let at = a;
              for (const c of block.text.slice(a, b)) { if (odd.has(c)) { const x = range(block, at, at + c.length); if (x) fake.push(x); } at += c.length; }
            }
          }
          const titled = places.filter(p => blocks[p[0]].title).length;
          put({ ...found, level }, ranges, !titled ? "" : titled === places.length ? "In the title of this page" : "Also in the title of this page");
        }
      }
    }
    items = [...out.values()].sort((a, b) => (a.level === "note") - (b.level === "note") || b.lone - a.lone);
    paint("lookalike-fake", fake);
    paint("lookalike-hidden", hidden);
    for (const r of roots) { if (fake.length + hidden.length) dress(r); watch(r); }
  }
  const short = (t, n = 120) => { const cs = Array.from(t || ""); return cs.length > n ? cs.slice(0, n).join("") + "…" : cs.join(""); };

  function paint(name, ranges) {
    if (!globalThis.CSS || !CSS.highlights) return;
    if (ranges.length) CSS.highlights.set(name, new Highlight(...ranges.slice(0, MARKS))); else CSS.highlights.delete(name);
  }
  // Styles do not reach into a shadow tree, so a tree with marks gets its own copy.
  const dressed = new WeakSet();
  let sheet;
  function dress(root) {
    if (dressed.has(root)) return;
    dressed.add(root);
    try {
      if (!sheet) { sheet = new CSSStyleSheet(); sheet.replaceSync("::highlight(lookalike-fake){background-color:#b00020;color:#fff}::highlight(lookalike-hidden){background-color:#ffd54f;color:#000}::highlight(lookalike-shown){background-color:#0b57d0;color:#fff}"); }
      root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
    } catch { /* the list in the popup still has it */ }
  }

  const count = () => items.filter(f => f.level === "alert").length;
  const send = m => { try { const p = api.runtime.sendMessage(m); if (p && p.catch) p.catch(() => {}); } catch { stop(); } };  // the extension was updated or removed
  function report() {
    send({ count: count(), start: !started });
    started = true;
    for (const p of ports) tell(p);
  }
  const tell = port => { try { port.postMessage({ id, top, on, done, cut, failed, items: items.slice(0, ITEMS).map(({ ranges, ...f }) => ({ ...f, places: ranges.length })), more: Math.max(0, items.length - ITEMS), marks: !!(globalThis.CSS && CSS.highlights) }); } catch { ports.delete(port); } };

  // Look again after changes, but spend at most about a twentieth of the time on it.
  function soon() {
    if (timer || !on || document.hidden) return;
    timer = setTimeout(() => { timer = 0; if (on && !document.hidden) look(); }, Math.max(300, last + cost * 20 - performance.now()));
  }
  const watcher = new MutationObserver(soon);
  const watched = new WeakSet();
  function watch(root) {
    if (watched.has(root)) return;
    watched.add(root);
    watcher.observe(root, { childList: true, characterData: true, subtree: true, attributes: true });
  }
  function stop() {
    on = false; items = []; done = true;
    clearTimeout(timer); timer = 0;
    watcher.disconnect();
    for (const n of ["lookalike-fake", "lookalike-hidden", "lookalike-shown"]) paint(n, []);
  }
  setInterval(() => { if (on && !document.hidden && late.some(n => shadowOf(n))) soon(); }, 2000);
  async function start() {
    let yes = true;
    try { yes = await api.runtime.sendMessage({ ask: "on" }); } catch { /* keep checking */ }
    if (yes === false) { stop(); report(); return; }
    if (on) return;
    on = true;
    watch(document);
    if (!document.hidden) look();
  }

  document.addEventListener("visibilitychange", () => { if (!document.hidden) { if (done) soon(); else if (on) look(); } });
  addEventListener("pageshow", e => { if (e.persisted) { started = false; start().then(report); } });
  addEventListener("pagehide", () => { send({ count: 0 }); });
  api.storage.onChanged.addListener((_, area) => { if (area === "local") start(); });
  api.runtime.onMessage.addListener(m => { if (m.again && done && !top) send({ count: count() }); });
  api.runtime.onConnect.addListener(port => {
    ports.add(port);
    port.onDisconnect.addListener(() => { ports.delete(port); paint("lookalike-shown", []); });
    port.onMessage.addListener(m => {
      if (m.show !== id) return;
      const f = items[m.item], r = f && f.ranges.length ? f.ranges[(m.place || 0) % f.ranges.length] : null;
      const e = r && (typeOf(r.startContainer) === 1 ? r.startContainer : r.startContainer.parentElement);
      if (!e) return;
      e.scrollIntoView({ block: "center" });
      paint("lookalike-shown", [r]);
    });
    tell(port);
    if (done) soon();
  });
  start();
})();
