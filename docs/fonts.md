# Lookalike fonts (prototype 0.7)

A serif and a sans-serif family laid out like Times New Roman and Arial.

- A letter that passes for another letter is cut out of a solid block.
- A hidden character shows as a small box with its name in it.
- A Chinese sign or rare character that passes for a common one is cut out of a block too, such as the radical ⼈ for 人.
- Text without either is not proof that it is safe.

The goal is every character in Unicode. The two families draw 170,067 of the 172,377 characters
that have a shape (98.7%). Most of the rest is emoji. `coverage.md` has the details and `missing.txt` lists what is left besides emoji.

## Files

| Files | Contents |
|---|---|
| `LookalikeSans`, `LookalikeSerif` | Everyday writing systems and symbols, with the marks |
| `...CJK` | Chinese, Japanese and Korean |
| `...CJK2`, `CJK3` | Rare Chinese characters, and the signs that copy common ones |
| `...CJK4` | Seal script, the ancient form of Chinese writing (new in Unicode 18) |
| `...Plus`, `Plus2` to `Plus7` | Other and historical scripts. `Plus7` has all the Egyptian hieroglyphs |
| `web/` | Small files for websites, with `lookalike.css` |
| `check.html` | Paste text and see what is odd about it. Works offline |
| `languages.html` | Samples of every everyday writing system. Works offline |
| `lookalike-extension-chrome`, `-firefox` | Browser extension that marks the same things on any page, without the font. Separate zips |
| `lookalike-cli` | Command-line checker for files, git changes and lists of names. Separate zip |
| `lookalike-android` | The paste checker as an Android app, for text shared or selected in other apps. Separate file |
| `LookalikeMono` | Early monospace test with the old accent-style marks. Not part of 0.7 |

## Where it works

| App | Lookalikes | Hidden characters |
|---|---|---|
| Chrome, Edge | Marked | Shown, except the right-to-left mark |
| Firefox | Marked | Zero-width space, word joiner, byte order mark and direction controls stay hidden |
| Safari on Mac and iPhone | Marked | Joiners, variation selectors and tag letters show. Zero-width space, direction controls and most others stay hidden |
| Mac and iPhone apps (Core Text) | Marked | The same as Safari, and blank Korean letters |
| Chrome on Android | Marked | The same as Chrome on a computer |
| Other Android apps | Marked, but short real words in Russian, Greek and similar are marked too | Shown, except the left-to-right mark |
| LibreOffice 24.2 on Linux | Marked, except fullwidth letters. Commas in Thai or Kannada numbers are marked too | Zero-width space, left-to-right mark and direction controls stay hidden |
| Word on Windows | Marked, except fullwidth letters | Most stay hidden |
| Other Windows apps (DirectWrite) | Marked | Only joiners, blank Korean letters and, after a letter, the grapheme joiner show |
| Old Windows text drawing (GDI), Pillow without raqm | Real Russian, Greek and Turkish are marked too | Not checked |

Many programs remove those characters before a font sees them, so no font can show them.
Apple's text engine deletes the zero-width space, word joiner, byte order mark, direction controls and nearly every other control and
format character except the two joiners and the tag letters. It does so before it reads the font's rules, and leaves
nothing that a rule can see. This was tested on a Mac with 23 small fonts that tried different ways around it.
Use `check.html` there. The iPhones were simulators, from iOS 17.5 up, and the Android phone an emulator. Word for Mac was not tested.

## Test results for 0.7

- 154 of 194 test spoofs are marked by the main files, 145 of them on every fake letter. Seven of the rest use letters that are only in the Plus files, which mark them.
- 0.56% of words in ordinary text are marked by mistake: 0.17% in Russian, 0.25% in Greek, none in
  Vietnamese, French or Yoruba. Turkish is 7.75% when the app does not say the text is Turkish, and none when it does.
- `check.html` reports 188 of the 194 spoofs, 18 of them only as a note. It raises an alert on 2.1% of ordinary paragraphs.
- The extension was tested in Chrome 159, Edge 159 and Firefox 162 on Windows and Mac, and in Chrome and Firefox on Linux. It uses the same rules as `check.html`.
- The command-line checker read 13,370 files of installed web packages in 23 seconds. 41 of them had something to report. Most hold a real hidden or odd character on purpose, and one is a real mistake: a Latin e in a Russian word.
- All 11,328 Seal characters and 5,067 hieroglyphs were compared with the pictures in the official Unicode charts by a program, and the weakest matches by eye. None was the wrong character.
- The spoofs and samples were also used to tune the rules, so new text is a fairer test. Of 210 fakes by AI writers who had not seen the rules, the fonts mark 152 and `check.html` reports 196, 19 of them only as a note. In 119 honest but tricky texts, the fonts mark something in 11 and `check.html` raises an alert in 2.

