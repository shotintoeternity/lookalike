// node tests/engine/run.js folder [chromium firefox webkit]   (run make.py into the folder first)
// Counts the blocks and labels each browser draws and compares them with HarfBuzz. Needs playwright-core.
// WebKit measures a page word by word but draws whole lines, so it is asked through a canvas. Chromium is the other way round.
const fs = require("fs"), http = require("http"), path = require("path");
const [dir, ...which] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(path.join(dir, "data.json"), "utf8"));
const server = http.createServer((q, r) => { const f = path.join(dir, path.basename(q.url)); if (q.url === "/" || !fs.existsSync(f)) return r.end("<!doctype html><meta charset=utf-8><body lang=en>"); fs.createReadStream(f).pipe(r); });
async function measure({ fonts, samples, wider, canvas }) {
  const out = [], size = 20, pen = document.createElement("canvas").getContext("2d"), line = document.createElement("span");
  line.style.cssText = `position:absolute;white-space:pre;font-size:${size}px`; document.body.append(line);
  for (const f of fonts) {
    for (const k of ["plain", "block", "label"]) { const face = new FontFace(f.name + k, `url(/${f.name}-${k}${f.suffix})`); await face.load(); document.fonts.add(face); }
    const width = (t, k) => { if (canvas) { pen.font = `${size}px "${f.name}${k}"`; return pen.measureText(t).width; } line.style.fontFamily = `"${f.name}${k}"`; line.textContent = t; return line.getBoundingClientRect().width; };
    out.push(samples.map(([, t]) => { const w = width(t, "plain"); return ["block", "label"].map(k => Math.round((width(t, k) - w) / (wider / f.upem * size) * 10) / 10); }));
  }
  return out;
}
server.listen(0, async () => {
  const pw = require("playwright-core"); let failed = 0;
  for (const b of which.length ? which : ["chromium", "firefox", "webkit"]) {
    const browser = await pw[b].launch(), page = await browser.newPage();
    await page.goto(`http://localhost:${server.address().port}/`);
    const got = await page.evaluate(measure, { ...data, canvas: b === "webkit" });
    data.fonts.forEach((f, i) => [0, 1].forEach(k => {
      const bad = data.samples.map(([id, t], j) => [id, t, got[i][j][k], f.want[j][k]]).filter(x => x[2] !== x[3]);
      if (!k) failed += bad.length;
      console.log(`${b} ${browser.version()} ${f.name} ${["blocks", "labels"][k]}: ${data.samples.length - bad.length} of ${data.samples.length} as expected`);
      for (const x of bad.slice(0, process.env.SHOW || 12)) console.log("   ", x[0], JSON.stringify(x[1].slice(0, 50)), "drawn", x[2], "expected", x[3]);
    }));
    await browser.close();
  }
  server.close(); process.exitCode = failed ? 1 : 0;
});
