// Copyright (c) 2026 the Lookalike authors. SPDX-License-Identifier: MIT OR Apache-2.0
// What the paste checker, the browser extension and the command-line checker share: wording, site names, and checking a long text in parts.
// makeReport(checkText, data) -> { check, checkBlocks, address, why, describe, places, plainText, copies }
//   data: { copies: [[character, copy of, name], ...], han: "pairs", rare: "pairs" }
(function (root) {
  // Text made only of these has nothing to report, apart from the plain notes about I, l, 0 and 1. tests/tools.test.js holds this against the data.
  const SAFE = /^(?:[\t\n\r -~\u00a0\u00a2-\u00ac\u00ae-\u00b3\u00b5-\u00b7\u00b9-\u011d\u0120-\u012f\u0132-\u015d\u0160-\u017e\u2013\u2014\u2018\u2019\u201c\u201d\u2022\u2026\u20ac\u2122])*$/;
  const PUNY = /xn--/i;
  // An accented letter matters in a site name or user name (brav\u0117.com), and a dash right before a word may be a copied command.
  const ACCENT = /[\u00c0-\u017e][\w\u00c0-\u017e-]*[.@_][a-z]|(?:\/\/|www\.|@)[^\s]*[\u00c0-\u017e]|(?:^|\s)[\u2013\u2014]{1,2}[a-z]/im;
  const plainText = t => SAFE.test(t) && !PUNY.test(t) && !ACCENT.test(t);
  const CHUNK = 40000;
  const code = c => "U+" + c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
  const list = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
  const script = s => s.replace(/_/g, " ");

  // RFC 3492, for one part of a site name without its xn--. Gives null when the browser would refuse it too.
  function punycode(s) {
    const cut = s.lastIndexOf("-"), out = cut > 0 ? Array.from(s.slice(0, cut)) : [];
    let n = 128, i = 0, bias = 72, at = cut > 0 ? cut + 1 : 0;
    while (at < s.length) {
      const old = i;
      for (let w = 1, k = 36; ; k += 36) {
        const d = "abcdefghijklmnopqrstuvwxyz0123456789".indexOf((s[at++] || "").toLowerCase() || "?");
        if (d < 0) return null;
        i += d * w;
        const t = k <= bias ? 1 : k >= bias + 26 ? 26 : k - bias;
        if (d < t) break;
        w *= 36 - t;
        if (w > 1e9 || i > 1e9) return null;
      }
      const size = out.length + 1;
      let delta = old === 0 ? Math.floor(i / 700) : (i - old) >> 1, k = 0;
      delta += Math.floor(delta / size);
      for (; delta > 455; k += 36) delta = Math.floor(delta / 35);
      bias = k + Math.floor(36 * delta / (delta + 38));
      n += Math.floor(i / size);
      i %= size;
      if (n > 0x10ffff || n >= 0xd800 && n < 0xe000) return null;
      out.splice(i++, 0, String.fromCodePoint(n));
    }
    return out.join("");
  }
  const readable = host => host.split(".").map(p => /^xn--/i.test(p) ? punycode(p.slice(4)) || p : p).join(".");

  function makeReport(checkText, data) {
    const copies = new Map(data.copies.map(([c, a]) => [c, a])), names = new Map(data.copies.map(([c, , n]) => [c, n]));
    const pairs = s => new Map(Array.from(s).flatMap((c, i, all) => i % 2 ? [] : [[c, all[i + 1]]]));
    const han = pairs(data.han), rare = pairs(data.rare);
    const check = text => checkText(text, copies, han, rare);

    function why(f) {
      if (f.kind === "address") return `A site address that passes for “${f.reads}”. Its real form is ${f.host}.`;
      if (f.kind === "hidden") return (f.count === 1 ? "A hidden character: " : `${f.count} hidden characters: `) + f.name + ".";
      if (f.kind === "mixed") return f.word === f.reads ? `Mixes ${list(f.scripts.map(script))} letters in one word.` : `Reads as “${f.reads}”, but mixes ${list(f.scripts.map(script))} letters.`;
      if (f.kind === "accent") return `Reads as “${f.reads}”, but with a mark on a letter.`;
      if (f.kind === "joined") return `Uses one character that stands for several letters. Reads as “${f.reads}”.`;
      if (f.kind === "sign") return `Has a sign that passes for “${f.reads}”.`;
      if (f.kind === "ascii" || f.kind === "space") return `Has ${f.name}.`;
      if (f.whole) return `Reads as “${f.reads}”, but every letter is ${list(f.scripts.map(script))}. It could also be a real word.`;
      return `Reads as “${f.reads}”, but some characters are not the ones they look like.`;
    }

    // Each odd character by number and name.
    function describe(f, most = 6) {
      const cs = [...new Set(f.chars || [])];
      const chinese = c => han.get(c) || rare.get(c), old = c => /[\uf900-\ufaff]/.test(c) && c.normalize("NFKC");
      const say = c => chinese(c) ? `${code(c)}, looks like ${chinese(c)} (${code(chinese(c))})` : old(c) ? `${code(c)}, an older duplicate of ${old(c)} (${code(old(c))})` : names.has(c) ? `${code(c)} ${names.get(c)}, looks like “${copies.get(c)}”` : code(c);
      return cs.slice(0, most).map(say).join("; ") + (cs.length > most ? `; and ${cs.length - most} more` : "");
    }

    // A site name on its own, in either form. Gives one finding or null.
    function address(host) {
      const word = readable(host.toLowerCase());
      if (plainText(word)) return null;
            const r = check(word), alerts = r.alerts, found = alerts.length ? alerts : r.words;
      if (!found.length) return null;
      let text = word;
      const at = found.flatMap(f => f.reads ? f.spans.map(([a, b]) => [a, b, f.reads]) : []).sort((x, y) => y[0] - x[0]);
      for (const [a, b, s] of at) text = text.slice(0, a) + s + text.slice(b);
      return { kind: "address", word, reads: text, host, chars: [...new Set(found.flatMap(f => f.chars))], level: alerts.length ? "alert" : "note" };
    }

    // blocks: strings that are read separately, such as lines or paragraphs. Every finding gets places: [[block, start, end], ...].
    // Plain blocks are skipped for speed, but what they say about the language of the whole is kept in a first line.
    function* parts(blocks, all = false) {
      if (!all && blocks.every(plainText)) return;
      const every = (r, make) => { for (const b of blocks) { const m = b.match(r); if (m) return make ? make(m) : m[0]; } return null; };
      const context = [every(/[A-Za-z]{2}/, () => "aa"), every(/[ğĞşŞİ]/), every(/[çÇöÖüÜ]/), every(/[ɛɔʊʋŋɖɣʃʒθðɹʁʔ]/u, () => "ʊ"), every(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u, () => "一")];
      // A letter that no Latin letter resembles shows that the text really is written in that script.
      for (const [s, letters] of [["Cyrillic", /[бджлфщъыэюяБДЖЛФЩЭЮЯ]/u], ["Greek", /[δλξσφψθΔΛΞΣΦΨΘ]/u], ["Armenian", /[աբգդեզէըթժիլխծկձղճմյնշոչպջռվտրցփքֆ]/u], ["Cherokee", null], ["Lisu", null], ["Coptic", null]]) {
        const own = new RegExp(`\\p{Script=${s}}`, "u"), r = letters || own, pure = w => Array.from(w).every(c => !/\p{L}/u.test(c) || own.test(c));
        for (const b of blocks) {
          const m = r.test(b) && Array.from((b.match(/[\p{L}\p{M}\p{Nd}\p{Nl}]+/gu) || []).filter(pure).join("")).find(c => r.test(c) && !copies.has(c));
          if (m) { context.push(m); break; }
        }
      }
      const head = context.filter(Boolean).join(" ") + "\n";
      let text = head, map = [];
      const flush = () => {
        const r = check(text), found = [];
        for (const [level, items] of [["alert", r.alerts], ["note", r.notes], ["word", r.words]]) for (const f of items) {
          const places = f.spans.flatMap(([a, b]) => {
            let lo = 0, hi = map.length - 1;
            while (lo < hi) { const mid = lo + hi + 1 >> 1; if (map[mid].at <= a) lo = mid; else hi = mid - 1; }
            return a < head.length ? [] : [[map[lo].block, a - map[lo].at + map[lo].from, b - map[lo].at + map[lo].from]];
          });
          if (!places.length) continue;
          delete f.spans;
          // The words around it come from its own block, not from the one before or after.
          const [n, a, b] = places[0], near = (from, to) => blocks[n].slice(Math.max(0, from), to).replace(/^[\udc00-\udfff]|[\ud800-\udbff]$|[\p{Default_Ignorable_Code_Point}\p{Cc}]/gu, "");
          if (f.kind === "hidden") f.near = near(a - 24, a).trimStart() + "▯" + near(b, b + 24).trimEnd();
          if (f.kind === "sign" || f.kind === "space") f.word = near(a - 20, b + 20).trim();
          found.push({ ...f, level, places });
        }
        text = head; map = [];
        return found;
      };
      for (let block = 0; block < blocks.length; block++) {
        const b = blocks[block];
        if (!all && plainText(b)) continue;
        if (PUNY.test(b)) for (const m of b.matchAll(/[a-z0-9-]+(?:\.[a-z0-9-]+)*/gi)) {
          if (m[0].length > 253 || !PUNY.test(m[0])) continue;
          const f = address(m[0]);
          if (f) yield [{ ...f, places: [[block, m.index, m.index + m[0].length]] }];
        }
        for (let from = 0; from < b.length;) {
          let to = Math.min(b.length, from + CHUNK);
          if (to < b.length) {  // cut a very long line at a space, or at least not inside a character
            const space = b.slice(from, to).search(/\s\S*$/);
            if (space > CHUNK / 2) to = from + space + 1; else if (/[\ud800-\udbff]/.test(b[to - 1])) to--;
          }
          if (text.length > head.length && text.length + to - from > CHUNK) yield flush();
          map.push({ at: text.length, block, from });
          text += b.slice(from, to) + "\n\n";
          from = to;
        }
      }
      if (map.length) yield flush();
    }

    // The same finding in several places becomes one entry.
    function merge(found) {
      const seen = new Map();
      for (const f of found) {
        const k = [f.level, f.kind, f.word || f.near, f.name, f.message, f.kind === "sign" || f.kind === "space" ? f.chars.join("") : ""].join("|"), old = seen.get(k);
        if (old) old.places.push(...f.places); else seen.set(k, f);
      }
      return [...seen.values()];
    }
    const checkBlocks = (blocks, all) => merge([...parts(blocks, all)].flat());
    return { check, checkBlocks, parts, merge, address, why, describe, copies, han, rare };
  }

  // On a web page many hidden characters are layout: they pad mail previews and allow line breaks. They matter inside a word,
  // when they turn text around, or when they carry a message. Letters styled as 𝗯𝗼𝗹𝗱 or 𝓼𝓬𝓻𝓲𝓹𝓽 are decoration in posts.
  // One styled letter inside a plain word is not decoration.
  const swapped = f => { const n = (f.word.match(/[A-Za-z]/g) || []).length, odd = Array.from(f.word).filter(c => f.chars.includes(c)); return n > 1 && n > odd.length; };
  function calmer(f, before, after) {
    if (f.level !== "alert") return f;
    if (f.kind === "hidden" && !f.message) {
      const inWord = /[\p{L}\p{N}]\p{M}*$/u.test(before) && /^[\p{L}\p{N}]/u.test(after);
      const matters = f.chars.some(c => /[\u202a-\u202e\u2066-\u2069]/.test(c) || c >= "\u{e0000}" && c <= "\u{e007f}") || f.chars.length >= 8 && new Set(f.chars).size > 1 && !/^(.{2,8}?)\1+.{0,7}$/su.test(f.chars.join(""));  // padding repeats
      if (!inWord && !matters) return { ...f, level: "note" };
    }
    if (f.kind === "copy" && f.chars.every(c => /[\u{1d400}-\u{1d7ff}\u24b6-\u24e9\u2102-\u2134\u{1f130}-\u{1f189}]/u.test(c)) && !swapped(f) && !/^[\w-]*(?:\.[a-z0-9]|[@/]|:\/)/i.test(after)) return { ...f, level: "note" };
    // An accent used as an apostrophe is only typing. What matters is what can change an address or a word.
    if (f.kind === "sign" && !/[A-Za-z0-9\/.:@?#&=%\\]/.test(f.reads)) return { ...f, level: "note" };
    return f;
  }

  root.lookalikeReport = { makeReport, calmer, plainText, readable, punycode, code };
  if (typeof module !== "undefined") module.exports = root.lookalikeReport;
})(typeof window === "undefined" ? globalThis : window);
