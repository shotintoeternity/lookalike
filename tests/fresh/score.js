// node tests/fresh/score.js [-v]   (run score.py first). The shared checker on the same samples. CHECK names another copy of check.js.
const fs = require("fs"), path = require("path"), root = path.join(__dirname, "../.."), read = f => JSON.parse(fs.readFileSync(path.join(root, "build", f), "utf8"));
const check = require(process.env.CHECK || "../../scripts/check.js"), verbose = process.argv.includes("-v");
const pairs = s => new Map(Array.from(s).flatMap((c, i, all) => i % 2 ? [] : [[c, all[i + 1]]]));
const copies = new Map(Object.entries(read("copies.json"))), [han, rare] = read("han.json").map(pairs), parts = {};
for (const s of read("fresh.json")) {
  const r = check(s.text, copies, han, rare), level = r.alerts.length ? 2 : r.notes.length + r.words.length ? 1 : 0;
  (parts[s.part] ||= []).push([level, s, r]);
}
let all = [0, 0, 0];
for (const [part, rows] of Object.entries(parts)) {
  const n = k => rows.filter(r => r[0] === k).length, honest = part.startsWith("honest");
  if (!honest) all = all.map((x, k) => x + n(k));
  console.log(honest ? `honest text: ${n(2)} of ${rows.length} samples raise an alert, ${n(1)} only a note` : `${part.padEnd(8)}${n(2)} alerts, ${n(1)} notes, ${n(0)} missed, of ${rows.length}`);
  if (verbose) for (const [k, s, r] of rows) if (honest ? k === 2 : k < 2) console.log("   ", k ? honest ? "ALERT" : "note" : "MISS", s.id, s.raw.slice(0, 110), "|", honest ? r.alerts.map(a => a.word || a.name || a.kind).slice(0, 3).join(", ") : s.why);
}
console.log(`all     ${all[2]} alerts, ${all[1]} notes, ${all[0]} missed, of ${all[0] + all[1] + all[2]}`);
