"""Merge overlapping strokes into one outline, so a shape can be cut out of a block."""
import math, random
from fontTools.pens.basePen import BasePen


class Lines(BasePen):
    """Collects outlines as straight lines, close enough to the curves not to be seen."""

    def __init__(self, step=22):
        super().__init__(None)
        self.out, self.step = [], step

    def _moveTo(self, p):
        self.out.append([p])

    def _lineTo(self, p):
        self.out[-1].append(p)

    def _qCurveToOne(self, b, c):
        a = self.out[-1][-1]
        n = max(2, min(12, math.ceil((math.dist(a, b) + math.dist(b, c)) / self.step)))
        for i in range(1, n + 1):
            t = i / n
            self.out[-1].append(tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip(a, b, c)))

    def _curveToOne(self, b, c, d):
        a = self.out[-1][-1]
        n = max(2, min(12, math.ceil((math.dist(a, b) + math.dist(b, c) + math.dist(c, d)) / self.step)))
        for i in range(1, n + 1):
            t = i / n
            self.out[-1].append(tuple((1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * q + 3 * t * t * (1 - t) * r + t ** 3 * s for p, q, r, s in zip(a, b, c, d)))


def edges(contours):
    return [(a, b) for c in contours for a, b in zip(c, c[1:] + c[:1]) if a != b]


def winding(segs, x, y):
    n = 0
    for (ax, ay), (bx, by) in segs:
        if (ay <= y) != (by <= y):
            side = (bx - ax) * (y - ay) - (x - ax) * (by - ay)
            if by > ay and side > 0:
                n += 1
            elif by < ay and side < 0:
                n -= 1
    return n


def union(contours):
    """Contours that enclose the same area, without overlaps. The ink lies to the left of every line."""
    for seed in range(1, 9):
        try:
            return merged(contours, seed)
        except ValueError:  # two lines met too closely to tell apart: move the points another way
            if seed == 8:
                raise


def merged(contours, seed):
    # Every point is moved by a hair, so that no two lines coincide and none ends exactly on another.
    r = random.Random(seed)
    turned = [[(x + r.uniform(-.01, .01), y + r.uniform(-.01, .01)) for x, y in c] for c in contours]
    segs = edges(turned)
    keep, rows = [], {}  # the lines that pass each unit of height
    for a, b in segs:
        for y in range(math.floor(min(a[1], b[1])), math.floor(max(a[1], b[1])) + 1):
            rows.setdefault(y, []).append((a, b))
    inside = lambda x, y: winding(rows.get(math.floor(y), ()), x, y) != 0
    for i, (a, b) in enumerate(segs):
        cuts, dx, dy = [0, 1], b[0] - a[0], b[1] - a[1]
        lo, hi, down, up = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        for j, (c, d) in enumerate(segs):
            if i == j or max(c[0], d[0]) < lo or min(c[0], d[0]) > hi or max(c[1], d[1]) < down or min(c[1], d[1]) > up:
                continue
            ex, ey = d[0] - c[0], d[1] - c[1]
            det = dx * ey - dy * ex
            if abs(det) < 1e-12:
                continue
            t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / det
            u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / det
            if 0 < t < 1 and 0 <= u <= 1:
                cuts.append(t)
        cuts.sort()
        size = math.hypot(dx, dy)
        for t0, t1 in zip(cuts, cuts[1:]):
            if (t1 - t0) * size < 1e-9:
                continue
            m = (t0 + t1) / 2
            x, y, ox, oy = a[0] + dx * m, a[1] + dy * m, -dy / size * 1e-7, dx / size * 1e-7
            left, right = inside(x + ox, y + oy), inside(x - ox, y - oy)
            p, q = ((a[0] + dx * t, a[1] + dy * t) for t in (t0, t1))
            if left != right:
                keep.append((p, q) if left else (q, p))
    # Join the pieces that are left, end to start.
    key = lambda p: (round(p[0], 6), round(p[1], 6))
    starts = {}
    for p, q in keep:
        starts.setdefault(key(p), []).append((p, q))
    out = []
    while starts:
        first = next(iter(starts))
        at, line = first, []
        while True:
            nexts = starts.get(at) or min((v for k, v in starts.items() if math.dist(k, at) < .002), key=lambda v: math.dist(key(v[0][0]), at), default=None)
            if nexts is None:
                raise ValueError(f"open outline at {at}")
            k = key(nexts[0][0])
            p, q = nexts.pop()
            if not nexts:
                del starts[k]
            line.append(p)
            at = key(q)
            if math.dist(at, first) < .002:
                break
        out.append(line)
    return [c for c in map(tidy, out) if len(c) > 2]


def tidy(line):
    """Whole units, without repeats or points along a straight line."""
    pts = [(round(x), round(y)) for x, y in line]
    pts = [p for p, q in zip(pts, pts[-1:] + pts) if p != q]
    while len(pts) > 2:
        kept = [p for a, p, b in zip(pts[-1:] + pts, pts, pts[1:] + pts[:1]) if (p[0] - a[0]) * (b[1] - p[1]) != (p[1] - a[1]) * (b[0] - p[0])]
        if len(kept) == len(pts):
            break
        pts = kept
    return pts
