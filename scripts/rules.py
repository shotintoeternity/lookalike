"""The OpenType rules that decide when a lookalike shows its block.

Text engines shape each script on its own, so the font sees "а" in "pаypal" alone. A
Cyrillic, Greek, Armenian or Cherokee lookalike therefore starts out marked, and these
rules remove the block when they see real text of its own script around it.

Every rule runs forward. Windows (DirectWrite, Office) ignores reverse ones.
"""
from build import ROOT

# Letters that spoofs need and ordinary words seldom have. A few nearby letters
# that also pass for Latin (п, г, т...) are not enough to clear these.
RARE = set("ѕЅԁԛԚԝԜӏӀѵѴҽԌ")
WEAK = set("пгтьмнвиЬПГЗкКзчбцшτεβωπ")
EJECT = set("цчктхщфпгЦЧКТХЩФПГ")  # what really stands before a palochka
SEPARATORS = " \u00a0\u202f\u2009,;!?()[]{}«»„“”‚‘’\"'–—-…№%/.:*•·+=°|&՝՛՞՜0123456789\u0384\u0374\u02b9\u00b4\u2032"
HARD = " \u00a0\u202f\u2009,;!?)]}»“”’\"…–—։\u0384\u0374\u02b9\u00b4\u2032"  # ends a word
SOFT = ".:-'/"  # ends a word only if more follows, since "раура.com" has one too
# Short words that often open a sentence, where nothing before them can vouch for them.
OPENERS = """О А В К С У Но На Ну Со Во Нас Все Та То Не Он Як Ја Є І Ко Као Ту Су Кој Ова Ο Η Οι Το Τα Και Αν Να Τι Κι ΟΙ ΤΟ ΤΑ је кој кое коя και οι
Օ Ոչ Սա Ու ու Հո""".split()
# Short all-lookalike words that read as an English word or brand.
DENY = "ВВС ТОР НР Рау рау РАУ Сор сор СОР арр Арр АРР СЕО Сео сео АТТ ІВМ ІР ВМХ СОО АОС ΤΟΡ ΗΡ ΙΒΜ ΙΡ ΑΤΤ ΝΒΑ ΒΒΟ КІА ΚΙΑ ΗΒΟ Вох".split()
# Real words that also sit inside English ones ("tокеn", "lосаlhost", "НЕАR"), so they need a neighbor to vouch for them.
RISKY = "оса Оса осе Осе оке Оке ОРТ ΝΕΑ".split()
# Greek words cleared only before a space, because "Καιser" and "ΟΧΙCLEAN" have none.
SPACED = "και Και ΚΑΙ ναι Ναι ΟΧΙ".split()
# One-letter words that open a run after a Latin name, with a next word that shows they are not its last letter.
AFTER_NAME = {"к": ["сожа", "счас"], "с": ["уваж", "любо"], "у": ["кото"]}
ROUND = "өѳ\u1c82"  # pass for o, and are never a word alone
LATIN_EVIDENCE = "ɛɔʊʋŋɖɣƴɓɗɲƲƐƆŊƖ" "ˈˌːʃʒəɪθðɹæʁʔɾʰʌɒɐɨʉɯβχʎɕʑʂʐɳɽɭɻⁿʲʷˠ"
BETWEEN = "╱⟋⁃˗\u037e\U0001fbd6\U0001fbd7\U0001fbdc\U0001cefc"  # marked only between two ASCII letters
TURKIC = "ğĞşŞİəƏ"


def words():
    lines = (ROOT / "scripts/words.txt").read_text("utf-8").splitlines()
    out = {w for line in lines if not line.startswith("#") for w in line.split()}
    return out | {w.capitalize() for w in out if w.islower()}


def other_scripts():
    """Script -> the characters of it that copy an ASCII shape."""
    out = {}
    for line in (ROOT / "scripts/other_scripts.txt").read_text("utf-8").splitlines():
        if not line.startswith("#"):
            cp, _, _, script = line.split()
            out.setdefault(script, []).append(int(cp, 16))
    return out


