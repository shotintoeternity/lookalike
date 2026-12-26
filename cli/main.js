// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
// Command line around the shared rules. scripts/make_tools.py joins this with check.js, report.js and the data into one file.
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const HELP = `lookalike ${VERSION}: find letters that pass for other letters, and hidden characters

  lookalike [options] [file or folder ...]     check files; with no name, check standard input

What to check
  --staged            only lines added in the next git commit
  --diff RANGE        only lines added in a git range, such as origin/main...HEAD
  --names             each line of the input is one site, address or user name
  --protect FILE      with --names: also report names that pass for one in FILE (one per line)

What to report
  --notes             also show what is probably harmless
  --allow FILE        words, characters and paths to accept (default: .lookalike-allow, if there is one)
  --format FORMAT     text (default), json or sarif
  --help, --version

Exit code: 0 nothing found, 1 something found, 2 something could not be checked.
Finding nothing does not prove that a text is safe.`;
const PIECE = 4 << 20, FULL = 200;

class Problem extends Error {}
const problems = [];
const problem = text => { problems.push(text); process.stderr.write(`lookalike: ${shown(text)}\n`); };

// Nothing from a checked file may reach the terminal as it is: it could hold control codes or turn the line around.
const INVISIBLE = /[\p{C}\p{Z}\p{Default_Ignorable_Code_Point}\u2800]/u;
const shown = (t, odd = []) => Array.from(String(t)).map(c => c === " " ? c : INVISIBLE.test(c) ? `<${code(c)}>` : odd.includes(c) ? `[${c}]` : c).join("");
const clip = (t, n = 100) => { const cs = Array.from(t); return cs.length > n ? cs.slice(0, n).join("") + "…" : t; };

function options(argv) {
  const o = { paths: [], format: "text" };
  const value = { "--diff": "diff", "--protect": "protect", "--allow": "allow", "--format": "format" }, flag = { "--staged": "staged", "--names": "names", "--notes": "notes", "--help": "help", "-h": "help", "--version": "version" };
  for (let i = 0, only = false; i < argv.length; i++) {
    const [key, inline] = argv[i].startsWith("--") && argv[i].includes("=") ? [argv[i].slice(0, argv[i].indexOf("=")), argv[i].slice(argv[i].indexOf("=") + 1)] : [argv[i]];
    if (only || key === "-" || !key.startsWith("-")) o.paths.push(argv[i]);
    else if (key === "--") only = true;
    else if (flag[key] && inline === undefined) o[flag[key]] = true;
    else if (value[key]) {
      const v = inline ?? argv[++i];
      if (!v) throw new Problem(`${key} needs a value`);
      o[value[key]] = v;
    } else throw new Problem(`unknown option ${argv[i]}. See --help`);
  }
  if (!["text", "json", "sarif"].includes(o.format)) throw new Problem(`unknown format ${o.format}. Use text, json or sarif`);
  if (o.protect && !o.names) throw new Problem("--protect goes with --names");
  if (o.staged && o.diff) throw new Problem("use --staged or --diff, not both");
  if ((o.staged || o.diff) && o.names) throw new Problem("--names does not work with --staged or --diff");
  if (o.diff && o.diff.startsWith("-")) throw new Problem("--diff needs a git range");
  return o;
}

function decode(buffer) {
  if (buffer[0] === 0xff && buffer[1] === 0xfe) return new TextDecoder("utf-16le").decode(buffer);
  if (buffer[0] === 0xfe && buffer[1] === 0xff) return new TextDecoder("utf-16be").decode(buffer);
  return new TextDecoder("utf-8").decode(buffer);
}
const wide = b => b[0] === 0xff && b[1] === 0xfe || b[0] === 0xfe && b[1] === 0xff;
const binary = b => !wide(b) && b.subarray(0, 8192).includes(0);

