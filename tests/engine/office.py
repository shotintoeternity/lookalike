"""Count the blocks and labels LibreOffice draws, and compare with HarfBuzz. Linux, needs soffice and pdftotext.

  office.py folder       after make.py folder. One paragraph per sample on a very wide page, printed to PDF three times.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.sax.saxutils import escape

src, SIZE, LINE, ROWS = Path(sys.argv[1]), 4, 16, 400
data = json.loads((src / "data.json").read_text("utf-8"))
DOC = """<?xml version="1.0" encoding="UTF-8"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text"><office:font-face-decls><style:font-face style:name="F" svg:font-family="'{f}'"/></office:font-face-decls><office:styles><style:default-style style:family="paragraph"><style:text-properties style:font-name="F" style:font-name-asian="F" style:font-name-complex="F" fo:font-size="{s}pt" style:font-size-asian="{s}pt" style:font-size-complex="{s}pt"/></style:default-style></office:styles><office:automatic-styles><style:style style:name="P" style:family="paragraph"><style:paragraph-properties fo:line-height="{l}pt" fo:margin-top="0pt" fo:margin-bottom="0pt" fo:text-align="left" style:writing-mode="lr-tb"/></style:style><style:style style:name="B" style:family="paragraph" style:parent-style-name="P"><style:paragraph-properties fo:break-before="page" fo:line-height="{l}pt" fo:margin-top="0pt" fo:margin-bottom="0pt" fo:text-align="left" style:writing-mode="lr-tb"/></style:style><style:page-layout style:name="L"><style:page-layout-properties fo:page-width="8000pt" fo:page-height="{h}pt" fo:margin="0pt"/></style:page-layout></office:automatic-styles><office:master-styles><style:master-page style:name="Standard" style:page-layout-name="L"/></office:master-styles><office:body><office:text>{body}</office:text></office:body></office:document>"""


def ends(font, kind):
    """The right edge of every sample, in points."""
    home = Path(tempfile.mkdtemp())
    (home / ".fonts").mkdir()
    shutil.copy(src / f"{font['name']}-{kind}{font['suffix']}", home / ".fonts")
    family = font["name"].split("-")[0].replace("Lookalike", "Lookalike ")
    body = "".join(f'<text:p text:style-name="{"B" if i and not i % ROWS else "P"}">{escape(re.sub(r"  +", " ", t))}|</text:p>' for i, (_, t) in enumerate(data["samples"]))
    (home / "t.fodt").write_text(DOC.format(f=family, s=SIZE, l=LINE, h=LINE * (ROWS + 4), body=body), "utf-8")
    subprocess.run(["soffice", f"-env:UserInstallation=file://{home}/p", "--headless", "--convert-to", "pdf", "--outdir", str(home), str(home / "t.fodt")], env={**os.environ, "HOME": str(home)}, check=True, capture_output=True, timeout=100)
    out, page = {}, -1
    for line in subprocess.run(["pdftotext", "-bbox", str(home / "t.pdf"), "-"], check=True, capture_output=True, text=True).stdout.splitlines():
        page += "<page " in line
        if m := re.search(r'xMax="([\d.]+)" yMax="([\d.]+)"', line):
            row = page * ROWS + int((float(m[2]) - 1) // LINE)
            out[row] = max(out.get(row, 0), float(m[1]))
    print(font["name"], kind, page + 1, "pages", subprocess.run(["pdffonts", str(home / "t.pdf")], capture_output=True, text=True).stdout.split("\n")[2][:60], flush=True)
    return out


with ThreadPoolExecutor(6) as pool:
    got = {(f["name"], k): pool.submit(ends, f, k) for f in data["fonts"] for k in ("plain", "block", "label")}
for f in data["fonts"]:
    plain = got[f["name"], "plain"].result()
    for i, k in enumerate(("block", "label")):
        wide = got[f["name"], k].result()
        n = [round((wide.get(j, 0) - plain.get(j, 0)) / (data["wider"] / f["upem"] * SIZE), 1) for j in range(len(data["samples"]))]
        bad = [(s, x, w[i]) for s, x, w in zip(data["samples"], n, f["want"]) if abs(x - w[i]) > .15]
        print(f"LibreOffice {f['name']} {k}s: {len(n) - len(bad)} of {len(n)} as expected")
        for (key, t), x, w in bad[:int(os.environ.get("SHOW", 14))]:
            print("   ", key, repr(t[:50]), "drawn", x, "expected", w)
