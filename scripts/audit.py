"""List what the built families cover and every character still missing.

Reads the finished files in dist/, so the numbers describe the fonts, not the plan.
Writes dist/coverage.md, dist/coverage.json and dist/missing.txt.
"""
import collections, json
from fontTools.ttLib import TTFont
from build import ROOT
from sources import EVERYDAY, emoji, rows, scripts, visible

def spans(cps):
    out = []
    for c in sorted(cps):
        if out and c == out[-1][1] + 1: out[-1][1] = c
        else: out.append([c, c])
    return " ".join(f"{a:04X}" if a == b else f"{a:04X}-{b:04X}" for a, b in out)

def main():
    vis, sc = visible(), scripts()
    block = {c: s for r, s in rows("Blocks.txt") for c in r}
    have, files = {}, {}
    for fam in ("Sans", "Serif"):
        have[fam] = set()
        for p in sorted([*(ROOT / "dist").glob(f"Lookalike{fam}*-Regular.ttf"), *(ROOT / "dist").glob(f"Lookalike{fam}*-Regular.otf")]):
            f = TTFont(p, lazy=True); cps = set(f.getBestCmap()) & vis
            files[p.name] = [len(cps), f["maxp"].numGlyphs]; have[fam] |= cps
    both = have["Sans"] & have["Serif"]
    live = {c for c in vis if sc.get(c, set()) & EVERYDAY}
    han = {c for c in vis if sc.get(c) == {"Han"}}
    left = vis - both - emoji()
    out = {"visible": len(vis), "covered": len(both), "emoji_left_to_device": len(emoji() - both), "missing": len(left),
           "missing_han": len(left & han), "everyday_no_han": len(live - han - emoji()), "everyday_no_han_covered": len((live - han - emoji()) & both), "files": files}
    print(json.dumps(out, indent=1)); print("Sans only/Serif only:", len(have["Sans"] - both), len(have["Serif"] - both))
    gaps = collections.defaultdict(set)
    for c in left: gaps[block[c]].add(c)
    size = collections.Counter(block[c] for c in vis)
    order = sorted(gaps.items(), key=lambda x: -len(x[1]))
    out["gaps"] = [[k, len(v), size[k]] for k, v in order]
    names = {s for v in sc.values() for s in v} - {"Common", "Inherited"}
    out["scripts_done"] = sum(1 for s in names if (x := {c for c in vis if s in sc.get(c, ())}) and x & both)
    out["scripts_none"] = sorted(s.replace("_", " ") for s in names if (x := {c for c in vis if sc.get(c) == {s}}) and not x & both)
    print("scripts", out["scripts_done"], "none:", out["scripts_none"]); print(out["gaps"][:22])
    json.dump(out, open(ROOT / "dist/coverage.json", "w", encoding="utf-8"), indent=1)
    (ROOT / "dist/missing.txt").write_text("# Characters no Lookalike font draws yet, by Unicode block.\n# Emoji are left to the device and not listed.\n# Fill gaps by adding fonts to sources/extra/ and rebuilding.\n\n"
        + "\n".join(f"{k}: {len(v):,} of {size[k]:,}\n  {spans(v)}" for k, v in order) + "\n", "utf-8", newline="\n")
    n = len(vis)
    (ROOT / "dist/coverage.md").write_text(f"""# Unicode 18 coverage of the built fonts

| | Characters |
|---|---|
| With a visible shape | {n:,} |
| Drawn by both families | {len(both):,} ({100 * len(both) / n:.1f}%) |
| Emoji left to the device | {out['emoji_left_to_device']:,} |
| Still missing | {len(left):,} |
| Missing and Chinese (Han) | {len(left & han):,} |

Everyday writing systems without Han: {out['everyday_no_han_covered']:,} of {out['everyday_no_han']:,}.

| File | Characters | Glyphs |
|---|---|---|
""" + "\n".join(f"| {k} | {a:,} | {b:,} |" for k, (a, b) in files.items())
        + "\n\n| Gap by block | Missing | Block size |\n|---|---|---|\n" + "\n".join(f"| {k} | {v:,} | {s:,} |" for k, v, s in out["gaps"]) + "\n", "utf-8", newline="\n")

if __name__ == "__main__":
    main()