// Reads any size of file in pieces that end at a line, so a large log does not fill the memory. Gives null for a binary file.
function* pieces(fd) {
  const buffer = Buffer.alloc(PIECE);
  let decoder, rest = "", held = "", first = true;
  for (;;) {
    let n = 0;
    try { n = fs.readSync(fd, buffer, 0, PIECE, null); } catch (e) { if (e.code === "EAGAIN") { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 20); continue; } if (e.code !== "EOF") throw e; }
    const b = buffer.subarray(0, n);
    if (first && n) {
      if (binary(b)) { yield null; return; }
      decoder = new TextDecoder(b[0] === 0xff && b[1] === 0xfe ? "utf-16le" : b[0] === 0xfe && b[1] === 0xff ? "utf-16be" : "utf-8");
      first = false;
    }
    if (!n) { if (decoder) rest += decoder.decode(); if (held + rest) yield held + rest; return; }
    rest += decoder.decode(b, { stream: true });
    const cut = rest.lastIndexOf("\n") + 1;
    if (cut) { held += rest.slice(0, cut); rest = rest.slice(cut); if (held.length > PIECE) { yield held; held = ""; } } else if (rest.length > PIECE * 2) { yield held + rest; held = rest = ""; }
  }
}

const SKIP = new Set([".git", ".hg", ".svn", "node_modules"]);
function* walk(p, top = true) {
  let st;
  try { st = top ? fs.statSync(p) : fs.lstatSync(p); } catch (e) { problem(`${p}: ${e.code === "ENOENT" ? "no such file" : e.message}`); return; }
  if (st.isDirectory()) {
    let names;
    try { names = fs.readdirSync(p).sort(); } catch (e) { problem(`${p}: ${e.message}`); return; }
    for (const n of names) if (!SKIP.has(n)) yield* walk(path.join(p, n), false);
  } else if (st.isFile()) yield p;
}

