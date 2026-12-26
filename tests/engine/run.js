// node tests/engine/run.js folder [chromium firefox webkit]   (run make.py into the folder first)
// Counts the blocks and labels each browser draws and compares them with HarfBuzz. Needs playwright-core.
// WebKit measures a page word by word but draws whole lines, so it is asked through a canvas. Chromium is the other way round.
const fs = require("fs"), http = require("http"), path = require("path"), { report } = require("./report.js");
const [dir, ...which] = process.argv.slice(2), data = JSON.parse(fs.readFileSync(path.join(dir, "data.json"), "utf8"));
const server = http.createServer((q, r) => { const f = path.join(dir, path.basename(q.url)); if (q.url === "/" || !fs.existsSync(f)) return r.end("<!doctype html><meta charset=utf-8><body lang=en>"); fs.createReadStream(f).pipe(r); });
server.listen(0, async () => {
  const pw = require("playwright-core"); let fine = true;
  for (const b of which.length ? which : ["chromium", "firefox", "webkit"]) {
    const browser = await pw[b].launch(), page = await browser.newPage();
    await page.goto(`http://localhost:${server.address().port}/`);
    await page.addScriptTag({ path: path.join(__dirname, "measure.js") });
    const got = await page.evaluate(d => measure(d), { ...data, canvas: b === "webkit" });
    fine = report(`${b} ${browser.version()}`, data, got) && fine;
    await browser.close();
  }
  server.close(); process.exitCode = fine ? 0 : 1;
});
