"""Build the page that tests the font on a phone or a Mac: build/device/. Open it on the device, it runs by itself.

It uses the trick of tests/engine/make.py on the small web font: copies with wider blocks and wider labels.
"""
import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests"), str(ROOT / "tests/engine")]
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from attacks import A, parse
from build_web import wanted
from make import WIDER, copies, full, label
from shaping import Font
from verify_marks import texts

OUT = ROOT / "build/device"
HIDDEN = [0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0xAD, 0x200E, 0x200F, 0x61C, 0x202A, 0x202D, 0x202E, 0x2066, 0x2069, 0x2062, 0x206A, 0x34F, 0x180E, 0x3164, 0xFFA0, 0x2800, 0xFE0E, 0xE0101, 0xE0061]

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    path = ROOT / "dist/LookalikeSans-Regular.ttf"
    font = Font(path)
    copies(path, OUT)
    keep = wanted()
    for kind in ("plain", "block", "label"):
        big = OUT / f"{path.stem}-{kind}.ttf"
        tt, o = TTFont(big), Options()
        o.layout_features, o.hinting, o.notdef_outline, o.glyph_names = ["ccmp", "rlig", "locl", "mark", "mkmk", "kern", "liga"], False, True, False
        s = Subsetter(o)
        s.populate(unicodes=keep)
        s.subset(tt)
        tt.flavor = "woff2"
        tt.save(OUT / f"{kind}.woff2")
        tt.close()
        big.unlink()
    has = set(TTFont(OUT / "plain.woff2").getBestCmap())
    count = lambda t, test: sum(test(g) for g, _ in font.names(t))
    fits = lambda t: all(ord(c) in has for c in t)
    hidden = [[f"U+{c:04X}", f"pay{chr(c)}pal", count(f"pay{chr(c)}pal", label) + count(f"pay{chr(c)}pal", full)] for c in HIDDEN]
    fakes = [[k, t, n] for k, _, s in A for t in [parse(s)[0]] if fits(t) and (n := count(t, full))]
    clean = [[f"{k}-{i}", t, 0] for k, v in texts().items() for i, t in enumerate([x[:110] for x in v if fits(x[:110])][:5]) if not count(t, full) and not count(t, label)]
    data = {"wider": WIDER, "upem": font.tt["head"].unitsPerEm, "fakes": fakes, "clean": clean, "hidden": [h for h in hidden if h[2]]}
    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8", newline="\n")
    shutil.copy(ROOT / "tests/device/index.html", OUT)
    shutil.copy(ROOT / "dist/web/LICENSE.txt", OUT / "font-license.txt")
    print(len(fakes), "fakes,", len(clean), "clean,", len(data["hidden"]), "hidden characters;", [h[0] for h in hidden if not h[2]], "have no label")