// Windows looks for a program in the current folder first, and that folder may hold the files under check.
const GIT = process.platform !== "win32" ? "git" : (process.env.PATH || "").split(";").map(d => d.replace(/"/g, "")).filter(d => path.isAbsolute(d)).map(d => path.join(d, "git.exe")).find(f => fs.existsSync(f));
function git(args) {
  if (!GIT) throw new Problem("git was not found");
  try { return execFileSync(GIT, args, { maxBuffer: 1 << 30, stdio: ["ignore", "pipe", "pipe"], windowsHide: true }); } catch (e) {
    throw new Problem(e.code === "ENOENT" ? "git was not found" : `git: ${String(e.stderr || e.message).trim().split("\n")[0]}`);
  }
}

const real = fs.realpathSync.native;  // the plain one keeps short Windows names such as RUNNER~1, and git answers with the long ones
// Changed files with the numbers of their added lines, and the text they will have.
function* changed(o) {
  const root = git(["rev-parse", "--show-toplevel"]).toString().replace(/\r?\n$/, "");
  const range = o.staged ? ["--cached"] : [o.diff], nothing = /^0+$/;
  const common = ["-C", root, "-c", "core.quotePath=false", "diff", ...range, "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color", "--inter-hunk-context=0", "--ignore-submodules=all", "--diff-filter=AMT"];
  const limit = o.paths.length ? ["--", ...o.paths.map(p => path.relative(real(root), path.resolve(real("."), p)).replace(/\\/g, "/") || ".")] : ["--"];
  const raw = git([...common, "--raw", "--no-abbrev", "-z", ...limit]).toString().split("\0"), items = [];
  for (let i = 0; i + 1 < raw.length; i += 2) {
    const m = raw[i].match(/^:\d+ (\d+) [0-9a-f]+ ([0-9a-f]+) [AMT]$/);
    if (!m) throw new Problem("the git diff could not be read");
    items.push({ mode: m[1], id: m[2], name: raw[i + 1] });
  }
  const added = items.map(() => new Set());
  let file = -1, line = 0, left = [0, 0];
  for (const l of git([...common, "-U0", "--text", ...limit]).toString("latin1").split("\n")) {
    if (left[0] || left[1]) {  // inside a change, a line that looks like a header is still text
      if (l[0] === "+") { added[file].add(line++); left[1]--; } else if (l[0] === "-") left[0]--;
      continue;
    }
    if (l.startsWith("diff --git ")) file++; else if (l.startsWith("deleted file mode ")) file--;  // a new kind of file is shown as deleted and made again
    const m = l.match(/^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/);
    if (m) { left = [+(m[1] ?? 1), +(m[3] ?? 1)]; line = +m[2]; }
  }
  if (file + 1 !== items.length) throw new Problem("the git diff could not be read");
  for (const [i, { mode, id, name }] of items.entries()) {
    if (mode === "160000") continue;  // a submodule has no text of its own
    let data;
    if (nothing.test(id)) { try { data = fs.readFileSync(path.join(root, name)); } catch (e) { problem(`${name}: ${e.message}`); continue; } } else data = git(["-C", root, "cat-file", "blob", id]);
    yield { name, data, added: wide(data) ? textLines(data, added[i]) : added[i] };
  }
}

// Git counts every byte 0A as a line end, also one that is half of a UTF-16 character.
function textLines(data, added) {
  const out = new Set(), little = data[0] === 0xff;
  for (let i = 0, bytes = 1, line = 1; i < data.length; i++) {
    if (added.has(bytes)) out.add(line);
    if (data[i] !== 10) continue;
    bytes++;
    if (little ? i % 2 === 0 && data[i + 1] === 0 : i % 2 === 1 && data[i - 1] === 0) line++;
  }
  return out;
}

// Accepted findings. "path: pattern" skips files, "U+200B" accepts a character, anything else accepts a word.
function allowed(file) {
  const words = new Set(), chars = new Set(), paths = [];
  let text;
  try { text = decode(fs.readFileSync(file || ".lookalike-allow")); } catch (e) { if (file) throw new Problem(`${file}: ${e.message}`); text = ""; }
  for (const raw of text.replace(/^\ufeff/, "").split(/\r?\n/)) {
    const l = raw.replace(/(^|\s)#.*$/, "").trim();
    if (!l) continue;
    if (/^path:/i.test(l)) paths.push(glob(l.slice(5).trim()));
    else if (/^U\+[0-9a-f]{4,6}$/i.test(l) && parseInt(l.slice(2), 16) <= 0x10ffff) chars.add(String.fromCodePoint(parseInt(l.slice(2), 16)));
    else words.add(l);
  }
  return {
    path: p => paths.some(r => r.test(p.replace(/\\/g, "/").replace(/^(\.\/)+/, ""))),
    finding: f => words.has(f.word) || f.host && words.has(f.host) || f.chars && f.chars.length > 0 && f.chars.every(c => chars.has(c)),
  };
}
const glob = g => new RegExp("^" + g.replace(/\\/g, "/").replace(/^\.\//, "").replace(/\/$/, "/**").replace(/\*\*\/|\*\*|\*|\?|[^*?]+/g, m => m === "**/" ? "(?:.*/)?" : m === "**" ? ".*" : m === "*" ? "[^/]*" : m === "?" ? "[^/]" : m.replace(/[.+^${}()|[\]\\]/g, "\\$&")) + "$");

const SAME = { 1: "l", i: "l", "|": "l", 0: "o" };
// What a name looks like at a glance. Both sides of a comparison go through this.
const glance = name => Array.from(name.normalize("NFKC")).map(c => tool.copies.get(c) || EXTRA[c] || c).join("").toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "")
  .replace(/./gsu, c => EXTRA[c] || tool.copies.get(c) || c).toLowerCase().replace(/[1i|0]/g, c => SAME[c]).replace(/rn/g, "m").replace(/vv/g, "w");
const EXTRA = Object.fromEntries(Object.entries({ пгтьмвнки: "nrtbmbhku", βετωπημ: "betwnnu", өѳєшɢɴɪʟʀʏʜʙ: "ooewgnilryhb", "łøđħŧ": "lodht" }).flatMap(([a, b]) => Array.from(a, (c, i) => [c, b[i]])));

// The part of a site name that anyone can register: google.com in mail.google.com, bank.co.uk in www.bank.co.uk.
const ENDING = /\.(?:(?:co|com|net|org|gov|gob|gouv|go|edu|ac|or|ne|mil|ltd|plc|nhs|police|sch)\.[a-z]{2}|(?:github|gitlab)\.io|(?:pages|workers)\.dev|(?:vercel|netlify|web|herokuapp)\.(?:app|com)|[^.]+)$/;
function owned(full) {
  const site = full.split("@").pop(), main = site.replace(ENDING, "").split(".").pop();
  return { main, own: main + (site.match(ENDING) || [""])[0] };
}

function protectedNames(file) {
  let text;
  try { text = decode(fs.readFileSync(file)); } catch (e) { throw new Problem(`${file}: ${e.message}`); }
  const out = [];
  for (const raw of text.replace(/^\ufeff/, "").split(/\r?\n/)) {
    const full = readable(raw.replace(/(^|\s)#.*$/, "").trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/.*$/, "").replace(/^www\./, ""));
    if (full) { const { main, own } = owned(full); out.push({ full, main, own, look: glance(main), whole: glance(full) }); }
  }
  if (!out.length) throw new Problem(`${file}: no names in it`);
  return out;
}

function copyOf(name, list) {
  const n = name.toLowerCase(), labels = n.split(/[.@]/), words = n.split(/[.@_-]+/);
  if (list.some(p => n === p.full)) return null;
  const mine = list.some(p => p.own.includes(".") && (n === p.own || n.endsWith("." + p.own) || n.endsWith("@" + p.own)));
  if (!mine) for (const p of list) {
    const hit = [...labels, ...words].find(w => w !== p.main && glance(w) === p.look) || Array.from(p.look).length >= 6 && labels.find(w => glance(w).includes(p.look) && !w.includes(p.main));
    if (hit) return { level: "alert", kind: "protected", word: name, reads: p.full, part: n.length === name.length ? name.slice(n.indexOf(hit)).slice(0, hit.length) : hit, chars: Array.from(hit).filter(c => c > "~") };
  }
  const look = glance(n), whole = list.find(p => p.whole === look);
  if (whole) return { level: "alert", kind: "protected", word: name, reads: whole.full, part: name, chars: Array.from(n).filter(c => c > "~") };
  if (mine) return null;
  const same = list.find(p => p.full.includes(".") && n.includes(".") && words.includes(p.main));
  return same ? { level: "note", kind: "protected", word: name, reads: same.full, same: true, chars: [] } : null;
}

function checkNames(lines, list) {
  const out = [];
  lines.forEach((line, block) => {
    const at = line.search(/[^\s\ufeff]/), raw = line.slice(Math.max(0, at)).trimEnd();
    if (at < 0) return;
    const bare = raw.replace(/^[a-z][a-z0-9+.-]*:\/\//i, "").replace(/[\/?#].*$/s, "").replace(/:\d+$/, "");
    const name = readable(bare), places = [[block, at, at + raw.length]];
    // Each name stands alone, so its neighbors in the list cannot make it look ordinary.
    const r = plainText(name) && !list ? { alerts: [], notes: [], words: [] } : tool.check(name);
    const copy = list && copyOf(name.replace(/\.$/, ""), list);
    if (copy) out.push({ ...copy, places });
    if (copy && copy.level === "alert") return;  // it already says everything
    for (const [level, items] of [["alert", r.alerts], ["note", r.notes], ["word", r.words]]) for (const { spans, ...f } of items) out.push({ ...f, level, places, ...name !== bare && { host: bare } });
  });
  return out;
}

const why = f => f.kind !== "protected" ? tool.why(f) : f.same ? `Uses the name of ${f.reads} on another site.` : `“${f.part}” passes for ${f.reads}.`;

// Colors in a saved log, and the page breaks that old source files have.
const ordinary = (f, all) => f.level === "alert" && f.kind === "hidden" && !f.message && (f.chars.every(c => c === "\f")
  // Other control codes in a string of source code. Only a backspace and an escape can change what a terminal shows.
  || f.chars.every(c => c < " " && c !== "\b" && c !== "\x1b") && f.places.every(([b, s, e]) => !(/[\p{L}\p{N}]$/u.test(all[b].slice(Math.max(0, s - 2), s)) && /^[\p{L}\p{N}]/u.test(all[b].slice(e, e + 2))))
  || f.chars.length === 1 && f.chars[0] === "\x1b" && f.places.every(([b, , e]) => color(all[b].slice(e, e + 60))));
// Not the codes that conceal text (8) or erase what stands before it. In 38;5;8 the 8 is only a color number.
const color = t => { const m = t.match(/^\[(?:0?K|([\d;]*)m)/); return !!m && !(m[1] || "").replace(/(^|;)0*[345]8;(?:0*5;\d*|0*2;\d*;\d*;\d*)/g, "$1").split(";").some(p => +p === 8); };

// One text cut into lines -> findings with line and column. A file can come in several pieces.
function* lookAt(file, texts, o, lines) {
  let done = 0;
  for (const text of texts) {
    const all = text.split("\n"), found = o.names ? checkNames(all.map(l => l.replace(/\r$/, "")), o.list) : tool.merge([...tool.parts(all, o.notes)].flat());
    const offsets = new Map(), columns = new Map();
    for (const f of found) for (const [b, s, e] of f.places) if (offsets.has(b)) offsets.get(b).push(s, e); else offsets.set(b, [s, e]);
    for (const [b, list] of offsets) {
      const m = new Map(), l = all[b];
      let i = 0, n = 1;
      for (const x of list.sort((p, q) => p - q)) { for (; i < x; n++) i += l.codePointAt(i) > 0xffff ? 2 : 1; m.set(x, n); }
      columns.set(b, m);
    }
    for (const f of found) {
      if (ordinary(f, all)) f.level = "note";
      const places = f.places.map(([b, s, e]) => ({ line: done + b + 1, column: columns.get(b).get(s), end: columns.get(b).get(e) })).filter(p => !lines || lines.has(p.line));
      if (places.length) yield { ...f, file, places };
    }
    done += all.length - 1;
  }
}

function main(argv) {
  const o = options(argv);
  if (o.help) return void process.stdout.write(HELP + "\n");
  if (o.version) return void process.stdout.write(VERSION + "\n");
  if (o.protect) o.list = protectedNames(o.protect);
  const allow = allowed(o.allow), found = [];
  let files = 0, skipped = 0, accepted = 0;
  const keep = f => {
    if (f.level !== "alert" && !(f.level === "word" && f.lone) && !o.notes) return;
    if (allow.finding(f)) accepted++; else found.push(f);
  };
  // A file can hide its kind in its own name, as in "invoice\u202Efdp.exe".
  // Cut at the dots, or ".txt" would make the name before it a site. A name in one alphabet is simply a name.
  const fileName = name => { for (const f of lookAt(name, [name.replace(/[\\/.]/g, "\n")], {})) keep({ ...f, places: [], inName: true, lone: false, level: f.whole ? "note" : f.level }); };
  if (o.staged || o.diff) {
    for (const { name, data, added } of changed(o)) {
      if (allow.path(name)) continue;
      fileName(name);
      if (binary(data)) { skipped++; continue; }
      files++;
      for (const f of lookAt(name, [decode(data)], o, added)) keep(f);
    }
  } else {
    if (!o.paths.length && process.stdin.isTTY) return void process.stdout.write(HELP + "\n");
    for (const p of o.paths.length ? o.paths : ["-"]) for (const name of p === "-" ? ["-"] : walk(p)) {
      if (name !== "-") { if (allow.path(name)) continue; fileName(name); }
      let fd;
      try {
        fd = name === "-" ? 0 : fs.openSync(name, "r");
        let isBinary = false;
        const texts = (function* () { for (const t of pieces(fd)) if (t === null) isBinary = true; else yield t; })();
        for (const f of lookAt(name === "-" ? "<input>" : name, texts, o)) keep(f);
        if (isBinary) skipped++; else files++;
      } catch (e) { problem(`${name}: ${e.message}`); } finally { if (fd) fs.closeSync(fd); }
    }
  }
  const order = { alert: 0, word: 1, note: 2 };
  // One entry for each finding in a file, however often it occurs there.
  const merged = new Map();
  for (const f of found) {
    const k = [f.file, f.inName, f.level, f.kind, f.word || f.near, f.name, f.message].join("\0");
    if (merged.has(k)) for (const p of f.places) merged.get(k).places.push(p); else merged.set(k, f);
  }
  const nth = new Map([...merged.values()].map(f => f.file).map((x, i) => [x, i])), first = f => f.places.length ? f.places[0].line * 1e6 + f.places[0].column : 0;
  const all = [...merged.values()].sort((a, b) => order[a.level] - order[b.level] || nth.get(a.file) - nth.get(b.file) || first(a) - first(b));
  const serious = all.filter(f => f.level !== "note").length;
  ({ text: asText, json: asJson, sarif: asSarif })[o.format](all, { files, skipped, accepted, serious });
  process.exitCode = problems.length ? 2 : all.some(f => f.level === "alert" || f.level === "word" && f.lone) ? 1 : 0;
}

const says = f => why(f) + (f.message ? ` Hidden message: “${clip(f.message, FULL)}”.` : "");
function asText(all, { files, skipped, accepted }) {
  const out = [];
  for (const f of all) {
    const where = f.inName ? `${shown(f.file)}: in the file name` : `${shown(f.file)}:${f.places[0].line}:${f.places[0].column}`;
    const label = f.level === "alert" ? "" : f.level === "word" && f.lone ? "check: " : "note: ", detail = tool.describe(f);
    out.push(`${where}: ${label}${shown(clip((f.word || f.near || "").replace(/\s+/g, " ")), f.chars)}`, `    ${shown(clip(says(f), 400))}`);
    if (detail) out.push(`    ${shown(detail)}`);
    if (f.places.length > 1) out.push(`    Also in ${f.places.length - 1} more ${f.places.length === 2 ? "place" : "places"}${f.places.length < 12 ? ": " + f.places.slice(1).map(p => `${p.line}:${p.column}`).join(", ") : ""}`);
  }
  const n = all.filter(f => f.level !== "note").length, notes = all.length - n;
  const plural = (k, one) => `${k} ${one}${k === 1 ? "" : "s"}`;
  out.push(`${n ? plural(n, "thing") + " to look at" : "Nothing found by these checks"}${notes ? `, ${plural(notes, "note")}` : ""}. ${plural(files, "file")} checked${skipped ? `, ${skipped} binary skipped` : ""}${accepted ? `, ${accepted} accepted by the allow list` : ""}.`);
  process.stdout.write(out.join("\n") + "\n");
}

const plainFinding = f => ({ file: f.file, inFileName: !!f.inName, level: f.level === "alert" ? "alert" : f.lone ? "check" : "note", kind: f.kind, text: f.word || f.near || "", reads: f.reads, why: says(f), message: f.message || undefined, characters: [...new Set(f.chars || [])].map(code), places: f.places });
// Everything outside plain English is written as \uXXXX, so a report cannot carry hidden characters either.
const json = (v, space) => JSON.stringify(v, null, space).replace(/[^\n -~]/g, c => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
const asJson = (all, { files, skipped, accepted }) => process.stdout.write(json({ version: VERSION, files, skipped, accepted, findings: all.map(plainFinding) }, 2) + "\n");

function asSarif(all) {
  const RULES = { mixed: "Letters from several alphabets in one word", copy: "Characters that pass for others", hidden: "Hidden characters", sign: "Sign that passes for another", address: "Site address with lookalike letters", protected: "Name that passes for a protected one", joined: "One character for several letters", space: "Unusual space", ascii: "Easily confused plain letters" };
  const uri = f => f === "<input>" ? "stdin" : f.split(/[\\/]/).map(encodeURIComponent).join("/").replace(/^([A-Za-z])%3A\//, "file:///$1:/");
  const results = all.flatMap(f => (f.places.length ? f.places : [null]).map(p => ({
    ruleId: f.kind, level: f.level === "alert" ? "error" : f.lone ? "warning" : "note",
    message: { text: shown(clip(`${f.word ? f.word + ": " : ""}${says(f)} ${tool.describe(f)}`, 900)).trim() },
    locations: [{ physicalLocation: { artifactLocation: { uri: uri(f.file) }, ...p && { region: { startLine: p.line, startColumn: p.column, endColumn: p.end } } } }],
  })));
  process.stdout.write(json({ $schema: "https://json.schemastore.org/sarif-2.1.0.json", version: "2.1.0", runs: [{ tool: { driver: { name: "lookalike", version: VERSION, rules: Object.entries(RULES).map(([id, text]) => ({ id, shortDescription: { text } })) } }, columnKind: "unicodeCodePoints", results }] }, 1) + "\n");
}

process.stdout.on("error", e => { if (e.code === "EPIPE") process.exit(process.exitCode); throw e; });
try { main(process.argv.slice(2)); } catch (e) {
  problem(e instanceof Problem ? e.message : `internal error: ${e.message}`);
  process.exitCode = 2;
}
