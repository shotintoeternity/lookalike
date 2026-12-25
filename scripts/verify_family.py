"""Prove the merged fonts shape text the way the original fonts do.

For every script, random strings of its own characters (with joiners) go through
HarfBuzz twice: once with the source font, once with the merged one. Advances,
offsets and glyph outlines boxes must match after scaling.
"""
import glob, random, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from build import ROOT
from build_text import always, in_context, is_native
from rules import other_scripts
from sources import CJK, CODES, EVERYDAY, choose, scripts

# Letters with a mark on them that random strings rarely hit.
FIXED = {"Coptic": ["\u2c93\u0305", "\u2ca5\u0305", "\u2c9b\u0300\u2ca7"], "Gothic": ["\U00010339\u0308"], "Old_Permic": ["\U00010357\u0308"]}

def load(path):
    face = hb.Face(hb.Blob.from_file_path(str(path)))
    return hb.Font(face), face.upem

def shape(font, upem, text, tag):
    buf = hb.Buffer(); buf.add_str(text); buf.script = tag
    buf.guess_segment_properties()  # fills in the direction
    hb.shape(font, buf)
    k, x, out = 2048 / upem, 0, []
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        e = font.get_glyph_extents(i.codepoint)
        if e.width and e.height:  # where the ink lands
            out.append([v * k for v in (x + p.x_offset + e.x_bearing, p.y_offset + e.y_bearing, e.width, e.height)])
        x += p.x_advance
    return out + [[x * k]], [i.codepoint for i in buf.glyph_infos]

def same(a, b, slack=12):
    # Rounding from 1000 to 2048 units adds up to a few units per letter.
    return len(a) == len(b) and all(abs(u - v) <= slack for x, y in zip(a, b) for u, v in zip(x, y))

def main(job):
    family, group, path, cps, target, n, homes = job
    sc = scripts(); names = {s for c in cps for s in sc.get(c, ())} - {"Common", "Inherited"}
    (src, su), (dst, du) = load(path), load(target)
    converted = "CFF " in TTFont(path, lazy=True)  # redrawn curves have slightly other extremes
    dotted = src.get_nominal_glyph(0x25CC)
    rng, out = random.Random(path.name), []
    changed = set(always()) | set(in_context({c: "" for c in cps})) | {c for c in range(0xA4D0, 0xA4F8)}
    marked = {c for v in other_scripts().values() for c in v}
    for s in sorted(names - CJK):
        if homes.get(s) != path or (group == 'everyday') != (s in EVERYDAY): continue  # test a script in its main font only
        chars = sorted(c for c in cps if s in sc[c] and c not in changed)
        if len(chars) < 12: continue
        letters = [c for c in chars if unicodedata.category(chr(c)) == "Lo"] or chars
        tag = CODES[s]
        tried = bad = 0; example = None
        for text in [*FIXED.get(s, []), *[None] * (n * 6)]:
            if tried >= n: break
            text = text or chr(rng.choice(letters)) + "".join(chr(rng.choice(chars if rng.random() < .93 else [0x200D, 0x200C])) for _ in range(rng.randint(1, 5)))
            a, ids = shape(src, su, text, tag)
            if dotted in ids: continue  # not a valid sequence in this script
            b, new = shape(dst, du, text, tag)
            if not dotted and dst.get_nominal_glyph(0x25CC) in new: continue  # not valid either, but the source font has no circle to say so
            if all(ord(c) in marked for c in text): continue  # marked on purpose
            tried += 1
            if not same(a, b, 45 if converted else 12):
                bad += 1; example = example or (text, a, b)
        out.append((family, s, path.name, tried, bad, example))
    return out

if __name__ == "__main__":
    from build_family import extended_bins
    jobs = []
    for f in ("Sans", "Serif"):
        for w in ("Regular", "Bold"):
            jobs += [(f"{f} {w}", "everyday", p, c, ROOT / f"dist/Lookalike{f}-{w}.ttf", 400) for p, c in choose(f, w, "everyday")]
        for i, b in enumerate(extended_bins(f, "Regular")):
            jobs += [(f"{f} Ext", "extended", p, c, ROOT / f"dist/Lookalike{f}Plus{i + 1 if i else ''}-Regular.ttf", 150) for p, c in b]
    homes = {}
    for f, g, p, c, t, n in jobs:
        for c1 in c:
            for x in scripts().get(c1, ()):
                homes.setdefault((f, g, x), {}).setdefault(p, 0)
                homes[f, g, x][p] += 1
    home = lambda f, g: {x: max(v, key=v.get) for (f1, g1, x), v in homes.items() if (f1, g1) == (f, g)}
    table = {k: home(*k) for k in {(j[0], j[1]) for j in jobs}}
    jobs = [(*j, table[j[0], j[1]]) for j in jobs]
    groups = [a for a in sys.argv[1:] if a in ("everyday", "extended")]
    jobs = [j for j in jobs if not groups or j[1] in groups]
    with ProcessPoolExecutor(6) as pool:
        res = [r for rs in pool.map(main, jobs, chunksize=4) for r in rs]
    bad = [r for r in res if r[4]]
    for f, s, p, t, b, ex in sorted(bad, key=lambda r: -r[4]):
        print(f"DIFF {f} {s} ({p}): {b}/{t}  e.g. {' '.join(f'{ord(c):04X}' for c in ex[0])}")
        if "-v" in sys.argv: print("   src", ex[1], "\n   new", ex[2])
    print(f"{len(res)} script/file pairs, {sum(r[3] for r in res):,} strings, {sum(r[4] for r in res):,} differ; "
          f"{len({r[1] for r in res} & EVERYDAY)} everyday scripts tested")
    sys.exit(sum(r[4] for r in res) > 0.005 * sum(r[3] for r in res))
