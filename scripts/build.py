"""Build Lookalike Mono from JetBrains Mono NL (the build without ligatures).

Every ASCII glyph is left as it is. Characters that imitate ASCII get a wedge
above and a bar below. Hidden characters get a visible glyph.
"""
import pathlib, unicodedata
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "sources/jetbrains-mono/x/fonts/ttf"
CONFUSABLES = ROOT / "sources/unicode/confusables.txt"
FAMILY, VERSION = "Lookalike Mono", "0.1"

# Near-identical in this typeface, but Unicode maps them to a non-ASCII letter.
EXTRA = {0x043A: "k", 0x03BA: "k", 0x03B7: "n"}
# Ordinary typography and real letters that do not pass for ASCII. Marking
# these would bury the useful marks in noise.
SKIP = {ord(c) for c in "æÆœŒþ¡×¾½¼∞–…‘’“”‹›¸´˜ˆ№∷≔≪≫∪⋃∨⊤❮❯"}
# Characters JetBrains Mono lacks that share their shape with an ASCII one.
BORROW = {
    **{ord(c): a for c, a in zip("ԁҽӏӀԛԚѵѴԝԜԌϲϹϳͿϺ", "delIqQvVwWGcCjJM")},
    0x0251: "a", 0x0261: "g", 0x1D04: "c", 0x1D0F: "o", 0x1D20: "v",
    0x1D21: "w", 0x1D22: "z", 0x01C0: "|", 0x01C3: "!",
}
SPACES = [0xA0, 0x1680, *range(0x2000, 0x200B), 0x202F, 0x205F, 0x3000, 0x2800]
HIDDEN = {
    0x00AD: "SHY", 0x034F: "CGJ", 0x061C: "ALM", 0x115F: "HCF", 0x1160: "HJF",
    0x180E: "MVS", 0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x200E: "LRM",
    0x200F: "RLM", 0x202A: "LRE", 0x202B: "RLE", 0x202C: "PDF", 0x202D: "LRO",
    0x202E: "RLO", 0x2060: "WJ", 0x2061: "FA", 0x2062: "IT", 0x2063: "IS",
    0x2064: "IP", 0x2066: "LRI", 0x2067: "RLI", 0x2068: "FSI", 0x2069: "PDI",
    0x3164: "HF", 0xFEFF: "BOM", 0xFFA0: "HHF",
}
TAGS = {0xE0000 + c: chr(c) for c in range(0x20, 0x7F)}  # invisible copies of ASCII


def confusables():
    out = {}
    for line in CONFUSABLES.read_text("utf-8-sig").splitlines():
        parts = [p.strip() for p in line.split("#")[0].split(";")]
        if len(parts) >= 2:
            out[int(parts[0], 16)] = "".join(chr(int(x, 16)) for x in parts[1].split())
    return out


def compat_ascii():
    """Fullwidth, mathematical, outlined and Roman-numeral copies of one ASCII character."""
    yield from zip(range(0x1CCD6, 0x1CCFA), "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", strict=True)
    for lo, hi in ((0xFF01, 0xFF5E), (0x1D400, 0x1D7FF), (0x2160, 0x217F)):
        for cp in range(lo, hi + 1):
            n = unicodedata.normalize("NFKC", chr(cp))
            if len(n) == 1 and n.isascii():
                yield cp, n


def plan(cmap):
    """Return {codepoint: glyph name whose shape to use}."""
    marked = {}
    for cp, target in confusables().items():
        box_or_ui = 0x2300 <= cp <= 0x23FF or 0x2500 <= cp <= 0x257F
        if cp > 127 and target.isascii() and cp in cmap and cp not in SKIP and not box_or_ui:
            marked[cp] = cmap[cp]
    for cp in EXTRA:
        marked[cp] = cmap[cp]
    for cp, a in {**dict(compat_ascii()), **BORROW}.items():
        marked[cp] = cmap.get(cp, cmap[ord(a)])
    return marked


def rect(pen, x0, y0, x1, y1, hole=False):
    pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
    pen.moveTo(pts[0])
    for p in (pts[:0:-1] if hole else pts[1:]):
        pen.lineTo(p)
    pen.closePath()


def draw_mark(pen, width):
    mid = width / 2
    rect(pen, 40, -295, width - 40, -205)
    pen.moveTo((mid - 130, 1000)); pen.lineTo((mid + 130, 1000)); pen.lineTo((mid, 815)); pen.closePath()