class Fea:
    """Collects lookups in groups; each group goes to the scripts that need it."""

    def __init__(self):
        self.classes, self.defs, self.groups = {}, [], {}

    def cls(self, glyphs):
        key = tuple(sorted(set(glyphs)))
        if not key:
            return None
        if key not in self.classes:
            self.classes[key] = f"@k{len(self.classes)}"
            self.defs.append(f"{self.classes[key]} = [{' '.join(key)}];")
        return self.classes[key]

    def lookup(self, group, rules, marks=True):
        rules = [r for r in rules if r]
        if rules:  # always written out, or a lookup would inherit the flag of the one before it
            flag = "lookupflag IgnoreMarks;\n  " if marks else "lookupflag 0;\n  "
            self.groups.setdefault(group, []).append(flag + "\n  ".join(rules))

    def text(self, standalone):
        """One throwaway feature per group, so the caller can find its lookups."""
        self.tags, out, n = {}, ["languagesystem DFLT dflt;", *self.defs, standalone], 0
        for i, (group, looks) in enumerate(self.groups.items()):
            tag = f"z{i:03d}"
            self.tags[tag] = group
            body = ""
            for rules in looks:
                body += f" lookup L{n} {{\n  {rules}\n }} L{n};\n"
                n += 1
            out.append(f"feature {tag} {{\n{body}}} {tag};")
        return "\n".join(out)


