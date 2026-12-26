// node tests/tools.test.js   (run scripts/make_tools.py first) Tests the shared report code and the built command-line checker.
const fs = require("fs"), os = require("os"), path = require("path"), url = require("url"), assert = require("assert"), { spawnSync } = require("child_process");
const root = path.join(__dirname, ".."), read = f => JSON.parse(fs.readFileSync(path.join(root, f), "utf8"));
const check = require("../scripts/check.js"), { makeReport, plainText, readable, calmer } = require("../scripts/report.js"), data = read("build/check-data.json"), tool = makeReport(check, data);

// Nothing that the rules know may count as plain.
for (const c of [...data.copies.map(x => x[0]), ...tool.han.keys(), ...tool.rare.keys(), "ı", "ğ", "Ş", "İ", "\u00ad", "\u200b", "\u202e", "\x1b", "\x7f", "\x85", "\ufeff", "\u2066", "ɢ", "п"]) assert(!plainText(c), c);

// Read in blocks or at once, the same alerts.
const alerts = t => tool.check(t).alerts.map(f => f.kind === "sign" ? f.chars[0] : f.word || f.name).sort(), split = t => [...new Set(tool.checkBlocks(t.split("\n")).filter(f => f.level === "alert").map(f => f.kind === "sign" ? f.chars[0] : f.word || f.name))].sort();
let n = 0, differ = [];
const samples = [...read("build/attacks.json").map(a => a.text), ...Object.values(read("build/legit.json")).flat(), ...["set1", "set2"].flatMap(f => read(`tests/fresh/${f}.json`).map(s => s.text.replace(/\{U\+([0-9A-Fa-f]+)\}/g, (_, h) => String.fromCodePoint(parseInt(h, 16)))))];
for (const t of samples) { n++; const a = [...new Set(alerts(t))], b = split(t); if (a.join("|") !== b.join("|")) differ.push([t.slice(0, 70), a.slice(0, 4), b.slice(0, 4)]); }
console.log(`${n} samples read in blocks, ${differ.length} differ`);
if (differ.length) console.log(differ.slice(0, 12));
assert(differ.length <= 2);
// A place always points at the characters named, also in a line longer than one part.
const long = "слово и дело ".repeat(9000) + "p\u0430ypal " + "слово ".repeat(9000), hit = tool.checkBlocks(["x", long]).filter(f => f.level === "alert");
assert.equal(hit.length, 1); assert.deepEqual(hit[0].places.map(([b, s, e]) => [b, long.slice(s, e)]), [[1, "p\u0430ypal"]]);
for (const h of ["münchen.de", "аррӏе.com", "россия.рф", "日本語.jp", "ليهمابتكلموشعربي.com", "他们为什么不说中文.cn", "a-bü.example", "\u{20bb7}野家.jp"]) assert.equal(readable(url.domainToASCII(h)), h.normalize("NFKC"));
assert.equal(readable("xn--99999999999.com"), "xn--99999999999.com");
assert.equal(tool.address("xn--mnchen-3ya.de"), null); assert.equal(tool.address("xn--80ak6aa92e.com").reads, "apple.com");
const web = (t, before, after) => calmer({ ...tool.checkBlocks([t])[0] }, before, after).level;
assert.equal(web("ad\u200bmin", "d", "m"), "alert"); assert.equal(web("a/\u200bb", "a/", "b"), "note"); assert.equal(web("a \u202eb", " ", "b"), "alert");

// Found in review. First what must be reported, then what must stay quiet.
const level = t => { const f = tool.checkBlocks([t].flat()); return f.some(x => x.level === "alert") ? "alert" : f.some(x => x.level === "note") ? "note" : "none"; };
assert.equal(tool.checkBlocks(["it´s paypal.com∕login"]).length, 2);
for (const t of ["раура.укр", "аррӏе.укр", "pay\u2068pal\u2069", "\\nаdmin", "%sаpple", "[check-іn]", "https：//paypal.com", "https://google.com＠evil.com", "paypal．com", "НАТО.com", "visа", "PAYPАL", "windowsа.com", "paypa│.com", "pay\ufe0fpal", ["ɡoogle.com", "ʃ"], ["paypaı.com", "Şimdi"], ["Your ΑΜΑΖΟΝ account", "λόγ"], ["Pay with сосо here", "xжx"]]) assert.equal(level(t), "alert", String(t));
for (const t of ["https://хата.укр/", "info@мон.укр", '"\\nПривет"', '"%sа и текст"', "/[a-zа-я]/", "电话：010-1234 邮箱：a@b.cn", "EN DE СР РУС", "Hi \u2068Anna\u2069, see \u2068report.pdf\u2069", "[x](#\ufe0f-install)", "Обновил Windowsом, наш PRщик рад объявить", "News│Site"]) assert.notEqual(level(t), "alert", String(t));
assert.equal(tool.address("google.xn--comsearch-ng4e.evil.com").reads, "google.com/search.evil.com");
{ const t = Date.now(); tool.checkBlocks(["✓ " + "a1".repeat(100000)]); assert(Date.now() - t < 3000, "one long line"); }

