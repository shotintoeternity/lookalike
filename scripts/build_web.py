"""Small web fonts in dist/web: whole Latin, Greek, Cyrillic, Armenian and Cherokee alphabets, their marks and every label.
A copy from another script, such as a Hebrew or Lao letter, comes from the reader's own fonts and shows no block.

A smaller cut of letters would mark genuine text, because the rules look for the letters
around a lookalike. Keep the whole alphabets.
"""
import shutil
from concurrent.futures import ProcessPoolExecutor
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from build import ROOT, TAGS
from build_text import HIDDEN, IN_CONTEXT, JOINERS, LATIN, SELECTORS, UNASSIGNED, always
from sources import scripts

ALPHABETS = {"Cyrillic", "Greek", "Armenian", "Cherokee"}


def wanted():
    sc = scripts()
    out = {c for c in sc if sc[c] & ALPHABETS} - set(range(0x1C80, 0x1C90))
    out |= set(range(32, 0x250)) | set(range(0x1E00, 0x1F00)) | set(range(0x2010, 0x2028)) | set(range(0x2030, 0x205F))
    out |= {0x20AC, 0x20BD, 0x20B4, 0x20BA, 0x20BF, 0x2116, 0x2122, 0x2212, 0x300, 0x301, 0x302, 0x303, 0x306, 0x307, 0x308, 0x30C, 0x327, 0x328, 0x202F}
    out |= set(map(ord, IN_CONTEXT)) | set(map(ord, LATIN)) | set(always()) | set(range(0xFF01, 0xFF5F))
    return out | set(HIDDEN) | set(TAGS) | set(JOINERS) | set(SELECTORS) | set(UNASSIGNED)


def make(job):
    family, style = job
    font = TTFont(ROOT / f"dist/Lookalike{family}-{style}.ttf")
    o = Options()
    o.layout_features = ["ccmp", "rlig", "locl", "mark", "mkmk", "kern", "liga"]
    o.hinting, o.notdef_outline, o.name_IDs, o.glyph_names = False, True, [0, 1, 2, 3, 4, 5, 6, 13, 14], False
    s = Subsetter(o)
    s.populate(unicodes=wanted())
    s.subset(font)
    font.flavor = "woff2"
    path = ROOT / f"dist/web/lookalike-{family.lower()}-{style.lower()}.woff2"
    font.save(path)
    return path


if __name__ == "__main__":
    (ROOT / "dist/web").mkdir(exist_ok=True)
    jobs = [(f, s) for f in ("Sans", "Serif") for s in ("Regular", "Bold")]
    with ProcessPoolExecutor(4) as pool:
        paths = list(pool.map(make, jobs))
    shutil.copy(ROOT / "dist/LICENSE-Lookalike-Sans-Serif.txt", ROOT / "dist/web/LICENSE.txt")
    css = "/* SIL Open Font License 1.1. Keep LICENSE.txt with these files. */\n" + "".join(f"""@font-face {{
  font-family: "Lookalike {f}";
  font-weight: {700 if s == 'Bold' else 400};
  font-display: swap;
  src: url("{p.name}") format("woff2");
}}
""" for (f, s), p in zip(jobs, paths))
    (ROOT / "dist/web/lookalike.css").write_text(css, "utf-8", newline="\n")
    for p in paths:
        print(f"{p.name}: {p.stat().st_size / 1000:.0f} KB")