def own_script(fea, cmap, char, pairs, native, same_as_latin):
    """Cyrillic, Greek, Armenian and Cherokee. char: codepoint -> marked glyph."""
    by = {chr(c): g for c, g in char.items()}
    g = lambda s: [cmap[ord(c)] for c in s if ord(c) in cmap]
    weak = set(g(WEAK))
    N = fea.cls(native)
    STRONG = fea.cls([x for x in native if x not in weak])
    LET = fea.cls([*native, *pairs, *pairs.values()])
    OK = fea.cls([*native, *pairs.values()])
    C = fea.cls([x for c, x in by.items() if c not in RARE])
    R = fea.cls([x for c, x in by.items() if c in RARE])
    S, H, SO, DIG = fea.cls(g(SEPARATORS)), fea.cls(g(HARD)), fea.cls(g(SOFT)), fea.cls(g("0123456789"))
    MORE = fea.cls([*native, *pairs.values(), *g("0123456789")])
    ends = [H, f"{SO} {H}", f"{SO} {MORE}"]
    rep = lambda x, n: " ".join([x] * n)
    hit = lambda x: f"{x}' lookup CLEAR"
    # A letter as it stands in the text, marked or not.
    either = lambda s: fea.cls([x for c in s for x in ((by[c], pairs[by[c]]) if c in by else (cmap.get(ord(c)),)) if x])
    spelled = lambda s: " ".join(either(c) for c in s)
    CAPS = fea.cls([x for c, x in by.items() if c.isupper() and c not in RARE])
    word = lambda w: " ".join(hit(by[c]) for c in w)
    quoted = lambda w: " ".join(f"{by[c]}'" for c in w)
    usable = lambda ws: sorted({w for w in ws if all(c in by and c not in RARE for c in w)}, key=lambda w: (-len(w), w))

    # A native letter in the same word.
    near = lambda who, ev, reach: [f"sub {ev} {rep(LET, k)} {hit(who)};" for k in range(reach)] \
        + [f"sub {hit(who)} {rep(LET, k)} {ev};" for k in range(reach)]
    fea.lookup("own", near(C, N, 14))
    extra = []
    palochka = fea.cls([by[c] for c in "ӏӀ" if c in by])
    if palochka:
        extra.append(f"sub {fea.cls(g(EJECT) + [by[c] for c in EJECT if c in by])} {hit(palochka)};")
    dze = fea.cls([by[c] for c in "ѕЅ" if c in by])
    if dze:  # Macedonian ѕвер, ѕид
        extra.append(f"sub {hit(dze)} {fea.cls(g('виВИдД'))};")
        extra += [f"sub {hit(dze)} {spelled('униц')};", f"sub {hit(dze)} {spelled('евг')};", f"sub {spelled('на')} {hit(dze)} {spelled('р')};"]
    fea.lookup("own", near(R, STRONG, 9) + extra)

    # Known words, wherever they stand. One lookup per length packs into one small table; mixed lengths would not.
    listed = usable(words())
    alone_ = f"ignore sub {LET} {C}';"
    for n in sorted({len(w) for w in listed}):
        fea.lookup("own", [alone_, f"ignore sub {C}' {rep(C, n - 1)} {LET};", "subtable;"] + [f"sub {word(w)};" for w in listed if len(w) == n])
    fea.lookup("own", [alone_] + [r for w in usable(RISKY) for r in (
        f"ignore sub {quoted(w)} {LET};", *(f"sub {OK} {rep(S, s)} {word(w)};" for s in (1, 2, 3)), *(f"sub {word(w)} {rep(S, s)} {OK};" for s in (1, 2)))])
    spaced = usable(SPACED)
    if spaced:
        fea.lookup("own", [alone_] + [f"sub {word(w)} {cmap[32]};" for w in spaced] + [f"sub {cmap[32]} {word('και')} {H};"])
    if "х" in by:  # sizes and decades: 10х15, 20 х 30, 1990-х, but not 0х1234
        x, zero, minus = hit(by["х"]), cmap[48], cmap[45]
        fea.lookup("own", [f"sub {fea.cls(g('123456789'))} {x} {DIG};", f"sub {DIG} {zero} {x} {DIG};", f"sub {DIG} {cmap[32]} {x} {cmap[32]} {DIG};", f"sub {DIG} {minus} {x};"])

    # Short words beside a word already known to be native.
    deny = [f"ignore sub {by[c]}' {cmap[50]};" for c in "оО" if c in by] + [f"ignore sub {quoted(w)};" for w in usable(DENY)]  # "о2" is a brand
    after = [alone_, *deny] + [
        f"sub {OK} {rep(S, s)} {rep(hit(C), n)} {e};" for s in range(1, 13) for n in (1, 2, 3) for e in [*ends, DIG]]
    opening = usable(OPENERS)
    one = fea.cls([by[w] for w in opening if len(w) == 1])
    openers = [f"sub {word(w)} {H} {rep(S, s)} {OK};" for w in opening if len(w) > 1 for s in range(8)]
    openers += [f"sub {hit(one)} {H} {rep(S, s)} {OK};" for s in range(13)] if one else []
    # Initials: "А. П. Чехов", "М.А.Булгаков", "Β΄ Παγκόσμιος".
    DOT = fea.cls(g(SOFT + "\u0384\u0374\u02b9\u00b4\u2032"))
    openers += [f"sub {hit(CAPS)} {DOT} {rep(S, s)} {OK};" for s in range(4)]
    openers += [f"sub {hit(CAPS)} {SO} {rep(S, s)} {CAPS} {SO} {rep(S, t)} {OK};" for s in range(2) for t in range(2)]
    openers += [f"sub {hit(by[a])} {cmap[32]} {spelled(n)};" for a, nexts in AFTER_NAME.items() if a in by for n in nexts]
    before = [alone_, *deny, *openers] + [
        f"sub {S} {rep(hit(C), n)} {e} {rep(S, s)} {OK};" for n in (1, 2, 3) for e in [*ends[:2], SO, DIG] for s in range(3)]
    before += [f"sub {S} {hit(C)} {H} {rep(S, s)} {OK};" for s in range(3, 8)]  # "с 1995 года"
    fea.lookup("own", after)
    for _ in range(3):  # a chain of short words clears from its end
        fea.lookup("own", before)
    fea.lookup("own", after)
    fea.lookup("own", endings(cmap, by, hit, either, OK, DIG))

    # Letters drawn exactly like an accented Latin one: marked only when alone.
    X = fea.cls([cmap[c] for c in same_as_latin])
    if X:
        fea.lookup("own", alone(X, LET, S))
    O = fea.cls(g(ROUND))
    if O:
        fea.lookup("own", [f"ignore sub {S} {O}';"] + alone(O, LET, S))
    ze = g("З")
    if ze:
        fea.lookup("own", [f"sub {DIG} {ze[0]}' lookup MARK;", f"sub {ze[0]}' lookup MARK {DIG};"])


