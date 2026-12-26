"""Lookalike marking for the sans and serif families. Used by build_family.py.

apply_marks() makes four kinds of change:
1. Lookalikes are reversed out of a solid block. An added stroke or dot would
   read as a diacritic, as in Vietnamese, so the mark is not one.
2. Rules (rules.py) remove the block when the text around a letter shows that it
   belongs there, or add one to a letter that stands alone in foreign text.
3. Hidden characters get a visible label.
4. Sans only: capital I gains serifs, because Arial-style I and l match.
"""
import copy, re, unicodedata
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.basePen import DecomposingPen as _Decomposing
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from build import HIDDEN as ALL_HIDDEN, ROOT, TAGS as TAG_LETTERS, compat_ascii, confusables, rect
import rules

SRC = ROOT / "sources/liberation/liberation-fonts-ttf-2.1.5"
VERSION = "0.7"


def page_notice(*names):
    """Copyright notices as an HTML comment. Goes at the end of a page, so the charset tag stays in the first 1024 bytes."""
    text = "\n\n".join((ROOT / f"dist/LICENSE-Lookalike-{n}.txt").read_text("utf-8").split("This Font Software is licensed")[0].strip() for n in names)
    assert "-->" not in text and "--!>" not in text
    return f"\n<!--\nLookalike {VERSION}. The fonts in this page are under the SIL Open Font License 1.1, https://openfontlicense.org\n\n{text}\n-->\n"

# Character -> the ASCII character it imitates (used for shape if missing).
IN_CONTEXT = dict(zip(
    "асԁеҽһіјӏкорԛѕуүѵхԝАВСЕԌНҺІӀЈКМОРԚЅТУҮѴХԜ" "αϲικηνορυϳΑΒϹΕΗΙͿΚΜΝΟΡΤΥΧΖϜϺϒ",
    "acdeehijlkopqsyyvxwABCEGHHIIJKMOPQSTYYVXW" "aciknvopujABCEHIJKMNOPTYXZFMY", strict=True))
ALWAYS = dict(zip("ȷſᴄᴏᴠᴡᴢǀℓ℮⁄∕꞉˸․꞊" "ƅ\u212aꭇꜱᴀᴅᴇᴊᴋᴍᴘᴛᴜ⧸˂˃\u1fef\U0001df5a\U0001df6a\U0001df7d\U0001df81\U0001df71", "jfcovwz|le//::.=" "bKrsadejkmptu/<>`aAwEj", strict=True)) | {"\U0001df5d": "ie"}
# Marked unless the text around them is African, phonetic, Turkish or maths (see rules.latin).
LATIN = dict(zip("ıɑɡɩƖǃ∶", "iagil!:", strict=True))
ARMENIAN = dict(zip("օոհսցգյՕՍՏ", "onhugqjOUS", strict=True))
FULLWIDTH = {c: chr(c - 0xFEE0) for c in range(0xFF01, 0xFF5F) if chr(c - 0xFEE0).isalnum()}
# Scripts whose text may hold a zero-width space only to deceive. Others, such as
# Thai, use it to show where words end.
MARK_SCRIPTS = {"DFLT", "latn", "cyrl", "grek", "armn", "cher", "hebr", "copt", "bopo"}
OWN_SCRIPTS = {"DFLT", "latn", "cyrl", "grek", "armn", "cher"}
# Declared languages that write i without a dot: Turkish and its relatives, and the Dene languages of Canada.
DOTLESS = ("TRK ", "AZE ", "CRT ", "TAT ", "GAG ", "KRK ", "ZZA ", "ATH ", "CHP ", "SAY ", "SLA ")
SPACELESS = ("KHM ", "THA ", "LAO ", "BRM ")  # declared languages that use a zero-width space between words
JOINERS = {0x200C: "ZWNJ", 0x200D: "ZWJ", 0x200E: "LRM", 0x200F: "RLM", 0x61C: "ALM"}
# Soft hyphens are ordinary in web pages and Word files, so they stay hidden.
HIDDEN = {**{c: l for c, l in ALL_HIDDEN.items() if c != 0xAD and c not in JOINERS},
          0x206A: "ISS", 0x206B: "ASS", 0x206C: "IAFS", 0x206D: "AAFS", 0x206E: "NADS", 0x206F: "NODS",
          0xFFF9: "IAA", 0xFFFA: "IAS", 0xFFFB: "IAT", 0xE0001: "TAG", 0xE007F: "END",
          0x17B4: "KIV", 0x17B5: "KIV", **{c: "MUS" for c in range(0x1D173, 0x1D17B)}}
