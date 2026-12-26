"""Structural checks on every file in dist/. Marks are scored in verify_marks.py."""
import sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from build import ROOT
from build_text import HIDDEN, IN_CONTEXT, JOINERS, SELECTORS, SRC, TAGS, UNASSIGNED, always
from rules import other_scripts
from shaping import Font
from sources import COPYING, han_copies, scripts

# One word per script to put beside a hidden character.
BESIDE = "ab аб αβ աբ אב مرحبا ไทย हिन बাং ქარ አማር ລາວ ខ្ម မြန བོད ᐃᓄ ᏣᎳ ꓡꓲ".split()


def outline(gs, name):
    pen = DecomposingRecordingPen(gs)
    gs[name].draw(pen)
    return pen.value


def common(path, font, check):
    ids = font.getReverseGlyphMap()
    bad = 0
    for l in font["GSUB"].table.LookupList.Lookup:
        for st in l.SubTable:
            st = getattr(st, "ExtSubTable", st)
            covs = [c for k in ("BacktrackCoverage", "InputCoverage", "LookAheadCoverage", "Coverage") for c in (lambda v: v if isinstance(v, list) else [v])(getattr(st, k, None)) if c]
            bad += sum([ids[g] for g in c.glyphs] != sorted(ids[g] for g in c.glyphs) for c in covs if hasattr(c, "glyphs"))
    check(not bad, f"rule tables sorted ({bad} are not)")
    check(font["OS/2"].fsType == 0, "free to embed")
    box = font["glyf"][".notdef"] if "glyf" in font else None
    check(box is None or box.numberOfContours, "a missing character shows a box, not a gap")
    check(".notdef" not in font.getBestCmap().values(), "no character mapped to the missing-glyph box")


