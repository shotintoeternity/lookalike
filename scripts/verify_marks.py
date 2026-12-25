"""Score the marks: how many spoofs slip through, how much ordinary text is marked.

  verify_marks.py [font.ttf ...]   default: the four main fonts in dist/
"""
import glob, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from build import ROOT
from shaping import Font

sys.path.insert(0, str(ROOT / "tests"))
from attacks import A, parse
from corpus import LEGIT

TAG = {"Russian": "ru", "Ukrainian": "uk", "Bulgarian": "bg", "Serbian": "sr", "Greek": "el", "Armenian": "hy", "Cherokee": "chr",
       "Turkish": "tr", "Azerbaijani": "az", "Vietnamese": "vi", "French": "fr", "German": "de"}


def texts():
    out = {k: v for k, v in LEGIT.items()}
    for p in sorted(glob.glob(str(ROOT / "tests/text/*.txt"))):
        lines = [x.strip() for x in open(p, encoding="utf-8") if len(x.strip()) > 20][:400]
        out[Path(p).stem] = lines
    return out


def words(line):
    out, cur = [], set()
    for i, ch in enumerate(line):
        if unicodedata.category(ch)[0] in "LM":
            cur.add(i)
        elif cur:
            out.append(cur)
            cur = set()
    return out + ([cur] if cur else [])


def score(job):
    path, name, lines, lang = job
    font, n, bad, ex = Font(path), 0, 0, []
    for line in lines:
        hit, ws = font.shown(line, lang), words(line)
        n += len(ws)
        hits = [w for w in ws if w & hit]
        bad += len(hits)
        ex += ["".join(line[i] for i in sorted(w)) for w in hits]
    return path, name, n, bad, ex


def attacks(path):
    font, res = Font(path), []
    for key, kind, sample in A:
        text, want = parse(sample)
        if want:
            res.append((key, kind, sample, len(want & font.shown(text)), len(want)))
    return path, res


if __name__ == "__main__":
    verbose = "-v" in sys.argv
    paths = [a for a in sys.argv[1:] if a != "-v"] or [str(ROOT / f"dist/Lookalike{f}-{s}.ttf") for f in ("Sans", "Serif") for s in ("Regular", "Bold")]
    corpus = texts()
    jobs = [(p, k, v, "en") for p in paths for k, v in corpus.items()] + [(p, f"{k} (declared)", corpus[k], TAG[k]) for p in paths for k in ("Turkish", "Azerbaijani")]
    with ProcessPoolExecutor(8) as pool:
        att = list(pool.map(attacks, paths))
        res = list(pool.map(score, jobs, chunksize=4))
    for path, rows in att:
        missed = [r for r in rows if not r[3]]
        print(f"{Path(path).stem}: {len(rows) - len(missed)} of {len(rows)} spoofs marked, {sum(r[3] == r[4] for r in rows)} completely")
        if verbose:
            print("  missed:", " | ".join(f"{r[0]} {r[2]}" for r in missed))
    table = {}
    for p, k, n, bad, ex in res:
        table.setdefault(k, {})[p] = (n, bad, ex)
    print("words wrongly marked, %, in the same order")
    for k, row in table.items():
        cells = [100 * row[p][1] / max(1, row[p][0]) for p in paths]
        if verbose or max(cells) >= 1:
            print(f"  {k:26}{row[paths[0]][0]:7,} " + "".join(f"{c:8.2f}" for c in cells) + ("   " + " ".join(sorted(set(row[paths[-1]][2]))[:14]) if verbose else ""))
    print("  all text " + "".join(f"{100 * sum(r[p][1] for r in table.values()) / sum(r[p][0] for r in table.values()):8.2f}" for p in paths))