SELECTORS = {**{0xFE00 + i: f"VS{i + 1}" for i in range(16)}, **{0xE0100 + i: f"VS{i + 17}" for i in range(240)},
             0x180B: "FVS1", 0x180C: "FVS2", 0x180D: "FVS3", 0x180F: "FVS4"}
TAGS = TAG_LETTERS
# Invisible code points with no meaning yet. One label serves them all.
UNASSIGNED = [0x2065, *range(0xFFF0, 0xFFF9), 0xE0000, *range(0xE0002, 0xE0020), *range(0xE0080, 0xE0100), *range(0xE01F0, 0xE1000)]
NEW_INDIC = {"beng": "bng", "deva": "dev", "gujr": "gjr", "guru": "gur", "knda": "knd", "mlym": "mlm", "orya": "ory", "taml": "tml", "telu": "tel", "mymr": "mym"}


def maths_greek():
    """Greek maths letters drawn like a Latin capital or a small o."""
    for cp, a in confusables().items():
        if 0x1D6A8 <= cp <= 0x1D7CB and len(a) == 1 and a.isascii() and (a.isupper() or a in "lo") and unicodedata.normalize("NFKC", chr(cp)) not in "σΣ":
            yield cp, "I" if a == "l" else a


def always():
    """Never ordinary text. U+2010 and U+2011 are proper hyphens, so they are not here."""
    return {**{ord(c): a for c, a in ALWAYS.items()}, **{c: a for c, a in [*compat_ascii(), *maths_greek()] if c < 0xFF00 or c > 0xFFFF}}


def in_context(cmap):
    """Lookalikes whose mark depends on the letters around them."""
    out = {ord(c): a for c, a in {**IN_CONTEXT, **ARMENIAN}.items() if c in IN_CONTEXT or ord(c) in cmap}
    for cp, a in confusables().items():
        if (0x13A0 <= cp <= 0x13F5 or 0xAB70 <= cp <= 0xABBF) and len(a) == 1 and a.isascii() and a.isalnum() and cp in cmap:
            out[cp] = a
    return out


def is_native(cp):
    """Letters of the scripts whose lookalikes are judged in context."""
    return (0x370 <= cp <= 0x58F or 0x13A0 <= cp <= 0x13FF or 0x1F00 <= cp <= 0x1FFF or 0xAB70 <= cp <= 0xABBF) \
        and unicodedata.category(chr(cp)) in ("Lu", "Ll", "Lt", "Lo")


class DecomposingPen(_Decomposing):
    """Copy an outline with its borrowed parts written out."""
    def __init__(self, out, glyphs):
        super().__init__(glyphs)
        self.out = out
        for k in ("moveTo", "lineTo", "qCurveTo", "closePath", "endPath"):
            setattr(self, k, getattr(out, k))


def serifed_i(font):
    """Add slab serifs to capital I inside its existing advance width."""
    glyf, g = font["glyf"], font["glyf"]["I"]
    x0, x1, top, adv = g.xMin, g.xMax, g.yMax, font["hmtx"]["I"][0]
    lo, hi, t = 40, adv - 40, 150 if x1 - x0 < 230 else 230
    names = {g: c for c, g in font.getBestCmap().items()}
    users = [n for n in font.getGlyphOrder() if glyf[n].isComposite() and any(c.glyphName == "I" for c in glyf[n].components)]
    for n in users:
        if "I" not in unicodedata.normalize("NFD", chr(names.get(n, 0x49))):  # another letter that only borrows the shape
            pen = TTGlyphPen(None)
            font.getGlyphSet()[n].draw(DecomposingPen(pen, font.getGlyphSet()))
            glyf[n] = pen.glyph()
            continue
        glyf[n].removeHinting()  # written for the old shape
        for c in glyf[n].components:
            if c.glyphName != "I" and hasattr(c, "y") and glyf[c.glyphName].yMin + c.y > top * 0.9:
                c.y += 60  # keep accents clear of the serif
    pen = TTGlyphPen(None)
    pts = [(lo, 0), (lo, t), (x0, t), (x0, top - t), (lo, top - t), (lo, top),
           (hi, top), (hi, top - t), (x1, top - t), (x1, t), (hi, t), (hi, 0)]
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()
    glyf["I"] = pen.glyph()
    glyf["I"].recalcBounds(glyf)
    font["hmtx"]["I"] = (adv, lo)
    for n in users:
        glyf[n].recalcBounds(glyf)
        font["hmtx"][n] = (font["hmtx"][n][0], glyf[n].xMin)