def main_font(job):
    family, style = job
    path = ROOT / f"dist/Lookalike{family}-{style}.ttf"
    out, f = [], Font(path)
    font, src, old = TTFont(path), TTFont(SRC / f"Liberation{family}-{style}.ttf"), Font(SRC / f"Liberation{family}-{style}.ttf")
    check = lambda ok, what: out.append((bool(ok), f"{family} {style}: {what}"))
    a, b, sg, fg = src.getBestCmap(), font.getBestCmap(), src.getGlyphSet(), font.getGlyphSet()
    common(path, font, check)
    kinds = {getattr(st, "ExtSubTable", st).LookupType for l in font["GSUB"].table.LookupList.Lookup for st in l.SubTable}
    check(8 not in kinds, "no reverse rules, which Windows ignores")
    ascii_ = range(32, 127)
    check(all(src["hmtx"][a[c]][0] == font["hmtx"][b[c]][0] for c in ascii_), "ASCII widths match Liberation")
    changed = [chr(c) for c in ascii_ if outline(sg, a[c]) != outline(fg, b[c])]
    check(changed == (["I"] if family == "Sans" else []), f"ASCII shapes changed: {changed or 'none'}")
    check(all(font["hmtx"][f"spoof.u{ord(c):04X}"][0] == src["hmtx"][a[ord(c)]][0] for c in IN_CONTEXT if ord(c) in a), "marked letters keep their width")
    for t, k in [("hhea", "ascent"), ("hhea", "descent"), ("hhea", "lineGap"), ("OS/2", "usWinAscent"), ("OS/2", "sxHeight"), ("OS/2", "sCapHeight"), ("head", "macStyle")]:
        check(getattr(font[t], k) == getattr(src[t], k), f"{t} {k} as in Liberation")
    check(all(f.names(chr(c))[0][0] == f"spoof.u{c:04X}" for c in always()), "always-marked set is marked")
    # Letters with accents come out with the shapes and places Liberation gives them.
    marks = [c for c in range(0x300, 0x34F) if c in a]
    wrong = []
    for base in "aeougnmqz":
        for m in marks:
            t = base + chr(m)
            if [n for n, _ in old.names(t)] != [n for n, _ in f.names(t)]:
                wrong.append(t)
    check(len(wrong) == 0, f"accents drawn as in Liberation, {len(wrong)} differ: {' '.join(wrong[:12])}")
    for text in ("col·legi", "naïve façade", "Zażółć gęślą jaźń", "Tiếng Việt"):
        check([n for n, _ in old.names(text)] == [n for n, _ in f.names(text)], f"same letters as Liberation in {text}")
    sc = scripts()
    for script, copies in other_scripts().items():
        here = [c for c in copies if c in b]
        native = [c for c in b if sc.get(c) == {script} and unicodedata.category(chr(c)) == "Lo" and c not in copies]
        if script == "Lisu" or not here or not native:
            continue
        n, xs = chr(native[len(native) // 2]), [chr(c) for c in here]
        wrong = [x for x in xs for t in (n + x, x + n, n + n + x, n + " " + x) if f.shown(t)]
        check(not wrong, f"{script} letters are plain beside their own script {wrong[:6]}")
        silent = [x for x in xs if not f.shown("a" + x + "a")]
        check(not silent, f"{script} copies are marked between Latin letters {silent[:6]}")
    for word in BESIDE:
        spaces = {0x200B} if word in ("ไทย", "ລາວ", "ខ្ម", "မြန") or word not in BESIDE[:5] + ["ᏣᎳ"] else set()
        quiet = [f"{c:04X}" for c in [*HIDDEN, *TAGS, *UNASSIGNED[:12], *UNASSIGNED[12::200], 0xE0101, 0xE01EF] if c not in spaces and not any(n.endswith(".vis") for n, _ in f.names(word + chr(c)))]
        check(not quiet, f"hidden characters show after {word} {' '.join(quiet[:9])}")
    count = lambda t: sum(n.endswith(".vis") for n, _ in f.names(t))
    check(all(count(t.format(chr(c) * n)) == n for c in (0x34F, 0x2065, 0xE0200, 0x3164, 0xFFA0, 0x2062) for n in (1, 2, 3, 8) for t in ("a{}b", "{}pal", "pay {}pal", "é{}a", "pay{}", "{}")), "every repeat of a hidden character has a label")
    check(all(any(n.endswith(".vis") for n, _ in f.names("a" + chr(c) + "b")) for c in [*JOINERS, *SELECTORS] if c != 0x200F), "joiners and selectors show between ASCII letters")  # not U+200F: Chrome shapes it alone, so nothing beside it can tell
    for text in ("می\u200cخواهم", "क्\u200dष", "אב\u200fגד", "ไทย\u200bภาษา", "ابج\u061c 12"):
        check(not f.shown(text), f"ordinary joiners stay hidden in {text}")
    return out


def other_file(path):
    out, font, f, sc = [], TTFont(path), Font(path), scripts()
    check = lambda ok, what: out.append((bool(ok), f"{path.stem}: {what}"))
    if "CJK" in path.stem and path.suffix == ".ttf":
        check(font["OS/2"].fsType == 0, "free to embed")
        check(f.cmap.get(0x20) == "space", "has a space")
        glyf, copies = font["glyf"], han_copies()
        block = lambda g: (glyf[g].xMin, glyf[g].yMin, glyf[g].yMax) == (20, -120, 880) and glyf[g].numberOfContours > 1
        wrong = [f"{c:X}" for c, g in f.cmap.items() if c > 0xA0 and block(g) != (c in copies)]
        check(not wrong, f"copies of a common character are cut out of a block, the rest are plain {wrong[:9]}")
        empty = [f"{c:X}" for c, g in f.cmap.items() if c > 0xA0 and not glyf[g].numberOfContours]
        check(not empty, f"every character is drawn {empty[:9]}")
        flat = [f"{c:X}" for c, g in f.cmap.items() if c > 0xA0 and font["hmtx"][g][0] != 1000 and c >= 0x20000]
        check(not flat, f"every rare character is one square wide {flat[:9]}")
        high = [f"{c:X}" for c, g in f.cmap.items() if c > 0xA0 and not -260 < glyf[g].yMin <= glyf[g].yMax < 1000]
        check(not high, f"nothing sticks out of the line {high[:9]}")
    elif path.suffix == ".ttf":
        common(path, font, check)
        first = {}
        for c in sorted(f.cmap):
            if unicodedata.category(chr(c)) == "Lo" and len(sc.get(c, ())) == 1:
                first.setdefault(*sc[c], chr(c))
        quiet = [f"{s} {c:04X}" for s, letter in first.items() for c in (0x202E, 0x2060, 0xE0061, 0xE0101) if not any(n.endswith(".vis") for n, _ in f.names(letter + chr(c)))]
        check(not quiet, f"hidden characters show {quiet or ''}")
        if 0x13082 in f.cmap:
            real = ("\U00013082\U00013430\U00013216", "\U00013216\U00013430\U00013082", "\U00013437\U00013082\U00013431\U0001309D\U00013438", "\U00013216\U00013082\U00013447")
            check(not any(f.shown(x) for x in real), "hieroglyphs are plain beside the signs that stack them")
            gone = [f"{c:X}" for c in range(0x13430, 0x13456) if c not in f.cmap]
            check(not gone, f"the signs that stack hieroglyphs are drawn {gone[:9]}")
            wide = [f"{c:X}" for c, g in f.cmap.items() if 0x13000 <= c < 0x14400 and font["glyf"][g].numberOfContours and font["hmtx"][g][0] and (font["glyf"][g].xMax > font["hmtx"][g][0] or font["glyf"][g].xMin < 0)]
            check(not wide, f"no hieroglyph runs into the next {wide[:9]}")
        if 0x182E in f.cmap:
            check(not f.shown("ᠮᠣ\u180bᠩ"), "Mongolian form selectors stay hidden in Mongolian")
    else:
        check(0x20 in f.cmap and 0x3164 not in f.cmap, "has a space, leaves the filler to the main file")
        check(not (COPYING | set(han_copies())) & set(f.cmap), "leaves the copying signs to the second CJK file")
    return out


if __name__ == "__main__":
    dist = ROOT / "dist"
    with ProcessPoolExecutor(6) as pool:
        jobs = [pool.submit(main_font, (f, s)) for f in ("Sans", "Serif") for s in ("Regular", "Bold")]
        jobs += [pool.submit(other_file, p) for p in [*dist.glob("*Plus*.ttf"), *dist.glob("*CJK*-*.[to]tf")]]
        res = [r for j in jobs for r in j.result()]
    for ok, what in res:
        if not ok:
            print("FAIL", what)
    print(sum(ok for ok, _ in res), "of", len(res), "checks passed")
    sys.exit(not all(ok for ok, _ in res))
