// Compares the blocks and labels a text engine drew with what HarfBuzz draws.
// node tests/engine/report.js name folder result.json     result.json: for each font, for each sample, [blocks, labels]
const fs = require("fs"), path = require("path");
// Some engines cut text up differently, and many remove some hidden characters before the font sees them.
const PASS = { "fakes marked": .95, "real text left clean": .95, "hidden characters shown": .3 };
// Android apps give the font one word at a time, so a real word such as Russian "а" looks like a fake. No font can tell.
if (process.env.BY_WORD) Object.assign(PASS, { "fakes marked": .85, "real text left clean": .7 });

// A line in the log, and a row in the summary of a run on GitHub.
function row(name, what, good, all) {
  console.log(`${name}, ${what}: ${good} of ${all}`);
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, `| ${name} | ${what} | ${good} of ${all} |\n`);
}
function report(name, data, got) {
  let fine = got.length === data.fonts.length;
  data.fonts.forEach((f, i) => {
    const all = data.samples.map(([id, t], j) => ({ id, t, want: f.want[j], got: got[i]?.[j] || [] })), same = (x, k) => Math.abs(x.got[k] - x.want[k]) < .3;
    const groups = { "fakes marked": [all.filter(x => x.want[0]), x => same(x, 0)], "real text left clean": [all.filter(x => !x.want[0] && !x.want[1]), x => same(x, 0) && same(x, 1)], "hidden characters shown": [all.filter(x => x.want[1]), x => same(x, 1)] };
    for (const [what, [list, ok]] of Object.entries(groups)) {
      const bad = list.filter(x => !ok(x));
      row(name, `${f.name}, ${what}`, list.length - bad.length, list.length);
      if (bad.length > list.length * (1 - PASS[what])) { fine = false; console.log("    too few"); }
      for (const x of bad.slice(0, process.env.SHOW || 12)) console.log("   ", x.id, JSON.stringify(x.t.slice(0, 50)), "blocks and labels", x.got.join(" "), "expected", x.want.join(" "));
    }
  });
  return fine;
}
module.exports = { report, row };
if (require.main === module) {
  const [name, dir, file] = process.argv.slice(2), read = f => JSON.parse(fs.readFileSync(f, "utf8"));
  process.exitCode = report(name, read(path.join(dir, "data.json")), read(file)) ? 0 : 1;
}