def more_anchors(font):
    """Liberation Serif can place accents on A to Z only. Do the same for its other letters, so
    stressed Russian and Yoruba come out right."""
    glyf, cmap, ids = font["glyf"], font.getBestCmap(), font.getReverseGlyphMap()
    st = font["GPOS"].table.LookupList.Lookup[0].SubTable[0]
    st = getattr(st, "ExtSubTable", st)
    rows = dict(zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord))
    for c, g in cmap.items():
        x = glyf[g]
        if g in rows or not (0xC0 <= c < 0x2B0 or 0x370 <= c < 0x530 or 0x1E00 <= c < 0x1F00) or unicodedata.category(chr(c))[0] != "L" or not x.numberOfContours:
            continue
        base = unicodedata.normalize("NFD", chr(c))[0]
        near, mid = rows.get(cmap.get(ord(base))) if base != chr(c) else None, (x.xMin + x.xMax) // 2
        rec = ot.BaseRecord()
        rec.BaseAnchor = []
        for i, y in enumerate((x.yMax, x.yMin)):
            a = ot.Anchor()
            a.Format, a.XCoordinate, a.YCoordinate = 1, near.BaseAnchor[i].XCoordinate if near else mid, y
            rec.BaseAnchor.append(a)
        rows[g] = rec
    st.BaseCoverage.glyphs = sorted(rows, key=ids.__getitem__)
    st.BaseArray.BaseRecord = [rows[g] for g in st.BaseCoverage.glyphs]
    st.BaseArray.BaseCount = len(rows)


def tags_of(script):
    from sources import CODES, OT_TAG
    code = CODES[script]
    old = OT_TAG.get(code, code.lower())
    new = NEW_INDIC.get(old)
    return [old, *([new + "2", new + "3"] if new else [])]


def fill_defaults(table):
    """Give each script an entry for undeclared languages, since rules can only be added to one that exists."""
    for s in table.ScriptList.ScriptRecord:
        if not s.Script.DefaultLangSys:
            lang = s.Script.DefaultLangSys = ot.LangSys()
            lang.LookupOrder, lang.ReqFeatureIndex, lang.FeatureIndex, lang.FeatureCount = None, 0xFFFF, [], 0