// The built command.
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lookalike-cli-")), bin = path.join(root, "dist/cli/lookalike.js");
const put = (f, t) => { fs.mkdirSync(path.dirname(path.join(dir, f)), { recursive: true }); fs.writeFileSync(path.join(dir, f), t); };
const run = (args, input) => { const r = spawnSync(process.execPath, [bin, ...args], { cwd: dir, input: input ?? "", encoding: "utf8" }); return { code: r.status, out: r.stdout, err: r.stderr, json: args.includes("--format=json") ? JSON.parse(r.stdout) : null }; };
const git = (...a) => { const r = spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false", "-c", "core.hooksPath=/dev/null", ...a], { cwd: dir, encoding: "utf8" }); assert.equal(r.status, 0, r.stderr); return r.stdout; };
try {
  put("src/ok.js", "const a = 1;\nПривет, жду объяснений\n"); put("src/bad.js", "one\r\n  sign in at p\u0430ypal.com\r\nad\u200bmin\r\n"); put("bin.dat", Buffer.from([1, 0, 2, 0xd0, 0xb0]));
  put("wide.txt", Buffer.concat([Buffer.from([255, 254]), Buffer.from("a\nx g\u043eogle\n", "utf16le")])); put("node_modules/x.js", "p\u0430ypal");
  let r = run(["--format=json", "."]);
  assert.equal(r.code, 1); assert.equal(r.json.files, 3); assert.equal(r.json.skipped, 1);
assert.deepEqual(r.json.findings.map(f => [f.file, f.text, f.places[0].line, f.places[0].column]), [[path.join("src", "bad.js"), "p\u0430ypal", 2, 14], [path.join("src", "bad.js"), "ad▯min", 3, 3], ["wide.txt", "g\u043eogle", 2, 3]]);
  assert(/^[\n -~]*$/.test(run(["--format=json", "src"]).out), "the report is plain");
  assert.equal(run(["src/ok.js"]).code, 0); assert.equal(run(["missing"]).code, 2); assert.equal(run(["--nope"]).code, 2); assert.equal(run(["src/ok.js", "missing"]).code, 2);
  assert.equal(run([], "g\u043eogle").code, 1); assert.equal(run(["-"], "google").code, 0); assert.equal(run([], "").code, 0);
  // Nothing in a file can act on the terminal.
  r = run([], "\x1b]0;title\x07 g\u043eogle\u202e \x9b31m \x1b[31mred\x1b[0m\r\n");
  assert(!/[\x00-\x09\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/.test(r.out + r.err), JSON.stringify(r.out));
  assert.equal(run([], "\x1b[31mred\x1b[0m\n\x1b[1;32mok\x1b[0m\n").code, 0);
  const sarif = JSON.parse(run(["--format", "sarif", "src"]).out).runs[0];
  assert.equal(sarif.results.length, 2); assert.equal(sarif.results[0].locations[0].physicalLocation.artifactLocation.uri, "src/bad.js"); assert.equal(sarif.results[0].locations[0].physicalLocation.region.startLine, 2);
  // Pieces: a hit at the end of a file larger than one read, with the right line.
  put("big.log", "2026-01-01 GET /index.html 200 ok\n".repeat(400000) + "GET g\u043eogle\n"); r = run(["--format=json", "big.log"]);
  assert.equal(r.json.findings[0].places[0].line, 400001); fs.rmSync(path.join(dir, "big.log"));
  // Accepted findings.
  put(".lookalike-allow", "# ours\np\u0430ypal\nU+200B  # needed\npath: wide.*\n"); r = run(["--format=json", "."]);
  assert.equal(r.code, 0); assert.equal(r.json.accepted, 3);  // two in the file and one in the list itself
  fs.rmSync(path.join(dir, ".lookalike-allow"));
  // Names.
  put("ours", "paypal.com\nlinkedin # brand\n"); const names = t => run(["--names", "--protect", "ours", "--format=json"], t).json.findings.map(f => f.text);
  for (const t of ["paypa1.com", "paypaI.com", "secure-paypa1.net", "xn--pypal-4ve.com", "l1nkedln", "https://paypa1.com/x?y", "\u0440\u0430\u0443\u0440\u0430\u04cf", "paypa1login.com"]) assert.equal(names(t + "\n").length, 1, t);
  for (const t of ["paypal.com", "www.paypal.com", "PayPal.com", "linkedin", "example.com", "münchen.de", "россия.рф", "paypal.net", ""]) assert.equal(names(t + "\n").length, 0, t);
  // Git: only added lines, odd file names, lines that look like headers.
  git("init", "-q"); git("add", "src/bad.js"); git("commit", "-qm", "1");
  put("src/bad.js", "one\r\n  sign in at p\u0430ypal.com\r\nad\u200bmin\r\nnew g\u043eogle\r\n"); put("Лист б.txt", "++ b/x\n@@ -1 +1 @@\nnetfl\u0456x\n"); git("add", "src/bad.js", "Лист б.txt");
  r = run(["--staged", "--format=json"]);
  assert.deepEqual(r.json.findings.map(f => [f.text, f.places[0].line]).sort(), [["g\u043eogle", 4], ["netfl\u0456x", 3]].sort()); assert.equal(r.code, 1);
  git("commit", "-qm", "2"); put("src/bad.js", "changed\n"); assert.equal(run(["--staged"]).code, 0);
  assert.equal(run(["--diff", "HEAD~1..HEAD", "--format=json"]).json.findings.length, 2); assert.equal(run(["--diff", "HEAD~1..HEAD", "src", "--format=json"]).json.findings.length, 1); assert.equal(run(["--diff", "HEAD"]).code, 0);
  assert.equal(run(["--diff", "nothing"]).code, 2); assert.equal(run(["--diff", "--output=x"]).code, 2);
  // The same folder by its short Windows name, such as RUNNER~1.
  if (process.platform === "win32") { const short = spawnSync("cmd", ["/d", "/c", `for %I in ("${dir}") do @echo %~sI`], { encoding: "utf8", windowsVerbatimArguments: true }).stdout.trim(); assert(short.includes("~"), short); assert.match(spawnSync(process.execPath, [bin, "--diff", "HEAD~1..HEAD", "src"], { cwd: short, encoding: "utf8" }).stdout, /1 thing to look at/m); }
  const inside = spawnSync(process.execPath, [bin, "--diff", "HEAD~1..HEAD", "."], { cwd: path.join(dir, "src"), encoding: "utf8" }); assert.match(inside.stdout, /^1 thing to look at/m);
  // A git.exe in the folder under check must not run.
  if (process.platform === "win32") { fs.copyFileSync(process.execPath, path.join(dir, "git.exe")); put("rev-parse", "require('fs').writeFileSync('planted', '')"); const env = { ...process.env }; delete env.NoDefaultCurrentDirectoryInExePath;
    spawnSync(process.execPath, [bin, "--staged"], { cwd: dir, env }); assert(!fs.existsSync(path.join(dir, "planted")), "a planted git ran"); fs.rmSync(path.join(dir, "git.exe")); fs.rmSync(path.join(dir, "rev-parse")); }
  // Git settings, one commit ranges, a last line with no end, concealed text, one very long line, and the checker itself.
  put("gap.txt", "a\nb\nc\nd\ne\n"); git("add", "gap.txt"); git("commit", "-qm", "3"); put("gap.txt", "a\nb\nX\nd\np\u0430ypal\n"); git("add", "gap.txt"); git("config", "diff.interHunkContext", "3");
  assert.equal(run(["--staged"]).code, 1); git("commit", "-qm", "4"); put("gap.txt", "ok\n"); git("add", "gap.txt"); git("commit", "-qm", "5"); assert.equal(run(["--diff", "HEAD~1^!"]).code, 1);
  assert.equal(run([], "Привет, жду объяснений\nНаука").code, 0);
  for (const t of ["safe\x1b[2K\rshown", "\x1b[8msecret\x1b[0m", "\x1b[31;8mx"]) assert.equal(run([], t + "\n").code, 1, JSON.stringify(t));
  for (const t of ["\x1b[38;5;8mgray\x1b[0m", "10%\x1b[K\r20%", '["\x03", "cancel"]']) assert.equal(run([], t + "\n").code, 0, JSON.stringify(t));
  { const t = Date.now(); assert.equal(run([], "p\u0430ypal ".repeat(40000)).code, 1); assert(Date.now() - t < 8000, "many on one line"); }
  assert.equal(run([bin]).code, 0, "the checker reports itself");
  // Protected names with a part in front, and addresses.
  put("ours", "mail.google.com\nceo@google.com\n");
  for (const t of ["mail.g00gle.com", "g00gle.com", "ceo@g00gle.com"]) assert.equal(names(t + "\n").length, 1, t);
  for (const t of ["mall.com", "mail.yahoo.com", "accounts.google.com", "bob@google.com"]) assert.equal(names(t + "\n").length, 0, t);
  put("invoice\u200b.txt", "x"); assert.equal(run(["invoice\u200b.txt"]).code, 1);
  console.log("command line passed");
} finally { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 }); }
