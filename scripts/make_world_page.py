"""Write dist/languages.html: one offline page showing both families in every everyday script."""
import base64, html, io, json, unicodedata
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from build import ROOT
from build_text import VERSION, page_notice
from build_web import wanted
from sources import EVERYDAY, scripts

# Names of languages in their own writing, where known. Others show letters.
OWN = {"Latin": "Tiếng Việt, Türkçe, Français", "Greek": "Ελληνικά", "Cyrillic": "Русский, Українська", "Armenian": "Հայերեն", "Hebrew": "עברית",
 "Arabic": "العربية، فارسی، اردو", "Devanagari": "हिन्दी, मराठी, नेपाली", "Bengali": "বাংলা", "Gurmukhi": "ਪੰਜਾਬੀ", "Gujarati": "ગુજરાતી", "Oriya": "ଓଡ଼ିଆ",
 "Tamil": "தமிழ்", "Telugu": "తెలుగు", "Kannada": "ಕನ್ನಡ", "Malayalam": "മലയാളം", "Sinhala": "සිංහල", "Thai": "ภาษาไทย", "Lao": "ພາສາລາວ", "Tibetan": "བོད་སྐད་",
 "Myanmar": "မြန်မာဘာသာ", "Georgian": "ქართული", "Ethiopic": "አማርኛ, ትግርኛ", "Khmer": "ភាសាខ្មែរ", "Thaana": "ދިވެހި", "Cherokee": "ᏣᎳᎩ", "Han": "中文, 漢語", "Hiragana": "ひらがな",
 "Katakana": "カタカナ", "Hangul": "한국어", "Bopomofo": "ㄅㄆㄇㄈ", "Canadian_Aboriginal": "ᐃᓄᒃᑎᑐᑦ", "Tifinagh": "ⵜⴰⵎⴰⵣⵉⵖⵜ", "Nko": "ߒߞߏ", "Adlam": "𞤆𞤵𞤤𞤢𞤪", "Yi": "ꆈꌠꉙ",
 "Ol_Chiki": "ᱥᱟᱱᱛᱟᱲᱤ", "Syriac": "ܣܘܪܝܝܐ", "Vai": "ꕙꔤ", "Javanese": "ꦧꦱꦗꦮ", "Balinese": "ᬩᬲᬩᬮᬶ"}
SAMPLES = [
    ("Cyrillic a inside an English word", "p\u0430ypal.com"), ("Whole word in Cyrillic", "\u0430\u0440\u0440\u04cf\u0435.com"),
    ("Greek o", "micros\u03bfft.com"), ("Armenian o", "g\u0585ogle.com"), ("Cherokee letters", "\u13aa\u13e2\u13e2LE"),
    ("Capital I for l", "paypaI.com"), ("Zero-width space", "ad\u200bmin"), ("Text reversal", "invoice_\u202efdp.exe"),
    ("Hidden letters", "Hi" + "".join(chr(0xE0000 + ord(c)) for c in "secret")), ("Hidden joiner", "pay\u200dpal"), ("Hidden data after a letter", "ok\ufe01\ufe05\ufe0b"), ("Fake name in a Russian sentence", "Войти в \u0430\u0440\u0440\u04cf\u0435 сегодня"),
    ("Fullwidth mixed in", "pay\uff50\uff41\uff4c"),
    ("Real Vietnamese, no marks", "Tọa độ, gọi, mọi người"), ("Real Russian, no marks", "Привет, как дела с работой?"), ("Real Greek, no marks", "Καλημέρα, το σπίτι και η πόρτα"), ("Real Armenian, no marks", "Բարեւ ձեզ"),
    ("Real Persian, no marks", "می\u200cخواهم"),
]

def letters(s):
    sc = scripts()
    have = [c for c in sorted(sc) if sc[c] == {s} and unicodedata.category(chr(c)) in ("Lo", "Lu")]
    return "".join(map(chr, have[:9]))

def part(name, cps):
    f = TTFont(ROOT / "dist" / name)
    o = Options(); o.layout_features, o.hinting, o.notdef_outline = ["*"], False, True
    s = Subsetter(o); s.populate(unicodes=cps); s.subset(f); f.flavor = "woff2"
    b = io.BytesIO(); f.save(b)
    return base64.b64encode(b.getvalue()).decode()

