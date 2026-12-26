"""Write what tests/engine/run.js needs to see which marks a browser's text engine really draws.

A page cannot ask which glyph was used, so two extra copies of a font are made: one where every block is 10,000 units
wider, and one where every label is. How much wider a text gets in each copy tells how many blocks and labels it has.

  make.py out-folder [font ...]     default: Lookalike Sans and Serif, regular, and their web files
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from fontTools.ttLib import TTFont
from attacks import A, parse
from shaping import Font
from verify_marks import texts

WIDER = 10000
full = lambda g: g.startswith("spoof.")
label = lambda g: g.endswith(".vis")


def copies(path, out):
    """The font as it is, with wider blocks, and with wider labels."""
    font = TTFont(path)
    order, plain = font.getGlyphOrder(), dict(font["hmtx"].metrics)
    for kind, test in (("plain", lambda g: False), ("block", full), ("label", label)):
        font["hmtx"].metrics = {g: (plain[g][0] + WIDER * test(g), plain[g][1]) for g in order}
        font.save(out / f"{path.stem}-{kind}{path.suffix}")


def samples():
    out = [(k, parse(s)[0]) for k, _, s in A]
    # Characters that some engines pass to the font but blank afterwards.
    out += [(f"n{c:04X}{i}", t.format(chr(c))) for c in (0x3164, 0xFFA0, 0x34F, 0x2065) for i, t in enumerate(("pay{}pal", "{}paypal", "pay{}", "pay{0}{0}{0}pal"))]
    for k, v in texts().items():
        out += [(f"{k}-{i}", t[:160]) for i, t in enumerate(v[:12])]
    return out


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    paths = [Path(p) for p in sys.argv[2:]] or [ROOT / f"dist/Lookalike{f}-Regular.ttf" for f in ("Sans", "Serif")]
    data = {"wider": WIDER, "fonts": [], "samples": samples()}
    for p in paths:
        f = Font(p)
        copies(p, out)
        want = [f.names(t) for _, t in data["samples"]]
        data["fonts"].append({"name": p.stem, "suffix": p.suffix, "upem": f.tt["head"].unitsPerEm, "want": [[sum(full(g) for g, _ in w), sum(label(g) for g, _ in w)] for w in want]})
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8", newline="\n")
    print(len(data["samples"]), "samples,", len(paths), "fonts")