def endings(cmap, by, hit, either, ok, digit):
    """Abbreviations and initials that end a paragraph, with nothing after them to vouch."""
    dot, sp = cmap[46], f"[{cmap[32]} {cmap[160]}]"
    out, has = [], lambda c: c in by
    if has("С"):  # 15 °С
        out.append(f"sub {cmap[0xB0]} {hit(by['С'])};")
    out += [f"sub {digit} {sp} {hit(by[c])} {dot};" for c in "рգ" if has(c)]  # 200 р.
    if has("с"):  # м/с
        out.append(f"sub {either('мкц')} {cmap[47]} {hit(by['с'])};")
    if has("е"):  # н. е.
        out += [f"sub {either('нд')} {dot} {gap} {hit(by['е'])} {dot};" for gap in ("", sp)]
    if has("Χ"):  # π.Χ.
        out.append(f"sub {either('πμ')} {dot} {hit(by['Χ'])};")
    # Иванов А. С. and Α.Ε. Without Х and Χ, which would clear a fake x.com.
    caps = "[%s]" % " ".join(sorted(g for c, g in by.items() if c.isupper() and c not in RARE and c not in "ХΧ"))
    plain = either([chr(c) for c in cmap if 0x370 <= c < 0x590 and chr(c).isupper()])
    out += [f"sub {ok} {sp} {hit(caps)} {dot}' {hit(caps)} {dot};"]
    return out + [f"sub {plain} {dot} {gap} {hit(caps)} {dot};" for gap in ("", sp)]


def alone(x, letters, separators):
    gaps = [" ".join([separators] * n) for n in range(4 if separators else 1)]
    return [f"ignore sub {letters} {s} {x}';" for s in gaps] + [f"ignore sub {x}' {s} {letters};" for s in gaps] + [f"sub {x}' lookup MARK;"]


def lonely(x, real, letters, separators):
    """Mark a copy unless a letter that is no copy stands near: two copies must not vouch for each other."""
    any_ = f"[{letters} {separators}]" if separators else letters
    near = [" ".join([any_] * n) for n in range(8)]
    return [f"ignore sub {real} {s} {x}';" for s in near] + [f"ignore sub {x}' {s} {real};" for s in near] + [f"sub {x}' lookup MARK;"]


def lisu(fea, cmap, copies, every):
    """Every Lisu letter is a Latin shape, so real Lisu shows by its turned letters, tones or a second word."""
    g = lambda cps: fea.cls([cmap[c] for c in cps if c in cmap])
    turned = g([c for c in every if c not in copies] + list(range(0xA4F8, 0xA4FE)))
    X, L, S = g(copies), g(every), g(map(ord, SEPARATORS))
    rep = lambda n: " ".join([L] * n)
    rules = []
    for k in range(9):
        rules += [f"ignore sub {turned} {rep(k)} {X}';", f"ignore sub {X}' {rep(k)} {turned};",
                  f"ignore sub {L} {S} {rep(k)} {X}';", f"ignore sub {X}' {rep(k)} {S} {L};"]
    fea.lookup("Lisu", rules + [f"sub {X}' lookup MARK;"])
    tone = g(range(0xA4F8, 0xA4FE))  # one or two follow a letter; anywhere else they pass for full stops and colons
    fea.lookup("Lisu", [f"ignore sub {L} {tone}';", f"ignore sub {L} {tone} {tone}';", f"sub {tone}' lookup MARK;"], marks=False)


