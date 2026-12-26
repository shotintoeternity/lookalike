"""Write dist/check.html: paste text, see every lookalike and hidden character named. Works offline, sends nothing."""
import base64, functools, json, sys, unicodedata
from build import ROOT, compat_ascii, confusables
from build_text import ARMENIAN, FULLWIDTH, IN_CONTEXT, LATIN, always, page_notice
from sources import han_copies, han_notes, scripts

# Digits that the fonts leave plain, because real numbers are written with nothing but these.
DIGITS = {0x16132: "C", 0x16134: "U", 0x16136: "S", 0x16D71: "8", 0x16D73: "3", 0x16D76: "6", 0x11DE1: "l", 0x1E5F3: "2", 0x1E5FA: "9"}


def copies():
    """Character -> the ASCII character it passes for."""
    out, sc = {}, scripts()
    for c, a in confusables().items():
        if c > 127 and len(a) == 1 and a.isascii() and unicodedata.category(chr(c))[0] in "LNPS" and unicodedata.category(chr(c)) != "Lm" \
                and "Latin" not in sc.get(c, ()):  # African and phonetic Latin letters are ordinary; the font's own list has the rest
            out[chr(c)] = a
    for line in (ROOT / "scripts/other_scripts.txt").read_text("utf-8").splitlines():
        if not line.startswith("#"):
            _, c, a, _ = line.split()
            out[c] = a
    out |= {chr(c): a for c, a in [*compat_ascii(), *DIGITS.items()] if c > 127}
    out |= {chr(c): a for c, a in always().items()} | {chr(c): a for c, a in FULLWIDTH.items()}
    out |= {k if isinstance(k, str) else chr(k): v for d in (IN_CONTEXT, ARMENIAN, LATIN) for k, v in d.items()}
    out |= dict(zip("╱⟋⁃˗\u037e\U0001fbd6\U0001fbd7\U0001fbdc\U0001cefc", "//--;//VV", strict=True))
    # Proper punctuation in ordinary text, and marks that Chinese and Japanese use.
    for c in "‘’‚‛“”„‐‑‒–—−·•…、。・×ǃ":
        out.pop(c, None)
    return {c: a for c, a in out.items() if a != c}


def name(c):
    """From the Unicode file, because Python does not know the newest characters."""
    return unicodedata.name(c, "").capitalize() or new_names().get(c, "")


@functools.cache
def new_names():
    rows = (line.split(";")[:2] for line in open(ROOT / "sources/unicode/UnicodeData.txt", encoding="utf-8"))
    return {chr(int(c, 16)): n.capitalize() for c, n in rows}


# Added to Unicode for names and official records: Extension D and Extension I. The fonts mark them, the checker only notes them.
NAMES = {*range(0x2B740, 0x2B81E), *range(0x2EBF0, 0x2EE5E)}


def main():
    table = copies()
    (ROOT / "build/copies.json").write_text(json.dumps(table, ensure_ascii=False), "utf-8")
    han = "".join(chr(c) + chr(a) for c, a in sorted(han_copies().items()) if c not in NAMES)
    rare = "".join(chr(c) + chr(a) for c, a in sorted((han_notes() | {c: a for c, a in han_copies().items() if c in NAMES}).items()))
    (ROOT / "build/han.json").write_text(json.dumps([han, rare]), "utf-8")
    data = [[c, a, name(c)] for c, a in sorted(table.items())]
    (ROOT / "build/check-data.json").write_text(json.dumps({"copies": data, "han": han, "rare": rare}, ensure_ascii=True, separators=(",", ":")), "utf-8")
    print(f"{len(table)} characters, {len(han_copies())} Chinese ones")
    page()


def page():
    """dist/check.html, from build/check-data.json and the web fonts."""
    text = (ROOT / "build/check-data.json").read_text("utf-8")
    font = lambda f: base64.b64encode((ROOT / f"dist/web/lookalike-{f}.woff2").read_bytes()).decode()
    html = (ROOT / "scripts/check.html").read_text("utf-8")
    for key, value in {"@SANS@": font("sans-regular"), "@SERIF@": font("serif-regular"), "@CHECK@": (ROOT / "scripts/check.js").read_text("utf-8"),
                       "@REPORT@": (ROOT / "scripts/report.js").read_text("utf-8"),
                       "@DATA@": text.replace("</", "<\\/")}.items():
        assert html.count(key) == 1, key
        html = html.replace(key, value)
    code = "\n\n".join((ROOT / f"LICENSE-{n}").read_text("utf-8").strip() for n in ("MIT", "UNICODE"))
    code = f"\n<!--\nThe code in this page is under the MIT License below or the Apache License 2.0, https://www.apache.org/licenses/LICENSE-2.0, as you prefer.\nThe character data in it is made from Unicode data, under the Unicode License below.\n\n{code}\n-->\n"
    (ROOT / "dist/check.html").write_text(html + page_notice("Sans-Serif") + code, "utf-8", newline="\n")
    print(f"check.html: {len(html) / 1000:.0f} KB")


if __name__ == "__main__":
    page() if "page" in sys.argv else main()
