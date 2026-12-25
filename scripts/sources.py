"""Decide which open font supplies each character.

To add characters, drop a .ttf or .otf font into sources/extra/ and rebuild. It is
used for anything the fonts before it lack. Nothing else needs to change.
"""
import functools, re, unicodedata
from fontTools.ttLib import TTFont
from build import ROOT, confusables

UCD = ROOT / "sources/unicode"
EXTRA = ROOT / "sources/extra"
CORE = ROOT / "sources/liberation/liberation-fonts-ttf-2.1.5"
# Scripts Unicode lists as in everyday or limited modern use (UAX #31).
EVERYDAY = set("""Common Inherited Arabic Armenian Bengali Bopomofo Cyrillic Devanagari Ethiopic Georgian Greek
Gujarati Gurmukhi Han Hangul Hebrew Hiragana Kannada Katakana Khmer Lao Latin Malayalam Myanmar Oriya Sinhala Tamil
Telugu Thaana Thai Tibetan Adlam Balinese Bamum Batak Canadian_Aboriginal Chakma Cham Cherokee Hanifi_Rohingya Javanese
Kayah_Li Lepcha Limbu Lisu Mandaic Meetei_Mayek Miao New_Tai_Lue Newa Nko Nyiakeng_Puachue_Hmong Ol_Chiki Osage
Saurashtra Sundanese Syloti_Nagri Syriac Tai_Le Tai_Tham Tai_Viet Tifinagh Vai Wancho Yi""".split())
CJK = {"Han", "Hangul", "Hiragana", "Katakana", "Bopomofo"}
# Fonts with characters of many scripts but no shaping rules for them. They are asked last, in this order.
BROAD = {"Plangothic": "Sans", "Jigmo": "Serif"}
# Drawings not to take, after a comparison with the Unicode charts.
NOT_FROM = {
    "Plangothic": {
        0xFBCB, 0xFDCD, 0x10ED7, 0x18CFF, 0x1F8D8,  # a part is missing or wrong
        0x13440, *range(0x13447, 0x13456),  # pictures of a control, not marks that sit on a hieroglyph
        0x1AFFA, 0x1AFFE},  # far thinner than the letters beside them
    "Jigmo": {*range(0x2FFC, 0x3000), 0x31EF},  # smaller boxes than the rest of the set
}
SWAPPED = {"Plangothic": [(0x1CEF1, 0x1CEF2), (0x1F7FD, 0x1F7FE)]}  # drawn as each other
TOO_BIG = {"Plangothic": {0x116D0: 0.73}}
# Too few of their characters in any font here to write with.
PARTIAL = {"Jurchen", "Garay"}
# Radical signs, strokes, old numerals, reading marks and duplicates of Chinese characters. They go in the second CJK file, where they get a block.
COPYING = {*range(0x2E80, 0x2FE0), *range(0x31C0, 0x31F0), *range(0x3038, 0x303B), *range(0x3192, 0x31A0), *range(0x2F800, 0x2FA20)}
# Fonts that supply these characters and nothing else. The hieroglyphs all come from one font, so they match.
# So do the signs for stacking and damage, which it draws as small pictures: nothing here stacks them, and they should not hide.
ONLY_FROM = {"UniHieroglyphica": {*range(0x13000, 0x13441), *range(0x13447, 0x14400)},
             "NotoSansEgyptianHieroglyphs": set(range(0x13441, 0x13447))}
SEAL = ("Sealie", range(0x3D000, 0x3FC40))  # goes in a CJK file of its own
SKIP_FONT = re.compile(r"UI-|Mono-|Display-|Test-|Unjoined-|Looped-|Rotated-|Vertical-|Tifinagh.+-|Syriac[EW]|Kufi|Nastaliq|Rashi|Emoji|TraditionalNushu")


def rows(file):
    for line in open(UCD / file, encoding="utf-8"):
        m = re.match(r"([0-9A-F]+)(?:\.\.([0-9A-F]+))?\s*;\s*([^#\n]+)", line)
        if m:
            yield range(int(m[1], 16), int(m[2] or m[1], 16) + 1), m[3].strip()


CODES = {p[2]: p[1] for p in ([x.strip() for x in line.split("#")[0].split(";")]
                              for line in open(UCD / "PropertyValueAliases.txt", encoding="utf-8")) if p[0] == "sc"}

OT_TAG = {"Laoo": "lao ", "Yiii": "yi  ", "Nkoo": "nko ", "Vaii": "vai "}  # the rest are the lowercase code


@functools.cache
def scripts():
    """Codepoint -> every script it is used with."""
    out = {c: {s} for r, s in rows("Scripts.txt") for c in r}
    alias = {}
    for line in open(UCD / "PropertyValueAliases.txt", encoding="utf-8"):
        p = [x.strip() for x in line.split("#")[0].split(";")]
        if p[0] == "sc":
            alias[p[1]] = p[2]
    for r, s in rows("ScriptExtensions.txt"):
        for c in r:
            out[c] = {alias[x] for x in s.split()}
    return out