def latin(fea, cmap, spoof, letters, wide):
    """spoof: codepoint -> marked glyph, for Latin letters that some languages really use."""
    g = lambda s: [cmap[ord(c)] for c in s if ord(c) in cmap]
    ALL = fea.cls([*letters, *(spoof[ord(c)] for c in "ıɑɡɩƖ"), *g("ıɑɡɩ")])
    dotless = spoof[ord("ı")]
    T, E = fea.cls(g(TURKIC)), fea.cls(g(LATIN_EVIDENCE.replace("Ɩ", "")))
    rep = lambda x, n: " ".join([x] * n)
    hit = lambda x: f"{x}' lookup CLEAR"
    fea.lookup("dotless", [f"sub {hit(dotless)};"])  # pages declared as Turkish and its relatives
    NEAR = fea.cls([*letters, *g(" ,.'’-"), dotless, cmap[ord("ı")]])
    fea.lookup("latin", [r for k in range(24) for r in (f"sub {T} {rep(NEAR, k)} {hit(dotless)};", f"sub {hit(dotless)} {rep(NEAR, k)} {T};")])
    # Dene languages of Canada write i without its dot, and put a hook below or a tone above.
    fea.lookup("latin", [f"sub {hit(dotless)} {fea.cls(g(chr(0x328) + chr(0x301) + chr(0x300)))};"], marks=False)
    I = fea.cls(spoof[ord(c)] for c in "ɩƖ")
    # African and phonetic letters: another such letter in this word or the next.
    A, iota = fea.cls(spoof[ord(c)] for c in "ɑɡɩƖ"), fea.cls([spoof[ord("ɩ")], cmap[ord("ɩ")]])
    TILDE = fea.cls(g(LATIN_EVIDENCE.replace("Ɩ", "") + "ãẽĩõũÃẼĨÕŨ"))
    ANY = fea.cls([*letters, *g(" ̃'’-,.:"), *(spoof[ord(c)] for c in "ɑɡɩƖ"), *g("ɑɡɩ")])
    fea.lookup("latin", [r for k in range(10) for r in (f"sub {E} {rep(ANY, k)} {hit(A)};", f"sub {hit(A)} {rep(ANY, k)} {E};")]
               + [r for k in range(18) for r in (f"sub {TILDE} {rep(ANY, k)} {hit(I)};", f"sub {hit(I)} {rep(ANY, k)} {TILDE};")]
               + [f"sub {iota} {hit(spoof[ord('ɩ')])};", f"sub {hit(spoof[ord('ɩ')])} {iota};"])
    AZ = fea.cls(cmap[c] for c in range(65, 123) if chr(c).isalpha())
    fea.lookup("latin", [f"sub {AZ} {fea.cls(g(BETWEEN))}' lookup MARK {AZ};"], marks=False)
    click, ratio, sp = spoof[ord("ǃ")], spoof[0x2236], cmap[32]
    fea.lookup("latin", [f"ignore sub {ALL} {click}';", f"sub {hit(click)} {ALL};"])
    fea.lookup("latin", [f"sub {sp} {hit(ratio)} {sp};"], marks=False)
    # Fullwidth letters touching ordinary ones, or a dot or @ before them.
    P, M = fea.cls(wide), fea.cls(wide.values())
    AN, DOT = fea.cls(cmap[c] for c in range(33, 127) if chr(c).isalnum()), fea.cls(g(".@"))
    fea.lookup("latin", [f"sub {fea.cls([*wide.values(), *(cmap[c] for c in range(33, 127) if chr(c).isalnum())])} {P}' lookup MARK;"]
               + [f"sub {P}' lookup MARK {rep(P, k)} {e};" for k in range(12) for e in (AN, f"{DOT} {AN}")])
    # A colon or dash of another script in front of a slash: "https։//".
    odd = fea.cls(g("։׃ː"))
    if odd:
        fea.lookup("all", [f"sub {odd}' lookup MARK {cmap[47]};"], marks=False)