def prepend_gsub(font, fea, groups_for, late_groups):
    """Compile fea, then run its lookups first in ccmp or rlig.

    groups_for: (script tag, language tag) -> groups for ccmp. late_groups: script tag -> groups for rlig."""
    old = font["GSUB"] if "GSUB" in font else None
    text = fea.text(fea.standalone)
    addOpenTypeFeaturesFromString(font, text, tables=["GSUB"])
    new = font["GSUB"].table
    if old is None:  # keep the empty shell, with a script to hang the features on
        addOpenTypeFeaturesFromString(font, "languagesystem DFLT dflt; feature ccmp { sub %s by %s; } ccmp;" % ((font.getGlyphOrder()[1],) * 2), tables=["GSUB"])
        old = font["GSUB"]
    font["GSUB"] = old
    old = old.table
    n = len(new.LookupList.Lookup)
    for lookup in old.LookupList.Lookup:
        seen = [lookup.SubTable]
        while seen:
            x = seen.pop()
            if isinstance(x, list):
                seen += x
            elif isinstance(x, ot.SubstLookupRecord):
                x.LookupListIndex += n
            elif hasattr(x, "__dict__"):
                seen += [v for v in x.__dict__.values() if isinstance(v, list) or type(v).__module__ == ot.__name__]
    old.LookupList.Lookup = new.LookupList.Lookup + old.LookupList.Lookup
    old.LookupList.LookupCount = len(old.LookupList.Lookup)
    ours = {fea.tags[r.FeatureTag]: r.Feature.LookupListIndex for r in new.FeatureList.FeatureRecord}
    records = old.FeatureList.FeatureRecord
    for r in records:
        r.Feature.LookupListIndex = [i + n for i in r.Feature.LookupListIndex]
    made = {}

    def attach(lang, tag, looks):
        had = next((i for i in lang.FeatureIndex if records[i].FeatureTag == tag), None)
        key = (tag, had, tuple(looks))
        if key not in made:
            rec = ot.FeatureRecord()
            rec.FeatureTag, rec.Feature = tag, ot.Feature()
            rec.Feature.FeatureParams = None
            theirs = [] if had is None else records[had].Feature.LookupListIndex
            rec.Feature.LookupListIndex = looks + theirs
            rec.Feature.LookupCount = len(rec.Feature.LookupListIndex)
            records.append(rec)
            made[key] = len(records) - 1
        lang.FeatureIndex = [i for i in lang.FeatureIndex if i != had] + [made[key]]
        lang.FeatureCount = len(lang.FeatureIndex)

    if not any(s.ScriptTag == "DFLT" for s in old.ScriptList.ScriptRecord):  # what scripts without rules of their own use
        s = ot.ScriptRecord()
        s.ScriptTag, s.Script = "DFLT", ot.Script()
        s.Script.DefaultLangSys, s.Script.LangSysRecord, s.Script.LangSysCount = None, [], 0
        old.ScriptList.ScriptRecord.insert(0, s)
        old.ScriptList.ScriptCount = len(old.ScriptList.ScriptRecord)
    fill_defaults(old)
    for s in old.ScriptList.ScriptRecord:
        s.Script.LangSysRecord = s.Script.LangSysRecord or []
        if s.ScriptTag == "latn" and "dotless" in ours and s.Script.DefaultLangSys:
            have = {l.LangSysTag for l in s.Script.LangSysRecord}
            for tag in {*DOTLESS, *SPACELESS} - have:
                rec = ot.LangSysRecord()
                rec.LangSysTag, rec.LangSys = tag, copy.deepcopy(s.Script.DefaultLangSys)
                s.Script.LangSysRecord.append(rec)
            s.Script.LangSysRecord.sort(key=lambda l: l.LangSysTag)
            s.Script.LangSysCount = len(s.Script.LangSysRecord)
        for name, lang in [("dflt", s.Script.DefaultLangSys), *[(l.LangSysTag, l.LangSys) for l in s.Script.LangSysRecord]]:
            if not lang:
                continue
            looks = sorted({i for g in groups_for(s.ScriptTag, name) for i in ours.get(g, ())})
            attach(lang, "rlig", sorted(i for g in late_groups(s.ScriptTag) for i in ours.get(g, ())))
            attach(lang, "ccmp", looks)
    old.FeatureList.FeatureCount = len(records)


def same_as_latin(font, cmap, taken):
    """Cyrillic and Greek letters drawn exactly like a Latin one, such as \u0451 and \u00eb."""
    gs = font.getGlyphSet()

    def outline(name):
        pen = DecomposingRecordingPen(gs)
        gs[name].draw(pen)
        return tuple(sorted(map(str, pen.value))) + (font["hmtx"][name][0],)

    latin = {outline(g) for c, g in cmap.items() if 0xC0 <= c < 0x250 or 0x1E00 <= c < 0x1F00}
    return [c for c, g in cmap.items() if is_native(c) and c not in taken and outline(g) in latin]


def local_forms(font):
    """Glyph -> the forms that a script or language swaps in for it before other rules run."""
    out, t = {}, font["GSUB"].table if "GSUB" in font else None
    for r in t.FeatureList.FeatureRecord if t and t.FeatureList else []:
        for i in r.Feature.LookupListIndex if r.FeatureTag == "locl" else []:
            for st in t.LookupList.Lookup[i].SubTable:
                for a, b in getattr(getattr(st, "ExtSubTable", st), "mapping", {}).items():
                    if isinstance(b, str):
                        out.setdefault(a, set()).add(b)
    return out


def fix_mark_classes(font):
    """Liberation Sans files 140 accents as letters, which hides words from rules that skip accents."""
    if "GDEF" in font and font["GDEF"].table.GlyphClassDef:
        defs = font["GDEF"].table.GlyphClassDef.classDefs
        for c, g in font.getBestCmap().items():
            # Glyphs from other fonts are named s12.x; their own classes are right for their scripts.
            if unicodedata.category(chr(c)) == "Mn" and defs.get(g) == 1 and not re.match(r"s\d+\.", g):
                defs[g] = 3