@functools.cache
def categories():
    cats, start = {}, None
    for line in open(UCD / "UnicodeData.txt", encoding="utf-8"):
        cp, name, cat = line.split(";")[:3]
        cp = int(cp, 16)
        if name.endswith("First>"):
            start = cp
        elif name.endswith("Last>"):
            cats.update(dict.fromkeys(range(start, cp + 1), cat))
        else:
            cats[cp] = cat
    return cats


# Format characters that do have a shape: number and verse signs, and the Ogham space.
DRAWN = {*range(0x600, 0x606), 0x6DD, 0x70F, 0x890, 0x891, 0x8E2, 0x110BD, 0x110CD, 0x1680}


def visible():
    """Characters with a shape of their own to draw."""
    return {c for c, k in categories().items() if c in DRAWN or k not in ("Co", "Cs", "Cc", "Cf", "Zs", "Zl", "Zp")
            and not (0xFE00 <= c <= 0xFE0F or 0xE0100 <= c <= 0xE01EF)}


@functools.cache
def emoji():
    """Left to the device's own color emoji font."""
    return {c for r, p in rows("emoji-data.txt") if p.startswith("Emoji_Presentation") for c in r}


@functools.cache
def joining():
    """Letters that change shape to join the next one, as in Arabic."""
    return {c for r, rest in rows("ArabicShaping.txt") for c in r if rest.split(";")[1].strip() in ("D", "R", "L")}


@functools.cache
def fonts(weight):
    """[(path, style, codepoints, turn)] with the wanted weight, or Regular if there is none.

    turn: 0 for Noto, 1 for a font in sources/extra/, 2 or more for one in BROAD. A later turn only fills gaps."""
    out = []
    paths = sorted((ROOT / "sources/noto").glob("*-Regular.ttf")) + sorted(p for p in EXTRA.glob("*.[to]tf") if "-Bold" not in p.name)
    for p in paths:
        if SKIP_FONT.search(p.name) or p.name.startswith(SEAL[0]):
            continue
        q = p.with_name(p.name.replace("-Regular", f"-{weight}"))
        p = q if q.exists() else p
        style = "Serif" if "Serif" in p.name or "Naskh" in p.name else "Sans" if "Sans" in p.name else "Other"
        f = TTFont(p, lazy=True)
        cps, turn = {c for c, g in f.getBestCmap().items() if g != ".notdef"}, int(p.parent == EXTRA)
        cps &= next((v for k, v in ONLY_FROM.items() if p.name.startswith(k)), cps)
        for i, (name, look) in enumerate(BROAD.items()):
            if p.name.startswith(name) and turn:
                style, turn = look, 2 + i
                cps = {c for c in cps - joining() - NOT_FROM.get(name, set()) if not scripts().get(c, set()) & PARTIAL}
        out.append((p, style, cps, turn))
    return out


@functools.cache
def cjk_font(family):
    return set(TTFont(ROOT / f"sources/noto-cjk/Noto{family}CJKsc-Regular.otf", lazy=True).getBestCmap())


@functools.cache
def choose(family, weight, group):
    """Return [(font path, codepoints to take)] for 'everyday' or 'extended'."""
    sc, vis = scripts(), visible() | set(range(0x13430, 0x13440))  # format characters that the font shows on purpose
    core = set(TTFont(CORE / f"Liberation{family}-{weight}.ttf", lazy=True).getBestCmap()) - HALVES
    everyday = lambda c: bool(sc.get(c, set()) & EVERYDAY)
    names = {s for v in sc.values() for s in v}
    wanted = (EVERYDAY - CJK) if group == "everyday" else (names - EVERYDAY) | CJK
    picks, done = {}, set(core)
    # The CJK file already has some of the shared signs, such as box drawing.
    pool = [(p, st, cps - cjk_font(family) if t >= 2 else cps, t) for p, st, cps, t in fonts(weight)]
    # Real scripts first, then shared symbols from whatever is left.
    for s in sorted(wanted - {"Common", "Inherited"}) + [x for x in ("Inherited", "Common") if x in wanted]:
        need = {c for c in vis if s in sc.get(c, ())} - emoji()
        if s in ("Common", "Inherited"):
            need = {c for c in need if not 0x2E80 <= c <= 0x33FF and not 0xFE30 <= c <= 0xFE4F and not 0xFF00 <= c <= 0xFFEF
                    and not 0x1F200 <= c <= 0x1F2FF}
        if group == "extended":
            # Han and kana belong here only if the CJK file has no room for them.
            need = {c for c in need if (c not in cjk_font(family) if s in CJK else not everyday(c))}
        if group == "everyday":  # wide punctuation and kana marks come from the CJK file
            need = {c for c in need if not 0x3000 <= c <= 0x303F and c != 0x30FB and not 0xFF61 <= c <= 0xFF65}
        # A script the core font already draws only needs its gaps filled.
        shared = s in ("Common", "Inherited", "Latin", "Greek", "Cyrillic", "Hebrew")
        need -= done if shared else {c for c in core if group == "everyday" and "Latin" in sc.get(c, ())}
        left, first = set(need), True
        while left:
            turn = min((t for _, _, cps, t in pool if cps & left), default=None)
            if turn is None or s in CJK and turn >= 2:  # han() has the rest
                break
            now = [(p, st, len(cps & left)) for p, st, cps, t in pool if t == turn and cps & left]
            ok = [x for x in now if x[2] >= (0.4 * max(n for _, _, n in now) if first else 1)]
            p, _, _ = max(ok, key=lambda x: (x[1] == family, x[2], -len(x[0].name)))
            take = next(cps for q, _, cps, _ in pool if q == p) & left
            picks.setdefault(p, set()).update(take)
            left -= take
            done |= take
            first = False
    if group == "extended":  # each script keeps the accents its own font was designed with
        full = {p: cps for p, _, cps, _ in pool}
        for p, cps in picks.items():
            mine = {x for c in cps for x in sc.get(c, ()) if len(sc[c]) == 1} - {"Common", "Inherited"} - CJK
            cps |= {c for c in full[p] if categories().get(c) in ("Mn", "Mc", "Me") and sc.get(c, set()) & mine}
    return list(picks.items())