def late(fea, shown):
    """Some engines forget, partway through, that a label replaced a hidden character, and blank it.
    Replacing it with itself at the end reminds them."""
    fea.lookup("late", [f"sub {g} by {g};" for g in sorted(shown)], marks=False)


def hidden(fea, swaps, zwsp, joiners, selectors, basic, sides, every, lone, hang):
    """Labels. swaps: stand-in -> [glyphs shown]. Engines drop these characters unless a rule replaces them."""
    # Where a letter is beside it, the label hangs on the letter, because Safari blanks some characters even after a rule
    # replaced them. The letter before gets it, or else the letter after.
    if hang:
        NEAR = fea.cls(sides["near"])
        fea.lookup("all", [f"sub {NEAR}' lookup AFTER_{g} {g};" for g in hang], marks=False)
        fea.lookup("all", [f"sub {v} {g}' lookup EMPTY;" for g, v in hang.items()], marks=False)
        fea.lookup("all", [f"sub {g} {NEAR}' lookup BEFORE_{g};" for g in hang], marks=False)
        fea.lookup("all", [f"sub {g}' lookup EMPTY {v};" for g, v in hang.items()], marks=False)
    fea.lookup("all", [f"sub {a} by {' '.join(b)};" for a, b in swaps.items() if a != zwsp], marks=False)
    if zwsp in swaps:  # Thai, Khmer and others use this one to show where words end
        fea.lookup("spaces", [f"sub {zwsp} by {' '.join(swaps[zwsp])};"], marks=False)
        # In a page declared as one of those languages it may also end a Latin word.
        fea.lookup("spaces inside", [f"sub {zwsp}' lookup SPACE {fea.cls(every)};"], marks=False)
    # Joiners belong in Persian, Indic and emoji text; beside plain letters and digits they hide something.
    # The label hangs on the letter before, because some apps never pass the joiner on. Direction marks
    # are ordinary beside punctuation, as in dates, so only letters and digits count for those.
    if joiners:
        WORD, EDGE, PLAIN = (fea.cls(sides[k]) for k in ("word", "edge", "plain"))
        fea.lookup("all", [r for c, j in joiners.items() for r in (
            [f"sub {WORD}' lookup ADD_{j} {j} {EDGE};", f"sub {EDGE}' lookup ADD_{j} {j} {WORD};"] if c in (0x200C, 0x200D)
            else [f"sub {PLAIN}' lookup ADD_{j} {j} {PLAIN};"])], marks=False)
        # Chrome starts a new run at a non-joiner, so nothing stands before it.
        z = joiners[0x200C]
        fea.lookup("all", [f"ignore sub hidden.u200C.vis {z}';", f"sub {z}' lookup NONJOINER {fea.cls(sides['letters'])};"], marks=False)
    # Variation selectors pick a letter's form after Chinese, Mongolian or emoji. After ASCII, or
    # one after another, they carry hidden data.
    if selectors:
        SEL, SEEN = fea.cls(selectors), fea.cls([*selectors.values(), "hidden.blank"])
        fea.lookup("all", [f"sub [{fea.cls(basic)} {SEEN}] {SEL}' lookup SELECTOR;", f"sub {SEL}' lookup SELECTOR {SEL};"], marks=False)
    # Marks that belong to Arabic or Mongolian, with none of that script beside them.
    for home, chars in lone:
        near, X = fea.cls(home), fea.cls(chars)
        fea.lookup("all", ([f"ignore sub {near} {X}';", f"ignore sub {X}' {near};"] if near else []) + [f"sub {X}' lookup LONE;"], marks=False)
