"""Every cut-out Seal shape encloses the same area as its strokes, without overlaps. Run from the project folder."""
import random, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "scripts")
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from outline import Lines, edges, union, winding
from sources import SEAL, han_copies


def one(cs):
    f, bad = TTFont("sources/extra/Sealie-Regular.ttf", lazy=True), []
    shapes, names = f.getGlyphSet(), f.getBestCmap()
    for c in cs:
        lines, rec, r = Lines(), DecomposingRecordingPen(shapes), random.Random(1)
        shapes[names[c]].draw(rec)
        rec.replay(lines)
        try:
            a, b = edges(lines.out), edges(union(lines.out))
        except ValueError as e:
            bad.append((f"{c:X}", str(e)))
            continue
        spots = [(r.uniform(0, 1000), r.uniform(-120, 880)) for _ in range(500)]
        pairs = [(winding(a, *p), winding(b, *p)) for p in spots]
        off, over = sum((x != 0) != (y != 0) for x, y in pairs), sum(y not in (0, 1) for _, y in pairs)
        if off > 5 or over:
            bad.append((f"{c:X}", off, over))
    return bad


if __name__ == "__main__":
    t, cs = time.time(), sorted(c for c in han_copies() if c in SEAL[1])
    with ProcessPoolExecutor(8) as pool:
        bad = [b for part in pool.map(one, [cs[i::8] for i in range(8)]) for b in part]
    print(f"{len(cs)} shapes, {len(bad)} wrong {bad[:12]} ({time.time() - t:.0f}s)")
    sys.exit(bool(bad))