def main():
    from concurrent.futures import ProcessPoolExecutor
    sc = scripts()
    rows = [(s.replace("_", " "), OWN.get(s) or letters(s)) for s in sorted(EVERYDAY - {"Common", "Inherited"})]
    text = {ord(c) for _, t in rows + SAMPLES for c in t}
    # The paste box needs whole alphabets, not just the samples, or real text gets marked.
    main_cps = text | wanted() | {0x25CC}
    jobs = [(f"Lookalike{f}-{w}.ttf", main_cps) for f in ("Sans", "Serif") for w in ("Regular", "Bold")] + [(f"Lookalike{f}CJK-{w}.otf", text) for f in ("Sans", "Serif") for w in ("Regular", "Bold")]
    with ProcessPoolExecutor(4) as pool:
        data = list(pool.map(part, *zip(*jobs)))
    faces = "".join(f"@font-face{{font-family:'{n.split('-')[0]}';font-weight:{700 if 'Bold' in n else 400};src:url(data:font/woff2;base64,{d}) format('woff2')}}\n" for (n, _), d in zip(jobs, data))
    e = html.escape
    langs = "".join(f"<tr><th scope=row>{e(s)}</th><td class='s sans'><bdi>{e(t)}</bdi></td><td class='s serif'><bdi>{e(t)}</bdi></td></tr>\n" for s, t in rows)
    marks = "".join(f"<tr><th scope=row>{e(s)}</th><td class='s arial'><bdi>{e(t)}</bdi></td><td class='s sans'><bdi>{e(t)}</bdi></td><td class='s serif'><bdi>{e(t)}</bdi></td></tr>\n" for s, t in SAMPLES)
    c = json.load(open(ROOT / "dist/coverage.json", encoding="utf-8")); n = c["visible"]
    cov = "".join(f"<tr><th scope=row>{k}</th><td>{v:,}</td><td>{100 * v / n:.1f}%</td></tr>" for k, v in
                  [("Drawn now", c["covered"]), ("Emoji, left to the device", c["emoji_left_to_device"]), ("Missing, Chinese", c["missing_han"]), ("Missing, everything else", c["missing"] - c["missing_han"])])
    (ROOT / "dist/languages.html").write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Lookalike Sans and Serif {VERSION}</title><style>
{faces}
:root{{--s:21px}} body{{margin:0;padding:28px 16px;background:#fff;color:#16191c;font:15px/1.5 Arial,sans-serif}} main{{max-width:1080px;margin:auto}}
h1{{font-size:25px;margin:0 0 4px}} h2{{font-size:19px;margin:36px 0 8px}} p{{margin:0 0 14px;max-width:70ch}} .scroll{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%}} table.n{{width:auto}} th,td{{text-align:left;padding:8px 18px 8px 0;border-bottom:1px solid #d5dade}} tbody th{{font-weight:400;color:#4a5259}}
.s{{font-size:var(--s);line-height:1.7}} .arial{{font-family:Arial,sans-serif}} .sans{{font-family:LookalikeSans,LookalikeSansCJK}} .serif{{font-family:LookalikeSerif,LookalikeSerifCJK}}
body.bold .s{{font-weight:700}} .c{{display:flex;gap:24px;flex-wrap:wrap;margin:14px 0}} .c label{{display:flex;gap:8px;align-items:center}}
textarea{{box-sizing:border-box;width:100%;min-height:76px;padding:10px;margin:0 0 8px;border:1px solid #7a848c}}
</style></head><body><main>
<h1>Lookalike Sans and Lookalike Serif {VERSION}</h1>
<p>A solid block means the letter is not the one it looks like. A small box shows a hidden character. Text without either is not proof that it is safe.</p>
<div class="c"><label>Size <input id="size" type="range" min="12" max="40" value="21"></label><label><input id="bold" type="checkbox"> Bold</label></div>
<h2>Lookalikes</h2><div class="scroll"><table><thead><tr><th>Sample</th><th>Arial</th><th>Lookalike Sans</th><th>Lookalike Serif</th></tr></thead><tbody>{marks}</tbody></table></div>
<h2><label for="a">Paste your own text</label></h2>
<textarea id="a" class="s sans" spellcheck="false">p\u0430ypal.com vs paypal.com</textarea><textarea id="b" class="s serif" spellcheck="false" aria-label="Same text in Lookalike Serif">p\u0430ypal.com vs paypal.com</textarea>
<p>This page carries Latin, Greek, Cyrillic, Armenian and Cherokee for pasting. Install the fonts to try the rest.</p>
<h2>Everyday writing systems</h2><div class="scroll"><table><thead><tr><th>Writing system</th><th>Lookalike Sans</th><th>Lookalike Serif</th></tr></thead><tbody>{langs}</tbody></table></div>
<h2>Progress toward every character</h2><table class="n"><thead><tr><th>Unicode 18</th><th>Characters</th><th>Share</th></tr></thead><tbody>{cov}</tbody></table>
</main><script>
const $=i=>document.getElementById(i),a=$('a'),b=$('b');
$('size').oninput=e=>document.documentElement.style.setProperty('--s',e.target.value+'px');
$('bold').onchange=e=>document.body.classList.toggle('bold',e.target.checked);
a.oninput=()=>b.value=a.value;b.oninput=()=>a.value=b.value;
</script></body></html>""" + page_notice("Sans-Serif", "CJK"), "utf-8")

if __name__ == "__main__":
    main()
