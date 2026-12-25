// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
// Finds lookalike and hidden characters in text. No network, no dependencies.
// checkText(text, copies, han, rare) -> { alerts, notes, words, links }
//   copies: Map of character -> the ASCII character it copies
//   han: Map of character -> the more common Chinese character it copies (optional)
//   rare: the same for characters that names and old text really use, so they are only noted (optional)
// Every finding has spans: [start, end] offsets in the text as given, so it can be pointed at.
// It can only report what it finds. An empty result does not prove a text is safe.
(function (root) {
  const SCRIPTS = ["Latin", "Cyrillic", "Greek", "Armenian", "Cherokee", "Lisu", "Coptic", "Hebrew", "Arabic", "Thai", "Lao", "Khmer", "Myanmar",
    "Devanagari", "Bengali", "Malayalam", "Oriya", "Georgian", "Tifinagh", "Osage", "Deseret", "Canadian_Aboriginal", "Han", "Hiragana", "Katakana", "Hangul", "Mongolian"];
  const TEST = SCRIPTS.map(s => [s, new RegExp(`\\p{Script=${s}}`, "u")]);
  const scriptOf = c => (TEST.find(([, r]) => r.test(c)) || ["Other"])[0];
  const isLetter = c => /[\p{L}\p{M}\p{Nd}\p{Nl}]/u.test(c);
  // Outlined letters count as symbols, and a browser may not know the newest letters at all.
  const OUTLINED = c => /[\u{1ccd6}-\u{1ccf9}]/u.test(c), NEW = c => OUTLINED(c) || /\p{Cn}/u.test(c);
  // Letters of a script that is not in the list above.
  const foreign = c => /\p{L}/u.test(c) && !/\p{Script=Common}/u.test(c) && scriptOf(c) === "Other";
  // Letters that pass for Latin only at a glance. A word made of these and true copies may still be a fake.
  const WEAK = new Map(Object.entries({ п: "n", г: "r", т: "t", ь: "b", м: "m", в: "b", н: "h", к: "k", и: "u", з: "3", ц: "u", ч: "4", ш: "w", П: "N", Г: "r", Ь: "b", З: "3", К: "K", β: "b", ε: "e", τ: "t", ω: "w", π: "n", η: "n", μ: "u" }));
  // Only for the reading shown to the person.
  const NEARLY = new Map(Object.entries({ ө: "o", ѳ: "o", "\u1c82": "o", Є: "C", є: "e" }));
  // Small capitals and the like. Phonetic spelling uses them, so they matter only in a name.
  const SMALL = new Map(Object.entries({ ɢ: "G", ɴ: "N", ɪ: "I", ʟ: "L", ʀ: "R", ʏ: "Y", ʜ: "H", ʙ: "B", ꞁ: "l" }));
  const NAMES_COPIED = new Set("paypal google apple amazon microsoft netflix facebook instagram whatsapp binance coinbase crypto robin twitter linkedin dropbox steam chase visa bank login admin support account wallet".split(" "));
  // An accent, a dot or a hook on a plain letter: what is left without it.
  const HOOKED = { ɓ: "b", ƀ: "b", ɗ: "d", đ: "d", ŋ: "n", ɲ: "n", ƙ: "k", ł: "l", ƚ: "l", ø: "o", ħ: "h", ŧ: "t", ƭ: "t", ƴ: "y", ǥ: "g", ɠ: "g", ƥ: "p", ƈ: "c", ʂ: "s", ʐ: "z", ɱ: "m", ɾ: "r", ƿ: "p" };
  const bare = w => Array.from(w.normalize("NFD").replace(/\p{M}/gu, "")).map(c => HOOKED[c.toLowerCase()] || c).join("");
  // Names so well known that an accent on one inside a site name or a user name is no accident.
  const NAMES_KNOWN = new Set([...NAMES_COPIED].filter(w => !/^(robin|crypto|steam|chase|login|admin|support|account|wallet)$/.test(w)).concat("gmail youtube tiktok telegram signal discord outlook icloud github gitlab paypal venmo cashapp zelle wellsfargo citibank bankofamerica capitalone americanexpress mastercard coinbase kraken poloniex bittrex blockfi trezor ledger metamask exodus tradingview keepass brave torbrowser spotify walmart ebay fedex dhl usps booking airbnb easyjet ryanair delta notion trello slack adobe roblox epicgames nvidia openai chatgpt cloudflare shopify stripe revolut".split(" ")));
  const COMMON = new Set(["και", "Και", "ΚΑΙ", "ναι", "је", ..."РУС РУ УКР СР НАТО ООН ООО АО ЕС СМС ТВ МТС ТАСС ВСУ ВСЕ Все все Скоро Хорошо Наука ΤΑ Τα ΝΕΑ ΕΕ ΑΕ ΑΕΚ ΟΤΕ ΕΡΤ ΝΑΤΟ".split(" ")]);  // too common to call suspicious on their own
  // Russian and Greek put endings on foreign names: PRщик, Windowsом, SMSάκια.
  const TAKEN = new Set("windows zoom facebook google android iphone telegram whatsapp youtube instagram tiktok netflix excel photoshop discord skype chrome linux github".split(" "));
  const ENDINGS = new Set(["укр", "рус", "срб", "орг", "бг", "ком", "мон", "москва", "ευ", "ελ"]);  // real last parts of site names, given out by a registry
  const ALONE = ["Cyrillic", "Greek", "Armenian", "Cherokee", "Lisu", "Coptic"];
  const RARE = /[ѕЅԁԛԚԝԜӏӀѵѴҽԌ]/u;
  const EMOJI = /[\p{Extended_Pictographic}\p{Emoji_Modifier}\u20e3\u{1f1e6}-\u{1f1ff}#*0-9]/u;
  const TURKISH = /[ğĞşŞİəƏ]/u;
  const CJK_KINDS = ["Han", "Hiragana", "Katakana", "Hangul"];
  const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}\u{3d000}-\u{3fc3f}]/u;
  // Seal script, the ancient form of Chinese. Browsers do not know its name yet.
  const SEAL = /[\u{3d000}-\u{3fc3f}]/u;
  // Letters that vouch for each other: the same block, or any of the blocks of hieroglyphs.
  const blockOf = c => { const n = c.codePointAt(0); return n >= 0x13000 && n < 0x14400 ? 0x130 : n >> 8; };
  const RTL = /[\p{Script=Hebrew}\p{Script=Arabic}\p{Script=Syriac}\p{Script=Thaana}\p{Script=Nko}\p{Script=Adlam}]/u;
  // Scripts with digits of their own: a test for the digit, and one for a letter of the script.
  const DIGITS = ["Arabic", "Devanagari", "Bengali", "Gurmukhi", "Gujarati", "Oriya", "Tamil", "Telugu", "Kannada", "Malayalam", "Sinhala", "Thai", "Lao", "Tibetan", "Myanmar",
    "Khmer", "Mongolian", "Nko", "Adlam", "Javanese", "Balinese", "Ol_Chiki", "Wancho", "Warang_Citi", "Nyiakeng_Puachue_Hmong", "Tirhuta", "Tai_Tham",
    "Gurung_Khema", "Kirat_Rai", "Ol_Onal", "Tolong_Siki"].flatMap(n => { try { return [[new RegExp(`\\p{Script_Extensions=${n}}`, "u"), new RegExp(`(?=\\p{L})\\p{Script=${n}}`, "u")]]; } catch { return []; } });  // an older browser may not know the newest
  const nativeNumber = cs => cs.every(c => /\p{Nd}/u.test(c) && c > "9") && DIGITS.find(([digit]) => cs.every(c => digit.test(c)));
  const DOMAIN = /^(-[\w-]*)?\.[a-z]{2}/i;  // what follows a word that is part of a site name
  const ASCII = /[A-Za-z]/, ASCII2 = /[A-Za-z]{2}/, PHONETIC = /[ɛɔʊʋŋɖɣˈˌːʃʒəɪθðɹæʁʔ]/u;
  const DIRECTION = /[\u202a-\u202e\u2066-\u2069]/, CLOSES = { "\u202a": "\u202c", "\u202b": "\u202c", "\u2066": "\u2069", "\u2067": "\u2069", "\u2068": "\u2069" };
  const NAMES = {
    0xad: "soft hyphen", 0x34f: "grapheme joiner", 0x61c: "Arabic letter mark", 0x115f: "Hangul filler", 0x1160: "Hangul filler", 0x17b4: "Khmer inherent vowel",
    0x17b5: "Khmer inherent vowel", 0x180e: "Mongolian vowel separator", 0x200b: "zero-width space", 0x200c: "zero-width non-joiner", 0x200d: "zero-width joiner",
    0x200e: "left-to-right mark", 0x200f: "right-to-left mark", 0x202a: "left-to-right embedding", 0x202b: "right-to-left embedding", 0x202c: "end of direction change",
    0x202d: "left-to-right override", 0x202e: "right-to-left override, which reverses text", 0x2060: "word joiner", 0x2066: "left-to-right isolate",
    0x2067: "right-to-left isolate", 0x2068: "first strong isolate", 0x2069: "end of isolate", 0x2800: "blank Braille pattern", 0x3164: "Hangul filler", 0xfeff: "zero-width no-break space", 0xffa0: "Hangul filler",
  };
  const isTag = n => n >= 0xe0000 && n <= 0xe007f;
  const isSelector = n => n >= 0xfe00 && n <= 0xfe0f || n >= 0xe0100 && n <= 0xe01ef || n >= 0x180b && n <= 0x180f && n !== 0x180e;
  const hiddenName = n => NAMES[n] || (isTag(n) ? "hidden tag letter" : isSelector(n) ? "variation selector" :
    n >= 0x2061 && n <= 0x206f ? "invisible control" : n >= 0x1d173 && n <= 0x1d17a ? "invisible music control" : n >= 0xfff0 && n <= 0xfffb ? "invisible control" :
    n >= 0xe0080 && n <= 0xe0fff || n >= 0x1bca0 && n <= 0x1bca3 ? "invisible control" :
    n < 32 && ![9, 10, 13].includes(n) || n >= 0x7f && n < 0xa0 ? "control character" : null);

  // Hidden characters that ordinary writing needs.
  function ordinary(n, before, after, first) {
    const a = before && scriptOf(before), b = after && scriptOf(after);
    const is = (r, c) => r.test(c || "");
    const joins = is(/[\p{L}\p{M}]/u, before) && !is(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}\p{Script=Georgian}\p{Script=Common}\p{Script=Inherited}\p{Script=Latin}\p{Script=Cyrillic}\p{Script=Greek}\p{Script=Armenian}\p{Script=Cherokee}\p{Script=Lisu}]/u, before);
    if (n === 0xfeff) return first;
    if (n === 0x200d) return joins || is(EMOJI, before) && is(EMOJI, after) && !is(/[0-9]/, before);
    if (n === 0x200c) return joins;
    if (n === 0x200b) return [before, after].some(c => is(/[\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}\p{Script=Myanmar}\p{Script=Tibetan}\p{Script=Javanese}\p{Script=Ol_Chiki}]/u, c));
    // Between two Hebrew or Arabic letters a direction mark does nothing except break the word.
    if ((n === 0x200e || n === 0x200f || n === 0x61c) && a === b && is(/\p{L}/u, before) && is(/\p{L}/u, after)) return false;
    if (n === 0x200e || n === 0x200f || n === 0x61c) return [a, b].some(s => s === "Hebrew" || s === "Arabic");
    if (n === 0xfe0e || n === 0xfe0f) return is(/[#-]/, before) || is(/[0-9*]/, before) ? is(/[#-]/, before) || after === "\u20e3" /* GitHub keeps it in the link to "## ⚙️ Setup" */ : is(EMOJI, before) || is(/\p{S}/u, before);
    if (n >= 0xfe00 && n < 0xfe0e || n >= 0xe0100 && n <= 0xe01ef) return a === "Han" || n === 0xfe00 && (is(/\p{Sm}/u, before) || a === "Myanmar") || n <= 0xfe01 && is(/[‘’“”\u3000-\u303f\uff00-\uff65]/, before);
    if (n >= 0x180b && n <= 0x180f) return a === "Mongolian";
    if (n >= 0x1bca0 && n <= 0x1bca3) return is(/\p{Script=Duployan}/u, before) || is(/\p{Script=Duployan}/u, after);
    return false;
  }

  function decode(run) {
    const n = run.map(c => c.codePointAt(0));
    const bytes = b => { try { const t = new TextDecoder("utf-8", { fatal: true }).decode(new Uint8Array(b)); return /[\p{L}\p{N}]/u.test(t) && !/[\x00-\x08\x0e-\x1f]/.test(t) ? t : null; } catch { return null; } };
    if (n.some(isTag)) return n.filter(x => x >= 0xe0020 && x < 0xe007f).map(x => String.fromCharCode(x - 0xe0000)).join("").trim() || null;
    if (n.length > 1 && n.every(isSelector)) {
      const v = n.filter(x => x > 0x2000), pairs = v.flatMap((x, i) => i % 2 ? [(v[i - 1] - 0xfe00) * 16 + x - 0xfe00] : []);
      return bytes(v.map(x => x >= 0xe0100 ? x - 0xe0100 + 16 : x - 0xfe00)) || (v.every(x => x >= 0xe0100) ? bytes(v.map(x => x - 0xe0100)) : v.every(x => x <= 0xfe0f) ? bytes(pairs) : null);
    }
    if (n.length > 1 && n.every(x => x >= 0xe0080 && !isSelector(x))) return bytes(n.map(x => x & 0xff));
    const kinds = [...new Set(n)];
    // The same few bits over and over are padding, not a text.
    if (kinds.length === 2 && n.length >= 8 && !(n.length >= 16 && /^(.{2,8}?)\1+.{0,7}$/su.test(run.join("")))) for (const one of kinds) {
      const out = [];
      for (let i = 0; i + 8 <= n.length; i += 8) out.push(parseInt(n.slice(i, i + 8).map(x => +(x === one)).join(""), 2));
      const t = bytes(out);
      if (t) return t;
    }
    return null;
  }

  function checkText(text, copies, han = new Map(), rare = new Map()) {
    const chars = Array.from(text), alerts = [], notes = [], maybe = new Map(), clean = [], back = [];
    const offsets = cs => { const out = [0]; for (const c of cs) out.push(out[out.length - 1] + c.length); return out; };
    const pos = offsets(chars);
    // "here" is the place in the cleaned text that is being looked at. "back" leads from there to the text as given.
    let here = null;
    const spot = () => [back[here[0]], back[here[1] - 1] + 1];
    const add = (list, item) => list.push({ ...item, spans: [spot()] });
    const later = (w, item) => { if (maybe.has(w)) maybe.get(w).spans.push(spot()); else maybe.set(w, { ...item, spans: [spot()] }); };
    const plain = w => Array.from(w).map(c => copies.get(c) || WEAK.get(c) || NEARLY.get(c) || SMALL.get(c) || c).join("");
    // 1. Hidden characters, in runs. First the matched direction marks that phones and chat apps put around a name or number.
    const calm = new Set(), afterHan = [], hanSpans = [];
    chars.forEach((c, i) => {
      if (!CLOSES[c]) return;
      let j = i + 1;
      while (j < chars.length && chars[j] !== "\n" && !DIRECTION.test(chars[j])) j++;
      const inside = chars.slice(i + 1, j).join("");
      // Around left-to-right text in a left-to-right line the marks change nothing. Beside Hebrew or Arabic they can move the parts of an address.
      const strict = RTL.test(chars.slice(Math.max(0, i - 200), i).join("").match(/.*$/)[0] + inside + chars.slice(j + 1, j + 200).join("").match(/^.*/)[0]);
      if (chars[j] !== CLOSES[c] || /[\u202b\u2067]/.test(c) && !RTL.test(inside) || strict && /:\/\/|[\w-]\.[a-z]{2}/i.test(inside)
        || (strict ? /[\w.\/@-]/ : /[\w.]/).test(chars[i - 1] || " ") || (strict ? /[\w\/@-]/ : /\w/).test(chars[j + 1] || " ")) return;
      calm.add(i).add(j);
      notes.push({ kind: "hidden", chars: [c, chars[j]], count: 2, name: "a matched pair of direction marks", near: inside, spans: [[pos[i], pos[i + 1]], [pos[j], pos[j + 1]]] });
    });
    for (let i = 0; i < chars.length;) {
      if (!hiddenName(chars[i].codePointAt(0))) { for (let k = pos[i]; k < pos[i + 1]; k++) back.push(k); clean.push(chars[i++]); continue; }
      const start = i, run = [];
      while (i < chars.length && hiddenName(chars[i].codePointAt(0))) run.push(chars[i++]);
      const before = chars[start - 1], after = chars[i];
      if (run.every((_, k) => calm.has(start + k))) continue;
      if (scriptOf(before || " ") === "Han") run.forEach((c, k) => { if (c >= "\u{e0100}" && isSelector(c.codePointAt(0))) { afterHan.push(c); hanSpans.push([pos[start + k], pos[start + k + 1]]); } });
      // Flags of England, Scotland and Wales are a black flag plus tag letters.
      if (before === "\u{1f3f4}" && run.every(c => isTag(c.codePointAt(0))) && /^gb(eng|sct|wls)$/.test(decode(run) || "")) continue;
      const odd = run.filter((c, k) => !(run.length <= 2 && ordinary(c.codePointAt(0), k ? run[k - 1].codePointAt(0) === 0xfe0f ? before : run[k - 1] : before, after, start + k === 0)));
      if (!odd.length) continue;
      const item = { kind: "hidden", chars: run, spans: [[pos[start], pos[i]]], count: run.length, name: [...new Set(run.map(c => hiddenName(c.codePointAt(0))))].slice(0, 4).join(", "), message: decode(run),
        near: chars.slice(Math.max(0, start - 12), start).join("") + "▯" + chars.slice(i, i + 12).join("") };
      (odd.every(c => c === "\u00ad" || /[\u200e\u200f]/.test(c) && !(/[A-Za-z]/.test(before || "") && /[A-Za-z]/.test(after || ""))) ? notes : alerts).push(item);
    }
    // A message spread one piece at a time between the letters reads as a whole only when joined.
    for (const is of [isTag, isSelector]) {
      const parts = alerts.filter(a => a.chars.every(c => is(c.codePointAt(0))));
      const all = parts.flatMap(p => p.chars), message = parts.length > 1 ? decode(all) : null;
      if (!message) continue;
      alerts.splice(0, alerts.length, { ...parts[0], chars: all, count: all.length, message, spans: parts.flatMap(p => p.spans) }, ...alerts.filter(a => !parts.includes(a)));
    }
    // Hyphenation never leaves one letter alone, so soft hyphens that do are there to break up words a filter looks for.
    const lone = notes.filter(x => x.chars.length === 1 && x.chars[0] === "\u00ad" && (([a, b]) => /(^|[^\p{L}\u00ad])\p{L}$/u.test(a) && /^\p{L}/u.test(b) || /\p{L}$/u.test(a) && /^\p{L}([^\p{L}\u00ad]|$)/u.test(b))([text.slice(Math.max(0, x.spans[0][0] - 3), x.spans[0][0]), text.slice(x.spans[0][1], x.spans[0][1] + 3)]));
    if (lone.length > 1) {
      alerts.push({ ...lone[0], count: lone.length, spans: lone.flatMap(x => x.spans) });
      notes.splice(0, notes.length, ...notes.filter(x => !lone.includes(x)));
    }
    if (afterHan.length >= 5 && new Set(afterHan).size >= 4 && decode(afterHan))
      alerts.push({ kind: "hidden", chars: afterHan, count: afterHan.length, name: "variation selector", message: decode(afterHan), near: "", spans: hanSpans });
    // 2. Words. Hidden characters are gone by now, so they cannot split one.
    const s = clean.join(""), hasNative = new Set(), words = [],
      own = new Set(clean.filter(c => foreign(c) && !copies.has(c)).map(blockOf)),
      known = new Map(), has = r => known.has(r) ? known.get(r) : (known.set(r, r.test(s)), known.get(r));  // each test of the whole text runs once
    for (const m of s.matchAll(/[\p{L}\p{M}\p{Nd}\p{Nl}]+/gu)) {
      // In source code the n of "\nПривет", the s of "%sа" and the z of [a-zа-я] are not part of the word.
      if (/^[A-Za-z0-9ÿ]/.test(m[0]) && /[^\x00-\x7f]/.test(m[0])) {
        const before = s.slice(Math.max(0, m.index - 40), m.index), next = s.slice(m.index + m[0].length, m.index + m[0].length + 2);
        const cut = /(?<!\\)(?:\\\\)*\\$/.test(before) ? m[0].match(/^(?:u[0-9a-f]{4}|x[0-9a-f]{2}|[A-Za-z0])/i) : /%(?:\(\w*\))?[-+#.\d]*$/.test(before) ? m[0].match(/^\d*[lh]{0,2}[a-zA-Z](?=[^\x00-\x7f])/) : /[aA0àÀ]-$/.test(before) ? m[0].match(/^[zZ9ÿ]/) : null;
        if (cut) { m[0] = m[0].slice(cut[0].length); m.index += cut[0].length; if (!m[0] || before.endsWith("-") && Array.from(m[0]).length === 1 && next[0] === "-") continue; }
      }
      const w = m[0], cs = Array.from(w), kinds = new Set(cs.filter(c => /\p{L}/u.test(c)).map(scriptOf));
      // Ossetian is often typed with a Latin æ.
      if (kinds.size === 2 && kinds.has("Cyrillic") && kinds.has("Latin") && cs.every(c => scriptOf(c) !== "Latin" || /[æÆ]/.test(c))) kinds.delete("Latin");
      words.push({ w, cs, kinds, at: m.index, end: m.index + w.length });
      if (kinds.size === 1) { const [k] = kinds; if (cs.some(c => /[\p{Lu}\p{Ll}\p{Lo}]/u.test(c) && !copies.has(c) && !WEAK.has(c) && c.codePointAt(0) > 127)) hasNative.add(k); }
    }
    const turkish = TURKISH.test(s), dotless = words.filter(x => x.w.includes("ı")).length, oddDotless = !/[ğĞşŞİəƏçÇöÖüÜ]/u.test(s);
    for (const { w, cs, kinds, at, end } of words) {
      here = [at, end];
      if (cs.every(c => /\p{Nl}/u.test(c))) continue;  // Roman numerals
      if (ENDINGS.has(w.toLowerCase()) && /[\p{L}\p{N}]\.$/u.test(s.slice(Math.max(0, at - 3), at)) && !/^(-|\.[\p{L}\p{N}])/u.test(s.slice(end, end + 3))) continue;
      const brand = NAMES_COPIED.has(plain(w).toLowerCase()) || NAMES_COPIED.has(plain(w.replace(/ı/g, "l")).toLowerCase()), tail = s.slice(end, end + 40), head = s.slice(Math.max(0, at - 40), at), site = DOMAIN.test(tail) || /(\/\/|www\.)[\w.-]*$/i.test(head);
      // One letter alone from mathematics or physics (ℝ, 𝒜, ν, hν), or a sound between slashes (/ɑ/).
      const alone = !site && !/[\p{L}\p{N}_@.-]$/u.test(head) && !/^([\p{L}\p{N}_@]|\.\w)/u.test(tail);
      if (alone && w !== "ℹ" && (/^([hℏ]?ν|\p{Script=Common})$/u.test(w) && copies.has(cs[cs.length - 1]) && !/[０-９ａ-ｚＡ-Ｚ]/.test(w) || cs.length < 4 && /[\/\[]$/.test(head) && /^[\/\]]/.test(tail) && cs.every(c => /[a-z\u0250-\u02af]/.test(c)))) {
        if (/\p{Script=Common}|ν/u.test(w)) add(notes, { kind: "copy", word: w, reads: plain(w), chars: [cs[cs.length - 1]] });
        continue;
      }
      const fakes = w === "ℹ" ? [] : cs.filter(c => copies.has(c));
      const joined = cs.filter(c => { const n = c.normalize("NFKC"); return n !== c && n.length > 1 && /^[A-Za-z]+$/.test(n); });
      const native = nativeNumber(cs);
      if (native) {  // ordinary unless the text is English or the amount is in dollars, pounds or euros
        const amount = /[$£€¥₹0-9][\s.,]?$/.test(head) || /^[.,]?[$£€¥₹0-9%]/.test(tail);
        const western = /[$£€][\s.,]?$/.test(head) || /^[.,]?[$£€]/.test(tail);
        if (!fakes.length || has(native[1]) || !western && !has(ASCII)) continue;
        add(amount ? alerts : notes, { kind: "copy", word: w, reads: plain(w).replace(/[oO]/g, "0"), chars: [...new Set(fakes)] });
        continue;
      }
      const signs = !brand && cs.every(c => blockOf(c) === 0x130 || /[0-9]/.test(c));  // hieroglyphs alone, or with a number
      if (fakes.length && !site && cs.some(foreign) && (signs || fakes.every(c => own.has(blockOf(c)))) && cs.every(c => signs || foreign(c) || !/[\p{L}0-9]/u.test(c) || /[ˊˇˋ]/.test(c))) {
        later(w, { kind: "copy", word: w, reads: plain(w), chars: [...new Set(fakes)] });
        continue;
      }
      const latinCount = cs.filter(c => /[a-z]/i.test(c)).length, cyrillic = cs.filter(c => scriptOf(c) === "Cyrillic");
      if (!fakes.length && kinds.size === 2 && kinds.has("Latin") && cyrillic.length && latinCount > cyrillic.length
        && (DOMAIN.test(tail) || /\p{Script=Cyrillic}[a-z]/iu.test(w)) && (cyrillic.every(c => WEAK.has(c)) || cyrillic.length === 1 && latinCount > 2)) {
        add(alerts, { kind: "mixed", word: w, reads: plain(w), scripts: ["Cyrillic", "Latin"], chars: cyrillic });
        continue;
      }
      if (!fakes.length && cs.some(c => SMALL.has(c)) && cs.every(c => SMALL.has(c) || /[a-z0-9]/i.test(c))) {
        const phonetic = /[\/\[]$/.test(head) || /^[\/\]]/.test(tail) || /[ɛɔʊʋŋɖɣˈˌːʃʒəθðɹæʁʔ]/u.test(head + tail);
        const item = { kind: "copy", word: w, reads: plain(w), chars: [...new Set(cs.filter(c => SMALL.has(c)))] };
        if (site) add(alerts, item); else if (!phonetic && cs.length > 2) add(notes, item);
        continue;
      }
      if (!fakes.length && kinds.size === 1 && kinds.has("Latin") && /[a-z]/i.test(w) && bare(w) !== w && /^[\x00-\x7f]+$/.test(bare(w))) {
        const label = head.match(/[\p{L}\p{M}\p{N}-]*$/u)[0], rest = tail.match(/^[\p{L}\p{M}\p{N}-]*/u)[0], handle = /@$/.test(head) || /^[_@]/.test(tail);
        const known = [label + w + rest, w].some(x => bare(x) !== x && NAMES_KNOWN.has(bare(x).toLowerCase()));
        const strange = /[a-zA-Z][\u0300-\u036f]/.test(w.normalize("NFC")) || /[ɓƀɗŋƙƚħŧƭƴǥɠƥƈʂʐɱɾƿ]/i.test(w);  // a mark on a letter that no language puts there, or a hooked letter
        const item = { kind: "accent", word: w, reads: bare(w), chars: [...new Set(cs.filter(c => /[^\x00-\x7f]/.test(c)))] };
        const inSite = DOMAIN.test(s.slice(end + rest.length, end + rest.length + 40)) || /(\/\/|www\.)[\w.-]*$/i.test(head);
        if (known && (inSite || handle || strange)) { add(alerts, item); continue; }
        if (known || inSite) { add(notes, item); continue; }
      }
      // A site name wholly in Cyrillic or the like, in a text that is otherwise not in that script.
      if (!fakes.length || cs.some(c => !copies.has(c) && !WEAK.has(c) && /\p{L}/u.test(c))) {
        const [k] = kinds;
        if (kinds.size === 1 && ALONE.includes(k) && DOMAIN.test(tail) && !words.some(x => x.at !== at && x.kinds.has(k))) { add(notes, { kind: "copy", word: w, reads: plain(w), scripts: [k], chars: [...new Set(cs)] }); continue; }
      }
      if (joined.length) add(notes, { kind: "joined", word: w, reads: w.normalize("NFKC"), chars: [...new Set(joined)] });
      if (/[0-9]/.test(w) && cs.some(c => /\p{Nd}/u.test(c) && c > "9")) { add(alerts, { kind: "copy", word: w, reads: plain(w), chars: cs.filter(c => c > "9") }); continue; }
      if (!fakes.length) {
        if (kinds.has("Latin") && [...kinds].some(k => !["Latin", "Other", ...CJK_KINDS].includes(k)) && !/[\u0250-\u02af]/.test(w))
          add(notes, { kind: "mixed", word: w, reads: w, scripts: [...kinds].filter(k => k !== "Other"), chars: cs.filter(c => /\p{L}/u.test(c) && scriptOf(c) !== "Latin") });
        else if (/[a-z]I(?![A-Z])/.test(w) && !/^[a-z]{1,2}I/.test(w)) add(notes, { kind: "ascii", word: w, name: "capital I inside the word, which can pass for a small L" });
        else if (/[A-Za-z][01][A-Za-z]|[a-z]{3}[01]$/.test(w)) add(notes, { kind: "ascii", word: w, name: "the digit 0 or 1 inside a word" });
        continue;
      }
      const other = [...kinds].filter(k => k !== "Latin" && k !== "Other");
      const latinOnly = !other.length;
      if (latinOnly) {
        const odd = fakes.filter(c => c !== "ı");
        if (!odd.length && !/ı(?![\u0300\u0301\u0328])/.test(w)) continue;  // Dene languages of Canada put a hook or tone on it
        // One dotless i is odd. Several, or other Turkish letters, mean the text may simply be Turkish.
        if (!odd.length) { if (!brand && (turkish || dotless > 1)) later(w, { kind: "copy", word: w, reads: plain(w), scripts: ["Latin"], chars: ["ı"], lone: oddDotless }); else add(!brand && cs.filter(c => c === "ı").length > 2 ? notes : alerts, { kind: "copy", word: w, reads: plain(w), chars: ["ı"] }); continue; }
        const wide = odd.length === cs.length && odd.every(c => /[\uff01-\uff5e]/.test(c));
        const only = /[ɑɡɩǃ]/u.test(w) && !brand && (site ? PHONETIC.test(head + tail) : has(PHONETIC));
        if (odd.length && !only) add(wide ? notes : alerts, { kind: "copy", word: w, reads: plain(w), chars: [...new Set(odd)] });
      } else if (fakes.every(c => /[\uff01-\uff5e]/.test(c)) && other.every(k => CJK_KINDS.includes(k))) {
        add(notes, { kind: "copy", word: w, reads: plain(w), chars: [...new Set(fakes)] });
      } else if (kinds.has("Latin") || other.length > 1 && !other.every(k => CJK_KINDS.includes(k))) {
        const latin = cs.filter(c => scriptOf(c) === "Latin").length;
        const minority = fakes.filter(c => scriptOf(c) !== "Latin");
        // Chuvash is often typed with Latin ă ĕ ç, much like Ossetian with æ.
        const borrowed = cs.filter(c => scriptOf(c) === "Latin").every(c => /[ăĕçæĂĔÇÆ]/.test(c)) && !RARE.test(w) && hasNative.has("Cyrillic") && !site && !/[@/]$/.test(head);
        const [, stem] = w.match(/^([A-Za-z]{2,})(?:[а-яёіїєґ]{1,5}|[α-ωά-ώ]{1,6})$/u) || [], ending = stem && !site && (stem === stem.toUpperCase() || TAKEN.has(stem.toLowerCase())) && other.some(k => hasNative.has(k)) && !NAMES_COPIED.has(plain(w).toLowerCase()) && !/[@/]$/.test(head) && !/^[@/]/.test(tail);
        add(borrowed || ending ? notes : alerts, { kind: "mixed", word: w, reads: plain(w), scripts: [...kinds].filter(k => k !== "Other"), chars: [...new Set(minority.length ? minority : fakes)], latin });
      } else if (cs.every(c => copies.has(c) || WEAK.has(c) || !/[\p{Lu}\p{Ll}\p{Lo}]/u.test(c))) {
        const exact = cs.every(c => copies.has(c) || !/[\p{Lu}\p{Ll}\p{Lo}]/u.test(c));
        // A letter that is only a near copy makes a real word far more likely, so ask for more: a site name or a known brand.
        const weak = cs.some(c => !copies.has(c) && WEAK.has(c)), lone = !COMMON.has(w) && !hasNative.has(other[0]) && ALONE.includes(other[0]);
        const near = DOMAIN.test(tail) || !weak && cs.length > 1 && (/^[@/_][A-Za-z]/.test(tail) || /[A-Za-z][.@/_]$/.test(head)) || (lone || !weak && cs.length > 3) && brand;
        const item = { kind: "copy", word: w, reads: plain(w), scripts: other, chars: [...new Set(fakes)], lone: lone && !weak };
        if (near || !(/^[ѕЅ]в/.test(w) && hasNative.has("Cyrillic")) /* Macedonian ѕвони, ѕвезда */ && RARE.test(w.replace(/([цчктхщфпгЦЧКТХЩФПГ])[ӏӀ]/g, "$1")) || !weak && lone && (cs.length > 2 || cs.length === 2 && has(ASCII2))) add(alerts, { ...item, whole: true });
        else if (exact || lone) later(w, item);
      } else if (DOMAIN.test(tail) && Array.from(w.normalize("NFD").replace(/\p{M}/gu, "")).every(c => copies.has(c)))
        add(notes, { kind: "copy", word: w, reads: plain(w.normalize("NFD").replace(/\p{M}/gu, "")), scripts: other, chars: [...new Set(fakes)], whole: true });
    }
    // Chinese signs and rare characters that pass for a common one. On its own, a radical sign may just be a radical.
    const sealText = clean.some(c => SEAL.test(c) && !han.has(c));  // real Seal text
    for (const m of s.matchAll(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\u31c0-\u31ef\u3192-\u319f\u30fc\uff70\u{3d000}-\u{3fc3f}]+/gu)) {
      here = [m.index, m.index + m[0].length];
      const cs = Array.from(m[0]), copied = cs.filter(c => han.has(c)), old = cs.filter(c => rare.has(c) || /[\uf900-\ufaff]/.test(c) && c.normalize("NFKC") !== c);
      if (!copied.length && !old.length) continue;
      const item = { kind: "copy", word: m[0], reads: cs.map(c => han.get(c) || rare.get(c) || c.normalize("NFKC")).join(""), chars: [...new Set(copied.length ? copied : old)] };
      // Part of a word: other letters touch it, or two signs stand together that are not neighbors in a list of radicals.
      const inWord = copied.length < cs.length || /[\p{L}\p{N}]$/u.test(s.slice(Math.max(0, m.index - 2), m.index)) || /^[\p{L}\p{N}]/u.test(s.slice(m.index + m[0].length, m.index + m[0].length + 2))
        || cs.length > 1 && cs.length < 5 && cs.some((c, i) => i && c.codePointAt(0) !== cs[i - 1].codePointAt(0) + 1);
      const lesson = copied.length === 1 && han.has(cs[0]) && /^.(字?旁|字[头頭]|部(?!\p{L})|部[的の][字漢汉])/u.test(m[0]);  // text about how characters are written
      // Korean text and Japanese names hold the older duplicates (U+F900 and up) for good reasons.
      const site = DOMAIN.test(s.slice(here[1], here[1] + 40)) || /(\/\/|www\.)$/i.test(s.slice(Math.max(0, m.index - 4), m.index));
      const ancient = sealText && cs.every(c => SEAL.test(c));
      add(copied.length && (site || inWord && !lesson && !ancient) ? alerts : notes, item);
    }
    for (const m of s.matchAll(/[!-~]([\u2000-\u200a\u202f\u205f\u3000\u1680])[!-~]/gu)) { here = [m.index + 1, m.index + 2]; add(notes, { kind: "space", chars: [m[1]], word: s.slice(Math.max(0, m.index - 10), m.index + 12), name: "a space that is not the usual one" }); }
    const dot = s.indexOf("i\u0307");
    if (dot >= 0) { here = [dot, dot + 2]; add(notes, { kind: "ascii", word: s.split(/\s+/).find(w => w.includes("i\u0307")), name: "an extra dot on top of an i, which cannot be seen" }); }
    for (const m of s.matchAll(/\S+/gu)) {
      const [w] = m;
      here = [m.index, m.index + w.length];
      const cs = Array.from(w), odd = cs.filter(c => copies.has(c) && NEW(c));
      if (odd.length && (/[A-Za-z]/.test(w) && !cs.some(c => blockOf(c) === 0x130 && !copies.has(c)) || odd.some(OUTLINED))) add(alerts, { kind: "copy", word: w, reads: plain(w), chars: [...new Set(odd)] });
    }
    // 3. Punctuation copies touching ASCII, such as a slash that is not a slash.
    const all = Array.from(s), allPos = offsets(all);
    all.forEach((c, i) => {
      if (isLetter(c) || NEW(c) || !copies.has(c)) return;
      here = [allPos[i], allPos[i + 1]];
      const touch = [all[i - 1], all[i + 1]].filter(x => x && /[!-~]/.test(x)).length;
      if (/[0-9]/.test(all[i - 1] || "") && (c === "′" || c === "∶" && /[0-9]/.test(all[i + 1] || ""))) return;  // 5′ and 3∶1
      if (touch < 2) {  // the first or last letter of a site name or a known brand
        if (!/^[A-Za-z]$/.test(copies.get(c)) || !/[A-Za-z]/.test((all[i - 1] || "") + (all[i + 1] || ""))) return;
        const after = all.slice(i + 1, i + 60).join(""), end = after.match(/^[\w-]*/)[0], start = all.slice(Math.max(0, i - 40), i).join("").match(/[\w-]*$/)[0];
        if ((/[\p{P}\u2500-\u257f\uffe8]/u.test(c) || !DOMAIN.test(after.slice(end.length))) && !NAMES_COPIED.has((start + copies.get(c) + end).toLowerCase())) return;  // ¡ । │ often stand before a site name
      }
      if (/[│┃]/.test(c)) {  // between two words it is a divider, as the strokes below
        const a = all.slice(Math.max(0, i - 40), i).join("").match(/[\w-]*$/)[0], rest = all.slice(i + 1, i + 60).join(""), b = rest.match(/^[\w-]*/)[0];
        if (!NAMES_COPIED.has((a + "l" + b).toLowerCase()) && !(/[a-z]$/.test(a) && (b ? /^[a-z]/.test(b) : DOMAIN.test(rest)))) { add(notes, { kind: "sign", word: a + c + b, chars: [c], reads: "l" }); return; }
      }
      // Chinese and Japanese write wide signs between numbers, as in 9:00～17:00.
      if (/[\u2500-\u257f❯›‹´]/.test(c) && /["'`[(|]/.test(all[i - 1] || "") && /["'`\])|]/.test(all[i + 1] || "")) { add(notes, { kind: "sign", word: c, chars: [c], reads: copies.get(c) }); return; }  // a sign that is a whole string in source code
      const wide = /[\uff01-\uff5e]/.test(c) && has(CJK);
      if (wide && /[～（）！？]/.test(c)) return;
      const run = (all.slice(Math.max(0, i - 40), i).join("").match(/[!-~．／：＠]*$/) || [""])[0] + c + (all.slice(i + 1, i + 40).join("").match(/^[!-~．／：＠]*/) || [""])[0];
      const lead = (all.slice(Math.max(0, i - 40), i).join("").match(/[!-~．／：＠]*$/) || [""])[0], rest = all.slice(i + 1, i + 40).join("");
      // "E-mail：me@site.jp" is a label, and so is "me＠site.jp" written against spam. Neither can lead a link somewhere else.
      const address = c === "：" ? /:\/\/|@/.test(lead) || /https?$/i.test(lead) || /^[\/\\／]/.test(rest) || /[a-z0-9]\.[a-z]{2,}$/i.test(lead) && /^[!-~]*[@＠]/.test(rest)
        : c === "＠" ? /[:：][\/／]/.test(lead) : /[．／]/.test(c) && /[a-z0-9][.．][a-z]{2}|https?|[a-z0-9][@＠]/i.test(run);
      add(wide && !address ? notes : alerts, { kind: "sign", word: all.slice(Math.max(0, i - 14), i + 15).join(""), chars: [c], reads: copies.get(c) });
    });
    // Japanese letters that pass for a slash: booking.comんdetail.
    for (const m of s.matchAll(/[a-z0-9]([んノﾉソ丿〳⼃])(?=[a-z0-9])/giu)) {
      here = [m.index + 1, m.index + 1 + m[1].length];
      const lead = s.slice(Math.max(0, m.index - 60), m.index + 1).match(/[^\s]*$/)[0], rest = s.slice(here[1], here[1] + 40).match(/^[^\s]*/)[0];
      if (/[a-z0-9-]\.[a-z]{2,}([んノﾉソ丿〳⼃]|$)/iu.test(lead)) add(alerts, { kind: "sign", word: lead.slice(-20) + m[1] + rest.slice(0, 20), chars: [m[1]], reads: "/" });
    }
    // Signs that stand in for program code: a Greek question mark for a semicolon, ꞉ ꞊ ǃ for : = !
    for (const m of s.matchAll(/(?<=[!-~])\u037e|(?<=[!-~])[꞉꞊](?![!-~])|(?<=[ \n][!-~]*)꞊|(?<=[A-Za-z0-9_)\]])ǃ(?=[=(]|\s*$)/gmu)) {
      if (m[0] === "\u037e" && has(/\p{Script=Greek}/u) && /[\u0370-\u037d\u0384-\u03ff]/.test(s)) continue;
      here = [m.index, m.index + 1];
      if (!alerts.some(a => a.spans.some(([x]) => x === spot()[0]))) add(alerts, { kind: "sign", word: s.slice(Math.max(0, m.index - 14), m.index + 15), chars: [m[0]], reads: { "\u037e": ";", "꞉": ":", "꞊": "=", "ǃ": "!" }[m[0]] });
    }
    const small = (re, kind, extra) => { for (const m of s.matchAll(re)) { here = [m.index, m.index + m[0].length]; add(notes, { kind, word: m[0], chars: [...new Set(Array.from(m[0]).filter(c => c > "~"))], ...extra(m[0]) }); } };
    small(/(?<=^|\s)[–—−]{1,2}[a-z][a-z-]*/gmu, "sign", w => ({ reads: w.replace(/[–—−]/g, "-") }));  // rm –rf
    small(/(?<=^|\s)[﹟﹫﹩﹠](?=\w)/gmu, "sign", w => ({ reads: w.normalize("NFKC") }));
    small(/^[\u2000-\u200a\u202f\u205f\u2800]+(?=[!-~])/gmu, "space", () => ({ name: "a space that is not the usual one" }));
    small(/[ⓐ-ⓩⒶ-Ⓩ⒜-⒵\u{1f110}-\u{1f149}\u{1f150}-\u{1f169}\u{1f170}-\u{1f189}]{3,}/gu, "copy", w => ({ reads: Array.from(w.normalize("NFKC")).map(c => { const n = c.codePointAt(0); return n >= 0x1f150 && n < 0x1f16a ? String.fromCharCode(n - 0x1f150 + 65) : n >= 0x1f170 && n < 0x1f18a ? String.fromCharCode(n - 0x1f170 + 65) : c; }).join("").replace(/[()]/g, "") }));
    small(/เเ/gu, "copy", () => ({ reads: "แ" }));  // Thai: two short vowels for one long one, also a common slip of the finger
    // Kanji that pass for katakana, with katakana around them: スター卜, メル力リ, 口グイン.
    small(/(?<=[ァ-ヺー])[力口工夕卜二八才](?=[ァ-ヺー])(?!口コミ|力[アダ])|(?<![\p{Script=Han}ァ-ヺー])口(?=グ|ゴ|ボ|ケ|ン)/gu, "copy", w => ({ reads: ({ 力: "カ", 口: "ロ", 工: "エ", 夕: "タ", 卜: "ト", 二: "ニ", 八: "ハ", 才: "オ" })[w] }));
    // An upright stroke for a small l. In titles it is also an ordinary divider, so other lowercase words only get a note.
    for (const m of s.matchAll(/(?<![\w-])([\w-]*)([丨ㅣㄧ〡㇑⼁])(?=([\w-]*))/gu)) {
      here = [m.index + m[1].length, m.index + m[0].length];
      const [, a, c, b] = m, end = m.index + m[0].length + b.length, after = s.slice(end, end + 60);
      const lower = /[a-z]$/.test(a) && (b ? /^[a-z]/.test(b) : DOMAIN.test(after));
      const name = NAMES_COPIED.has((a + "l" + b).toLowerCase()) || a && b && NAMES_COPIED.has((a + b).toLowerCase());
      if (!name && !a && b && b !== "www" && DOMAIN.test(after)) { add(notes, { kind: "sign", word: c + b, chars: [c], reads: "l" }); continue; }
      if (name || lower) add(name || b !== "www" && DOMAIN.test(after) ? alerts : notes, { kind: "sign", word: a + c + b + after.match(/^[\w.-]{0,20}/)[0], chars: [c], reads: "l" });
    }
    for (const m of s.matchAll(/\S{0,14}ː\/\/\S{0,14}/g)) { const at = m.index + m[0].indexOf("ː"); here = [at, at + 1]; add(alerts, { kind: "sign", word: m[0], chars: ["ː"], reads: ":" }); }
    // 4. Where links really go, read from the text as pasted: a browser keeps some hidden characters and drops others.
    const links = [], unseen = c => !!hiddenName(c.codePointAt(0));
    for (const m of text.matchAll(/(?<![\w.@-])(?:https?:[/\\]+|www\.|xn--)(?:[^\s<>"']|\ufeff)+/gi)) {
      const cs = Array.from(m[0]);
      while (cs.length && (unseen(cs[cs.length - 1]) || /[)\]}.,;:!?。、]/.test(cs[cs.length - 1]))) cs.pop();
      const raw = cs.join(""), link = { text: cs.filter(c => !unseen(c)).join(""), host: null, hidden: cs.some(unseen), spans: [[m.index, m.index + raw.length]] };
      try { const u = new URL(/^https?:/i.test(raw) ? raw : "https://" + raw); link.host = u.hostname; link.login = !!u.username; } catch { /* a browser would refuse it too */ }
      links.push(link);
    }
    return { alerts, notes, words: [...maybe.values()], links };
  }
  root.checkText = checkText;
  if (typeof module !== "undefined") module.exports = checkText;
})(typeof window === "undefined" ? globalThis : window);
