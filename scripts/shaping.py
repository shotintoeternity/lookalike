"""Split text the way Chrome does, then shape each piece with HarfBuzz."""
import functools, re, unicodedata
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from sources import CODES, rows


@functools.cache
def primary():
    return {c: s for r, s in rows("Scripts.txt") for c in r}
@functools.cache
def exts():
    al = {v: k for k, v in CODES.items()}
    return {c: [al[x] for x in s.split()] for r, s in rows("ScriptExtensions.txt") for c in r}
UNASSIGNED = {0x2065, *range(0xFFF0, 0xFFF9), 0xE0000, *range(0xE0002, 0xE0020), *range(0xE0080, 0xE0100), *range(0xE01F0, 0xE1000)}
PAIR = {"(": ")", "[": "]", "{": "}", "\u2045": "\u2046", "\u207d": "\u207e", "\u2329": "\u232a", "\u27e8": "\u27e9", "\u2768":"\u2769","\u2772":"\u2773",
        "\u3008": "\u3009", "\u300a": "\u300b", "\u300c": "\u300d", "\u3010": "\u3011", "\uff08": "\uff09"}  # BidiBrackets subset; quotes and guillemets are NOT brackets there
CLOSE = {v: k for k, v in PAIR.items()}
def scr(cp):
    """Blink IcuScriptData::GetScripts: list, first = priority."""
    p = primary().get(cp, "Common"); e = list(exts().get(cp, [p]))
    if "Hiragana" in e or "Katakana" in e:
        e = ["Hiragana" if x == "Katakana" else x for x in e]
    p = "Hiragana" if p == "Katakana" else p
    if e == [p]: return e
    if p not in ("Common", "Inherited"):
        return [p] + [x for x in e if x != p]
    if p == "Common":
        if len(e) == 1: return ["Common"] + e
        return sorted(e, key=lambda x: (x == "Latin", x))      # enum order approximated by name
    return ["Inherited"] + sorted(e, key=lambda x: (x == "Latin", x))
def itemize(text):
    """Port of Blink's ScriptRunIterator. Returns [(run text, script name)]."""
    sets = [scr(ord(c)) for c in text]
    # Inherited with extensions: hand them to a preceding Common base, else plain Inherited
    for i, s in enumerate(sets):
        if s[0] == "Inherited" and len(s) > 1:
            if i and sets[i-1][0] == "Common": sets[i-1] = s[1:]
            sets[i] = ["Inherited"]
    out, cur, pref, start = [], ["Common"], "Common", 0
    stack, fix = [], 0
    weak = lambda s: s[0] in ("Common", "Inherited")
    for i, ch in enumerate(text):
        nxt = sets[i]
        if ch in PAIR: stack.append([ch, "Common"]); fix += 1
        elif ch in CLOSE:
            for j in range(len(stack) - 1, -1, -1):
                if stack[j][0] == CLOSE[ch]:
                    if stack[j][1] != "Common": nxt = [stack[j][1]]
                    popped = len(stack) - 1 - j; del stack[j+1:] ; fix = max(0, fix - popped); break
        ok = True
        if weak(nxt):
            if len(nxt) == 2 and weak(cur) and pref == "Common": pref = nxt[1]
        elif weak(cur): cur = list(nxt)
        else:
            both = [x for x in cur if x in nxt]
            if both: cur = both
            else: ok = False
        if not ok:
            res = pref if cur[0] == "Common" else cur[0]
            out.append((text[start:i], res)); start = i
            n = fix
            k = len(stack) - (1 if ch in PAIR else 0)
            for b in stack[max(0, len(stack)-n):k]: b[1] = res
            fix = 1 if ch in PAIR else 0
            cur = list(nxt)
    if text: out.append((text[start:], pref if cur[0] == "Common" else cur[0]))
    return out

def pieces(text):
    """Script runs, cut again where Chrome does: before a zero-width non-joiner, and around a
    right-to-left mark that stands among left-to-right letters."""
    out = []
    for run, script in itemize(text):
        for part in re.split("(?=\u200c)", run):
            here = [part]
            if not any(unicodedata.bidirectional(c) in ("R", "AL") for c in part if c not in "\u200f\u061c"):
                here = re.split("([\u200f\u061c]+)", part)
            out += [(p, script) for p in here if p]
    return out


class Font:
    def __init__(self, path):
        self.path = str(path)
        self.tt = TTFont(self.path, lazy=True)
        self.order, self.cmap = self.tt.getGlyphOrder(), self.tt.getBestCmap()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(self.path)))

    def names(self, text, lang="en", split=True):
        """[(glyph name, index of its character)]"""
        out, off = [], 0
        for run, script in pieces(text) if split else [(text, "Common")]:
            buf = hb.Buffer()
            buf.add_str(run)
            buf.guess_segment_properties()
            if script not in ("Common", "Inherited"):
                buf.script = CODES[script]
            elif split:
                buf.script = "Zyyy"
            buf.language = lang
            hb.shape(self.hb, buf)
            out += [(self.order[i.codepoint], i.cluster + off) for i in buf.glyph_infos]
            off += len(run)
        return out

    def shown(self, text, lang="en"):
        """Indexes of characters drawn with a block or a label."""
        out = set()
        for g, c in self.names(text, lang):
            if g.startswith("spoof."):
                out.add(c)
            elif g.endswith(".vis"):  # a label can hang on the letter before its character
                cp = int(g[8:-4], 16)
                mine = UNASSIGNED if cp == 0x2065 else {cp}  # these share one label
                out.add(next((i for i in range(c, len(text)) if ord(text[i]) in mine), c))
        return out