## Known gaps

Not marked:

- A whole fake word inside a sentence of its own script, when it could be a real word there.
- Native digits standing alone, such as Bengali ৪০ after a dollar sign. `check.html` reports them. In Gurung Khema, Kirat Rai, Tolong Siki and Ol Onal only a lone zero is marked.
- Accented copies such as ΑΜΑΖΌΝ, small capitals such as ɢ, and plain tricks such as rn for m.
- Old Chinese duplicates (U+FA70 to U+FAD9, and U+2F800 up) in Chrome and Edge. The browser swaps them for the common character first. `check.html` reports them.
- Rare Chinese characters whose match is not on Unicode's list or in `scripts/han_pairs.txt`. That file has the closest 1,260 or so, found by comparing drawings.
- Most Seal characters. 261 that kept a modern shape, such as 王 and 工, are marked, also in real Seal text. The rest are plain, because they look thin and ancient beside modern text.
- Duplicates and rare variants in the main CJK file, such as U+F900 to U+FAFF and 𡈼 for 壬, because names and real text use them. `check.html` notes them.
- Characters from one everyday script that match another, such as katakana エ for 工 and ロ for 口, or 工 for a capital I. `check.html` misses these too. It does report 丨 and ㅣ used as an l.
- Malayalam ഠ and Oriya ଠ used as an o, and the Hebrew mark ׃ used as a colon (https׃//), in Windows apps. Browsers and Apple's apps miss the colon too. `check.html` reports them.
- The Kelvin sign and the Greek question mark, when a combining accent or a grapheme joiner follows. Programs swap them for K and ; first.

Marked by mistake:

- One-letter words next to a Latin name, as in "iPhone у Саши".
- Short words made only of copying letters, such as Russian "а" and Greek "και", in Android apps. They hand the font one word at a time, and 4.1% of the words in ordinary text are then marked. Chrome on Android is not affected.
- Ossetian typed with a Latin æ (18% of words) and Chuvash with ă ĕ ç.
- Turkish, Azerbaijani, Gagauz and Crimean Tatar ı, unless the app sets the language.
- Codes such as СО2 and А123ВС77 in Cyrillic, Greek letters used as symbols, and some phonetic spelling.
- Words split by soft hyphens, in Windows apps.
- Rare Chinese characters in real names, such as 𮷩 (looks like 那) and 𮳣 (looks like 炼). `check.html` only notes the ones Unicode added for names and records.
- Words of historical scripts made only of copying letters, when a Plus file is a fallback font. The browser then shapes each word alone.
- Radical signs in text about how characters are written, and the small reading marks ㆒ to ㆟ in classical Chinese for Japanese readers.
- A short Russian or Greek word alone on an English page, in `check.html`, the extension and the command line.
- `check.html` also alerts on some maths, such as P(A∣B) and x∈ℝⁿ.

Other:

- The web files mark letters from Latin, Greek, Cyrillic, Armenian and Cherokee. A copy from
  another script comes from the reader's own fonts and shows no block.
- Many scripts have only one open design, so both families share it. The Plus, CJK2, CJK3 and CJK4 files have no bold.
- Not drawn at all: Jurchen and Garay. No complete open font was found for them.
- Seal characters are enlarged by a fifth from their source font to sit beside Chinese, but their lines are still thinner.
- The signs that stack hieroglyphs into groups show as small pictures instead of stacking them, so real hieroglyph text stands in one long row.
- Radical signs and old duplicates need the CJK2 file. Without it, another font on the device draws them with no block.
- Rare Chinese characters in the Serif family are a little lighter than common ones. The only open serif design for them is lighter.
- A few rare phonetic marks (U+1DCD, U+1DCE, U+1DF7, U+1DF8) sit a little off their letter.
- Nine old small kana and the sign ㌬ do not change position in vertical text.
- Plus files hold tall scripts, so set a fixed line height when using them on a page.
- Chinese characters use mainland Chinese forms unless the app sets the language.
- Emoji are left to the device.

## License

The fonts: SIL Open Font License 1.1. The code in `check.html`: MIT or Apache License 2.0, whichever you prefer.

The license files carry every source font's copyright notice. Modified from Liberation
2.1.5, Noto (December 2026 release), Noto CJK, JetBrains Mono, Plangothic, Jigmo (public domain),
Kanchenjunga, Kedebideri, Mallige, Lai Tay Original, UniHieroglyphica and Sealie. "Liberation", "Arimo", "Tinos",
"Cousine", "Kanchenjunga", "Andika", "Kedebideri", "Source", "SIL", "Hieroglyphica" and "UniHieroglyphica" are reserved names. "Lookalike" is a working name
and may change.