def build(style):
    font = TTFont(SRC / f"JetBrainsMonoNL-{style}.ttf")
    cmap = dict(font.getBestCmap())
    glyphs, glyf, hmtx = font.getGlyphSet(), font["glyf"], font["hmtx"]
    marked, new = plan(cmap), {}

    def add(name, glyph, width):
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        hmtx[name] = (width, getattr(glyph, "xMin", 0))

    mark_name = {}
    for w in (600, 1200):
        pen = TTGlyphPen(None)
        draw_mark(pen, w)
        mark_name[w] = f"spoofmark.{w}"
        add(mark_name[w], pen.glyph(), w)

    def marked_glyph(name, base, width):
        pen = TTGlyphPen(font.getGlyphSet())
        if base:
            pen.addComponent(base, (1, 0, 0, 1, (width - hmtx[base][0]) // 2, 0))
        pen.addComponent(mark_name[width], (1, 0, 0, 1, 0, 0))
        add(name, pen.glyph(), width)

    for cp, base in marked.items():
        # Terminals give fullwidth characters two cells.
        width = 1200 if unicodedata.east_asian_width(chr(cp)) in "FW" else 600
        new[cp] = f"spoof.u{cp:04X}"
        marked_glyph(new[cp], base, width)
    for cp in SPACES:
        new[cp] = f"space.u{cp:04X}"
        marked_glyph(new[cp], None, 1200 if cp == 0x3000 else 600)

    # Text engines blank out "default ignorable" characters after shaping, but
    # HarfBuzz keeps a glyph that a font feature substituted. So each one maps
    # to a stand-in, and the ccmp feature swaps in the visible glyph.
    swaps = []
    for cp, label in {**HIDDEN, **TAGS}.items():
        stand_in, visible = f"hidden.u{cp:04X}", f"hidden.u{cp:04X}.vis"
        if cp in TAGS:
            marked_glyph(visible, cmap[ord(label)], 600)
        else:
            pen = TTGlyphPen(None)
            rect(pen, 20, -200, 580, 930)
            rect(pen, 70, -150, 530, 880, hole=True)
            rows = [label[:2], label[2:]] if len(label) > 2 else [label]
            for r, row in enumerate(rows):
                y = 430 - 480 * r if len(rows) == 2 else 190
                for i, ch in enumerate(row):
                    x = 300 - 105 * len(row) + 210 * i
                    glyphs[cmap[ord(ch)]].draw(TransformPen(pen, (0.36, 0, 0, 0.5, x, y)))
            add(visible, pen.glyph(), 600)
        # Same drawing as the visible glyph, for engines that skip features.
        pen = TTGlyphPen(font.getGlyphSet())
        pen.addComponent(visible, (1, 0, 0, 1, 0, 0))
        add(stand_in, pen.glyph(), 600)
        new[cp] = stand_in
        swaps.append(f"sub {stand_in} by {visible};")

    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update({c: g for c, g in new.items() if c < 0x10000 or table.format == 12})
    if not any(t.format == 12 for t in font["cmap"].tables):
        raise SystemExit("source font has no format 12 cmap")
    addOpenTypeFeaturesFromString(
        font, "languagesystem DFLT dflt;\nfeature ccmp {\n" + "\n".join(swaps) + "\n} ccmp;", tables=["GSUB"])

    ps = f"{FAMILY.replace(' ', '')}-{style}"
    names = {1: FAMILY, 2: style, 3: f"{VERSION};{ps}", 4: f"{FAMILY} {style}".replace(" Regular", ""),
             5: f"Version {VERSION}", 6: ps,
             10: "Prototype derived from JetBrains Mono NL. Not affiliated with or endorsed by JetBrains."}
    table = font["name"]
    table.names = [n for n in table.names if n.nameID in (0, 13, 14)]
    for i, text in names.items():
        table.setName(text, i, 3, 1, 0x409)
    font["head"].fontRevision = float(VERSION)

    font.save(ROOT / f"dist/{ps}.ttf")
    font.flavor = "woff2"
    font.save(ROOT / f"dist/{ps}.woff2")
    print(ps, len(marked), "lookalikes,", len(SPACES), "spaces,", len(swaps), "hidden")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(build, ["Regular", "Bold"]))