# Liberation draws these two halves of an arc on top of each other or past the letter.
HALVES = set(range(0xFE20, 0xFE24))


@functools.cache
def rare_han(family):
    """[(font path, codepoints)] for the Chinese and Japanese characters that the main CJK file has no room for."""
    sc, near = scripts(), [*range(0x2E80, 0x3400), *range(0xFE30, 0xFE50), *range(0xFF00, 0xFFF0), *range(0x1F200, 0x1F300)]
    left = {c for c in visible() if sc.get(c, set()) & CJK} | set(near) & visible()
    moved = COPYING | set(han_copies())
    left -= emoji() | cjk_font(family) - moved
    for group in ("everyday", "extended"):
        left -= {c for _, cps in choose(family, "Regular", group) for c in cps}
    noto = left & moved & cjk_font(family)  # the closest match for the letters beside them
    out, left = [(ROOT / f"sources/noto-cjk/Noto{family}CJKsc-Regular.otf", noto)], left - noto
    for p, _, cps, _ in sorted((f for f in fonts("Regular") if f[0].stem.startswith(("Jigmo", "Plangothic"))), key=lambda f: (f[1] != family, f[0].name)):
        if cps & left:
            out.append((p, cps & left))
            left -= cps
    return out + [(EXTRA / f"{SEAL[0]}-Regular.ttf", set(SEAL[1]) & visible())]


@functools.cache
def han_copies():
    """Radical signs and rare Chinese characters that pass for a more common character -> that character."""
    sc, groups = scripts(), {}
    known = {c for c in cjk_font("Sans") if c not in COPYING and unicodedata.normalize("NFKC", chr(c)) == chr(c)}
    for c, a in confusables().items():
        if (sc.get(c, set()) & CJK or c in COPYING) and categories().get(c, "Mn")[0] in "LNS":
            groups.setdefault(a, {ord(a)} if len(a) == 1 else set()).add(c)
    out = {}
    for a, group in groups.items():
        real = sorted((c for c in group if c in known and sc.get(c, set()) & CJK), key=lambda c: (sc[c] != {"Han"}, chr(c) != a, c)) or [min(group - COPYING or group)]
        out |= {c: real[0] for c in group if (c in COPYING or c not in cjk_font("Sans")) and c != real[0] and sc.get(c, set()) & CJK}
    for c in COPYING | {c for c in visible() if 0xF900 <= c <= 0xFAFF}:
        plain = unicodedata.normalize("NFKC", chr(c))
        if len(plain) == 1 and plain != chr(c) and (c in COPYING or c not in cjk_font("Sans")):
            out[c] = ord(plain)
    for line in (ROOT / "scripts/han_pairs.txt").read_text("utf-8").splitlines():
        if not line.startswith("#"):
            c, plain = (int(x, 16) for x in line.split()[:2])
            assert (c in COPYING or c not in cjk_font("Sans")) and plain not in COPYING and plain in cjk_font("Sans"), line
            out.setdefault(c, plain)
    return out


def han_notes():
    """Rare characters that pass for a common one but that names and older text really use -> the common one.
    They stay plain in the main CJK file, and check.html mentions them."""
    groups, out = {}, {}
    for c, a in confusables().items():
        if c in cjk_font("Sans") and 0x3400 <= c < 0x2F800 and not 0xF900 <= c <= 0xFAFF and scripts().get(c) == {"Han"}:
            groups.setdefault(a, {ord(a)} if len(a) == 1 else set()).add(c)
    for group in groups.values():
        common = sorted(c for c in group if 0x4E00 <= c <= 0x9FFF)
        if common:
            out |= {c: common[0] for c in group if 0x3400 <= c <= 0x4DBF or c >= 0x20000}
    return {c: a for c, a in out.items() if c not in han_copies()}


if __name__ == "__main__":
    for fam in ("Sans", "Serif"):
        for g in ("everyday", "extended"):
            r = choose(fam, "Regular", g)
            print(fam, g, len(r), "fonts", len(set().union(*(c for _, c in r))), "chars")
            print("  ", ", ".join(f"{p.stem.replace('-Regular', '')}:{len(c)}" for p, c in r))