def apply_marks(font, family, main=None):
    """main: the family's main font, which lends its ASCII letters when this one has none."""
    from sources import scripts
    cmap = dict(font.getBestCmap())
    glyf, hmtx, upm = font["glyf"], font["hmtx"], font["head"].unitsPerEm
    k = upm / 2048
    if family == "Sans" and not main:
        serifed_i(font)
    fix_mark_classes(font)
    if family == "Serif" and not main:
        more_anchors(font)
        # Liberation Serif draws nothing for a character it lacks, which looks like a space. Draw a box.
        w = hmtx[".notdef"][0]
        pen = TTGlyphPen(None)
        rect(pen, 150, 0, w - 150, 1341)
        rect(pen, 250, 100, w - 250, 1241, hole=True)
        glyf[".notdef"] = pen.glyph()
        glyf[".notdef"].recalcBounds(glyf)
        hmtx[".notdef"] = (w, 150)
    lender = main or font
    abc, scale = lender.getBestCmap(), upm / lender["head"].unitsPerEm
    new = {}

    def ascii_shape(ch):
        rec = DecomposingRecordingPen(lender.getGlyphSet())
        lender.getGlyphSet()[abc[ord(ch)]].draw(rec)
        return rec, lender["hmtx"][abc[ord(ch)]][0] * scale

    def add(name, glyph, width):
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        hmtx[name] = (round(width), getattr(glyph, "xMin", 0))

    def marked(name, base=None, width=None, char=None, roomy=False):
        """Cut a letter out of a block. base: one of our glyphs; char: a borrowed ASCII letter.
        roomy: widen the block for a shape that would shrink too far to read, such as a slash."""
        if base:
            rec, adv, z = DecomposingRecordingPen(font.getGlyphSet()), hmtx[base][0], 1
            font.getGlyphSet()[base].draw(rec)
        else:
            (rec, adv), z = ascii_shape(char), scale
        width = round(width or adv)
        box = BoundsPen(None)
        rec.replay(box)
        ink = (box.bounds[2] - box.bounds[0]) * z if box.bounds else 0
        if roomy and ink * 0.75 > width - 60 * k:
            width = round(ink + 120 * k)
        pen = TTGlyphPen(None)
        rect(pen, 0, round(-434 * k), width, round(1640 * k))
        if box.bounds:
            x0, y0, x1, y1 = (v * z for v in box.bounds)
            dx, room, fit = (width - adv) / 2, width - 60 * k, 1
            if x1 - x0 > room and room > 0:  # shapes wider than their space, such as slashes
                fit = room / (x1 - x0)
                dx = 30 * k - x0 * fit
            elif x0 + dx < 0 or x1 + dx > width:
                dx = (width - x1 - x0) / 2
            low, high = -404 * k, 1610 * k  # keep tails and accents inside the block
            if (y1 - y0) * fit > high - low:
                fit = (high - low) / (y1 - y0)
                dx = (width - (x0 + x1) * fit) / 2
            dy = y0 * (1 - fit)
            dy += max(0, low - y0 * fit - dy) - max(0, y1 * fit + dy - high)
            # Reversed contours cut the letter out of the block.
            rec.replay(ReverseContourPen(TransformPen(pen, (fit * z, 0, 0, fit * z, dx, dy))))
        add(name, pen.glyph(), width)

    def label(name, text):
        pen, w = TTGlyphPen(None), round(1250 * k)
        r = lambda *v, **kw: rect(pen, *(round(x * k) for x in v), **kw)
        r(40, -300, 1210, 1500)
        r(140, -200, 1110, 1400, hole=True)
        rows = [text[:2], text[2:]] if len(text) > 2 else [text]
        for i, row in enumerate(rows):
            shapes = [ascii_shape(c) for c in row]
            z = min(0.42, 900 * k / max(1, sum(a for _, a in shapes)))
            x, y = (w - sum(a for _, a in shapes) * z) / 2, (720 - 780 * i if len(rows) == 2 else 330) * k
            for rec, adv in shapes:
                rec.replay(TransformPen(pen, (z * scale, 0, 0, z * scale, x, y)))
                x += adv * z
        add(name, pen.glyph(), w)

    fea = rules.Fea()
    clear, mark = {}, {}  # marked -> plain and the other way round
    char = {}
    if not main:
        for cp, a in in_context(cmap).items():
            name, plain = f"spoof.u{cp:04X}", cmap.get(cp)
            if not plain:  # give a missing letter a plain form too
                plain = f"plain.u{cp:04X}"
                pen = TTGlyphPen(font.getGlyphSet())
                pen.addComponent(cmap[ord(a)], (1, 0, 0, 1, 0, 0))
                add(plain, pen.glyph(), hmtx[cmap[ord(a)]][0])
            marked(name, plain)
            new[cp] = char[cp] = name
            clear[name] = plain
        for cp, a in {**{ord(c): a for c, a in LATIN.items()}, **always()}.items():
            new[cp] = f"spoof.u{cp:04X}"
            plain = cmap.get(cp, cmap[ord(a[0])])
            marked(new[cp], plain, roomy=chr(cp) not in LATIN)
            if chr(cp) in LATIN:
                clear[new[cp]] = plain
        wide = {}  # plain fullwidth glyph -> marked one
        for cp, a in FULLWIDTH.items():
            base, plain, name = cmap[ord(a)], f"plain.u{cp:04X}", f"spoof.u{cp:04X}"
            pen = TTGlyphPen(font.getGlyphSet())
            pen.addComponent(base, (1, 0, 0, 1, (upm - hmtx[base][0]) // 2, 0))
            add(plain, pen.glyph(), upm)
            marked(name, base, upm)
            new[cp], wide[plain] = plain, name
        mark.update(wide)
        twins = same_as_latin(font, cmap, new)
        native = [g for c, g in cmap.items() if is_native(c) and c not in new]
        rules.own_script(fea, cmap, char, {n: clear[n] for n in char.values()}, native, twins)
        for cp in [*twins, 0x417, *(ord(c) for c in "։׃ː" + rules.BETWEEN + rules.ROUND if ord(c) in cmap)]:
            mark[cmap[cp]] = f"spoof.u{cp:04X}"
        spoof = {ord(c): new[ord(c)] for c in LATIN}
        letters = [g for c, g in cmap.items() if (c < 0x250 or 0x1E00 <= c < 0x1F00 or c in map(ord, rules.LATIN_EVIDENCE))
                   and unicodedata.category(chr(c))[0] == "L" and c not in new]
        rules.latin(fea, cmap, spoof, letters, wide)

    # Letters of every other script that this file draws.
    sc, extra = scripts(), []
    everything = {}
    for c in cmap:
        for s in sc.get(c, ()):
            if len(sc[c]) == 1 and unicodedata.category(chr(c))[0] in "LMN" or unicodedata.category(chr(c)) == "Cn" or 0x13430 <= c < 0x13460:
                everything.setdefault(s, []).append(c)
    seps = fea.cls([cmap[ord(c)] for c in rules.SEPARATORS if ord(c) in cmap] or [cmap[c] for c in (32, 160) if c in cmap] )
    local = local_forms(font)
    unmark = {}
    plain_signs = {g for c, g in cmap.items() if unicodedata.category(chr(c))[0] not in "LMN" or sc.get(c, set()) & {"Common", "Inherited", "Latin"}}
    for script, copies in rules.other_scripts().items():
        copies = [c for c in copies if c in cmap and c not in new]
        if not copies:
            continue
        forms = {g: f"spoof.u{c:04X}" for c in copies for g in [cmap[c], *local.get(cmap[c], ())]}
        mark.update(forms)
        extra.append(script)
        if script == "Lisu":
            copies = [c for c, a in confusables().items() if 0xA4D0 <= c <= 0xA4F7 and c in cmap and len(a) == 1 and a.isascii() and a.isalpha()]
            mark.update({cmap[c]: f"spoof.u{c:04X}" for c in [*copies, *(c for c in range(0xA4F8, 0xA4FE) if c in cmap)]})
            rules.lisu(fea, cmap, copies, [c for c in everything[script] if unicodedata.category(chr(c)) == "Lo"])
        else:
            # These run late, after letters took their joined shapes, so any letter of the donor font counts.
            donors = {g.split(".")[0] + "." for g in forms if "." in g}
            shapes = {g for g in glyf.glyphs if g.split(".")[0] + "." in donors and g not in plain_signs} | {cmap[c] for c in everything[script]}
            fea.lookup(script, rules.lonely(fea.cls(forms), fea.cls(shapes - set(forms)), fea.cls(shapes), seps))
            if script != "Arabic":  # its copies share glyphs, so there is no telling which one to go back to
                # Let a cleared copy clear the next, so the zeros of a long number do not run out of reach.
                back = {f"spoof.u{c:04X}": min(local.get(cmap[c], [cmap[c]])) for c in copies}
                unmark.update(back)
                fea.lookup(script, [f"sub {fea.cls(forms)} {gap} {fea.cls(back)}' lookup UNMARK;" for gap in ("", *((seps, f"{seps} {seps}") if seps else ()))])
    for plain, name in mark.items():
        if name not in glyf.glyphs:
            marked(name, plain)

    # Hidden characters. Each maps to a stand-in that a rule replaces, since
    # engines blank out these characters unless a rule has touched them.
    add("hidden.blank", TTGlyphPen(None).glyph(), 0)
    swaps, zwsp = {}, None
    from sources import CODES
    for cp, text in {**HIDDEN, **TAGS}.items():
        if main and cp in (0x180E, 0x17B4, 0x17B5) or cp >= 0x1D173 and cp in cmap and main:  # ordinary in Mongolian and music
            continue
        stand_in, visible = f"hidden.u{cp:04X}", f"hidden.u{cp:04X}.vis"
        marked(visible, char=text) if cp in TAGS else label(visible, text)
        pen = TTGlyphPen(font.getGlyphSet())
        pen.addComponent(visible, (1, 0, 0, 1, 0, 0))
        add(stand_in, pen.glyph(), hmtx[visible][0])
        new[cp] = stand_in
        zwsp = stand_in if cp == 0x200B else zwsp
        # Followed by a blank, the label survives in Firefox too for some characters.
        swaps[stand_in] = [visible] if cp in TAGS or 0x202A <= cp <= 0x202E or cp in (0x200B, 0xFEFF) else [visible, "hidden.blank"]
    label("hidden.u2065.vis", "HID")
    pen = TTGlyphPen(font.getGlyphSet())
    pen.addComponent("hidden.u2065.vis", (1, 0, 0, 1, 0, 0))
    add("hidden.u2065", pen.glyph(), hmtx["hidden.u2065.vis"][0])
    new.update({c: "hidden.u2065" for c in UNASSIGNED if c not in cmap})
    swaps["hidden.u2065"] = ["hidden.u2065.vis", "hidden.blank"]
    standalone, joiners, selectors = f"lookup SPACE {{ sub {zwsp} by {swaps[zwsp][0]}; }} SPACE;\n", {}, {}
    letters = [cmap[c] for c in cmap if c < 128 and chr(c).isalpha()]
    # What can stand beside a joiner that hides something. Cyrillic and Greek letters count marked or plain.
    own = {x for c, g in {**cmap, **new}.items() if 0x370 <= c < 0x530 and is_native(c) for x in (g, clear.get(g, g))}
    chars = lambda signs: [cmap[c] for c in cmap if c < 128 and (chr(c).isalnum() or chr(c) in signs)]
    sides = {"letters": [*letters, *own], "plain": chars(""), "word": [*chars(""), *own], "edge": [*chars(".-_@/"), *own]}
    for cp, text in JOINERS.items():
        if not letters or cp == 0x61C:
            continue
        j = cmap.get(cp)
        if not j:
            j = new[cp] = f"hidden.u{cp:04X}"
            add(j, TTGlyphPen(None).glyph(), 0)
        label(f"hidden.u{cp:04X}.vis", text)
        joiners[cp] = j
        standalone += f"lookup ADD_{j} {{ " + " ".join(f"sub {a} by {a} hidden.u{cp:04X}.vis;" for a in sorted(sides["edge"])) + f" }} ADD_{j};\n"
    if joiners:
        standalone += f"lookup NONJOINER {{ sub {joiners[0x200C]} by hidden.u200C.vis; }} NONJOINER;\n"
    for cp, text in SELECTORS.items():
        stand_in, visible = f"hidden.u{cp:04X}", f"hidden.u{cp:04X}.vis"
        label(visible, text)
        if cp in cmap:  # a script in this file uses it
            stand_in = cmap[cp]
        else:
            add(stand_in, TTGlyphPen(None).glyph(), 0)
            new[cp] = stand_in
        if cp < 0xFF00:
            selectors[stand_in] = visible
        else:  # these belong after Chinese characters, which are in another file
            swaps[stand_in] = [visible]
    # Arabic and Mongolian marks, which hide something when no such letter is beside them.
    lone, show = [], {}
    for home, marks in (("Arabic", {0x61C: "ALM"}), ("Mongolian", {c: t for c, t in SELECTORS.items() if 0x180B <= c <= 0x180F})):
        chars = []
        for cp, text in marks.items():
            visible = f"hidden.u{cp:04X}.vis"
            if visible not in glyf.glyphs:
                label(visible, text)
            g = new.get(cp) or cmap.get(cp)
            if not g:
                g = new[cp] = f"hidden.u{cp:04X}"
                add(g, TTGlyphPen(None).glyph(), 0)
            show[g] = visible
            chars.append(g)
        beside = [cmap[c] for c in everything.get(home, ()) if not 0x180B <= c <= 0x180F and c != 0x61C]
        if beside and home == "Arabic":
            beside += [cmap[c] for c in cmap if chr(c) in rules.SEPARATORS]
        lone.append((beside, chars))
    standalone += "lookup LONE { " + " ".join(f"sub {a} by {b};" for a, b in show.items()) + " } LONE;\n"
    if letters:
        standalone += "lookup SELECTOR { " + " ".join(f"sub {a} by {b} hidden.blank;" for a, b in selectors.items()) + " } SELECTOR;\n"
    else:
        selectors = {}
    # Windows blanks the first of these after the rules ran, and Safari the second. Both also blank the Korean ones or
    # shape them apart from Latin letters, so nothing helps there.
    hang = {g: swaps[g][0] for g in ("hidden.u034F", "hidden.u2065") if g in swaps} if letters else {}
    if hang:
        sides["near"] = [*(cmap[c] for c in cmap if 32 <= c < 127), *own]
        for g, visible in hang.items():
            for name, pair in (("AFTER", "{0} {1}"), ("BEFORE", "{1} {0}")):
                standalone += f"lookup {name}_{g} {{ " + " ".join(f"sub {a} by {pair.format(a, visible)};" for a in sorted(set(sides["near"]))) + f" }} {name}_{g};\n"
        standalone += "lookup EMPTY { " + " ".join(f"sub {g} by hidden.blank;" for g in hang) + " } EMPTY;\n"
    if clear:
        standalone += "lookup CLEAR { " + " ".join(f"sub {a} by {b};" for a, b in clear.items()) + " } CLEAR;\n"
    if unmark:
        standalone += "lookup UNMARK { " + " ".join(f"sub {a} by {b};" for a, b in unmark.items()) + " } UNMARK;\n"
    if mark:
        standalone += "lookup MARK { " + " ".join(f"sub {a} by {b};" for a, b in mark.items()) + " } MARK;\n"
    basic = [cmap[c] for c in cmap if 32 <= c < 127 and chr(c) not in "0123456789#*"]
    rules.hidden(fea, swaps, zwsp, joiners, selectors, basic, sides, glyf.glyphs, lone, hang)
    rules.late(fea, [g for g in glyf.glyphs if g.endswith(".vis")])
    fea.standalone = standalone

    tables = font["cmap"].tables
    if not any(t.format == 12 for t in tables):
        full = CmapSubtable.newSubtable(12)
        full.platformID, full.platEncID, full.language, full.cmap = 3, 10, 0, dict(cmap)
        tables.append(full)
    for t in tables:
        if t.isUnicode() and t.format != 14:
            t.cmap.update({c: g for c, g in new.items() if c < 0x10000 or t.format == 12})

    where = {}
    for s in extra:
        for t in tags_of(s):
            where.setdefault(t, []).append(s)

    def groups_for(script, lang):
        got = ["all", *(s for s in where.get(script, []) if s == "Lisu")]
        got += ["spaces inside" if lang in SPACELESS else "spaces"] if script in MARK_SCRIPTS else []
        got += ["own"] if script in OWN_SCRIPTS else []
        got += ["latin"] if script in ("DFLT", "latn") else []
        got += ["dotless"] if script == "latn" and lang in DOTLESS else []
        return got + (["Lisu"] if script == "DFLT" and "Lisu" in extra else [])

    def late_groups(script):
        """Rules that look past a syllable. Several engines run ccmp one syllable at a time."""
        return ["late", *(s for s in (extra if script == "DFLT" else where.get(script, [])) if s != "Lisu")]

    font.setGlyphOrder(list(glyf.glyphOrder))  # new names, so refresh the lookup by name
    prepend_gsub(font, fea, groups_for, late_groups)
    return f"{len(clear)} cleared in context, {len(mark)} marked in context, {len(swaps) + len(joiners) + len(selectors)} hidden"


def set_names(font, name, style, credit):
    """Give a modified font its own name, as the license requires."""
    ps, table = f"{name.replace(' ', '')}-{style}", font["name"]
    table.names = []
    for i, text in {0: credit, 1: name, 2: style, 3: f"{VERSION};{ps}", 4: f"{name} {style}".replace(" Regular", ""),
                    5: f"Version {VERSION}", 6: ps,
                    10: "Prototype modified from open-licensed fonts. Not endorsed by their authors.",
                    13: "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
                    14: "https://openfontlicense.org"}.items():
        table.setName(text, i, 3, 1, 0x409)
    font["head"].fontRevision = float(VERSION)
    return ps
