"""Check the built fonts by shaping text with HarfBuzz (used by Chrome and Firefox)."""
import sys, uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from build import ROOT, SRC, SPACES, HIDDEN, TAGS, plan

def outline(font, name):
    gs = font.getGlyphSet(); pen = DecomposingRecordingPen(gs); gs[name].draw(pen); return pen.value

fails = 0
def check(ok, what):
    global fails
    fails += not ok
    print("ok  " if ok else "FAIL", what)

for style in ("Regular", "Bold"):
    src = TTFont(SRC / f"JetBrainsMonoNL-{style}.ttf")
    path = ROOT / f"dist/LookalikeMono-{style}.ttf"
    font = TTFont(path); a, b = src.getBestCmap(), font.getBestCmap()
    hbf = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    def shape(t):
        buf = hb.Buffer(); buf.add_str(t); buf.guess_segment_properties(); hb.shape(hbf, buf)
        return [(font.getGlyphName(i.codepoint), p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    marked = plan(a)
    check(all(outline(src, a[c]) == outline(font, b[c]) and src["hmtx"][a[c]] == font["hmtx"][b[c]] for c in range(32, 127)), f"{style}: ASCII unchanged")
    touched = set(marked) | set(SPACES) | set(HIDDEN) | set(TAGS)
    check(all(outline(src, a[c]) == outline(font, b[c]) for c in a if c not in touched), f"{style}: all other original characters unchanged")
    def has_mark(n): return any(c.glyphName.startswith("spoofmark") for c in font["glyf"][n].components)
    check(all(has_mark(shape(chr(c))[0][0]) for c in marked), f"{style}: {len(marked)} lookalikes carry the mark")
    check(all(has_mark(shape(chr(c))[0][0]) for c in SPACES), f"{style}: {len(SPACES)} unusual spaces carry the mark")
    bad = []
    for c in [*HIDDEN, *TAGS]:
        got = shape("a" + chr(c) + "b")
        if not any(g.startswith("hidden.") and w == 600 for g, w in got): bad.append((hex(c), got))
    check(not bad, f"{style}: hidden characters stay visible inside a word {bad[:6]}")
    check(all(w == 600 for _, w in shape("https://example.com/0O1lI|rnm")), f"{style}: ASCII stays 600 wide")
sys.exit(bool(fails))
