"""Score the fonts on samples written by people who had not seen the rules. Writes build/fresh.json for score.js.

  score.py [1|2] [-v]    set1.json (the checker was improved with it) or set2.json (written after that)

In the sets a planted character stands as {U+0430}. Samples whose part is "honest..." have none and must stay clean.
"""
import json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]
from shaping import Font
from verify_marks import words


def parse(s):
    """The text itself, and where its planted characters are."""
    out, planted = "", set()
    for part in re.split(r"(\{U\+[0-9A-Fa-f]{4,6}\})", s):
        if re.fullmatch(r"\{U\+[0-9A-Fa-f]+\}", part):
            planted.add(len(out))
            out += chr(int(part[3:-1], 16))
        else:
            out += part
    return out, planted


def shown(font, plus, text):
    """Characters shown with a block or a label. What the main font does not have goes to the next font that has it, as in a browser."""
    out, i = set(font.shown(text)), 0
    own = lambda c: ord(c) in font.cmap or c.isspace()
    while i < len(text):
        if own(text[i]):
            i += 1
            continue
        other = next((f for f in plus if ord(text[i]) in f.cmap), None)
        j = i + 1
        while other and j < len(text) and not own(text[j]) and ord(text[j]) in other.cmap:
            j += 1
        out -= set(range(i, j))
        if other:
            out |= {i + x for x in other.shown(text[i:j])}
        i = j
    return out


if __name__ == "__main__":
    which = "2" if "2" in sys.argv[1:] else "1"
    verbose, data, table = "-v" in sys.argv, [], defaultdict(list)
    font, plus = Font(ROOT / "dist/LookalikeSans-Regular.ttf"), [Font(p) for p in sorted((ROOT / "dist").glob("LookalikeSansPlus*.ttf"))]
    for s in json.loads((ROOT / f"tests/fresh/set{which}.json").read_text("utf-8")):
        text, planted = parse(s["text"])
        seen = shown(font, plus, text)
        data.append({**s, "text": text, "raw": s["text"], "planted": len(planted)})
        if planted:
            table[s["part"]].append((len(planted & seen), len(planted), s))
        else:
            ws = words(text)
            table[s["part"]].append((sum(bool(w & seen) for w in ws), len(ws), s))
    (ROOT / "build/fresh.json").write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    for part, rows in table.items():
        if part.startswith("honest"):
            print(f"honest text: {sum(r[0] for r in rows)} of {sum(r[1] for r in rows)} words marked, in {sum(r[0] > 0 for r in rows)} of {len(rows)} samples")
        else:
            print(f"{part:8}{sum(r[0] > 0 for r in rows):4} of {len(rows)} fakes marked")
        for n, of, s in rows if verbose else ():
            if (n > 0) == (part.startswith("honest")):
                print("   ", s["id"], s["text"][:110], "|", s.get("why", ""))
    fakes = [r for p, rows in table.items() if not p.startswith("honest") for r in rows]
    print(f"all     {sum(r[0] > 0 for r in fakes):4} of {len(fakes)} fakes marked")
