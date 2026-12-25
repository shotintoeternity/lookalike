// node tests/check.test.js   (run scripts/make_check_page.py first)
const fs = require("fs"), path = require("path"), assert = require("assert");
const check = require("../scripts/check.js"), root = path.join(__dirname, "..");
const copies = new Map(Object.entries(JSON.parse(fs.readFileSync(path.join(root, "build/copies.json"), "utf8"))));
const pairs = s => new Map(Array.from(s).flatMap((c, i, all) => i % 2 ? [] : [[c, all[i + 1]]]));
const [han, rare] = JSON.parse(fs.readFileSync(path.join(root, "build/han.json"), "utf8")).map(pairs);
const run = t => check(t, copies, han, rare), verbose = process.argv.includes("-v");
const hide = (t, f) => Array.from(Buffer.from(t)).map(f).join("");

const spoofs = JSON.parse(fs.readFileSync(path.join(root, "build/attacks.json"), "utf8")).filter(a => a.want);
const missed = spoofs.filter(a => { const r = run(a.text); return !(r.alerts.length + r.notes.length + r.words.length); });
const soft = spoofs.filter(a => { const r = run(a.text); return !r.alerts.length && r.notes.length + r.words.length; });
console.log(`${spoofs.length - missed.length} of ${spoofs.length} spoofs reported, ${soft.length} of those only as a note`);
if (verbose) console.log("  missed:", missed.map(a => a.text).join(" | "), "\n  note:", soft.map(a => a.text).join(" | "));

const legit = JSON.parse(fs.readFileSync(path.join(root, "build/legit.json"), "utf8"));
let lines = 0, bad = 0;
for (const [k, v] of Object.entries(legit)) {
  const hits = v.map(t => run(t).alerts).filter(a => a.length);
  lines += v.length; bad += hits.length;
  if (verbose && hits.length / v.length > .03) console.log(`  ${k}: ${hits.length} of ${v.length}`, hits.slice(0, 5).map(h => h.map(x => x.word || x.name).slice(0, 3).join(",")).join(" | "));
}
console.log(`${bad} of ${lines} ordinary paragraphs raise an alert (${(100 * bad / lines).toFixed(1)}%)`);

const tag = t => hide(t, b => String.fromCodePoint(0xe0000 + b)), vs = t => hide(t, b => String.fromCodePoint(b < 16 ? 0xfe00 + b : 0xe0100 + b - 16));
const bits = t => hide(t, b => b.toString(2).padStart(8, "0").replace(/0/g, "\u200b").replace(/1/g, "\u200c"));
for (const f of [tag, vs, bits]) assert.equal(run("Hi" + f("send the file") + " there").alerts[0].message, "send the file");
for (const t of ["paypal.com", "👨‍👩‍👧 ❤️ 1️⃣ 🏴\u{e0067}\u{e0062}\u{e0065}\u{e006e}\u{e0067}\u{e007f}", "می‌خواهم", "क्‍ष", "\ufeffHello", "Tiếng Việt", "日本語のAPI", "https://example.com/a?b=c", "“Quotes” – and—dashes…"])
  assert.deepEqual([run(t).alerts.length, run(t).notes.length], [0, 0], t);
assert.equal(run("https://google.com@evil.com/").links[0].host, "evil.com");
assert(run("https://google.com@evil.com/").links[0].login);
assert.equal(run("pay\u200bpal").alerts[0].kind, "hidden");
for (const [t, reads] of [["中国⼈民银行", "中国人民银行"], ["⽇本銀行", "日本銀行"], ["付款给士𠔊", "付款给士兵"], ["\u{2f804}好", "你好"], ["\u2ed1城", "長城"], ["2026年12\u2f49", "月"], ["残り3\u2f47", "日"], ["サーバー\u2f08", "サーバー人"], ["\u2f2f\u2f8f", "工行"], ["上海\u3196", "上海上"], ["二\u3038一", "二十一"], ["二\u31e3二六", "二〇二六"], ["\u{28ef0}先生", "陳先生"], ["\u2f42部科学省", "文部科学省"], ["\u2f24部分银行", "大部分银行"]]) {
  assert.equal(run(t).alerts.length, 1, t);
  assert.equal(run(t).alerts[0].reads, reads);
}
for (const t of ["部首 ⼈", "音\uf914", "\ufa19田さん", "\u{20bb7}野家", "王\u{2123c}", "\u2ee3字旁的字", "\u2f08\u2f09\u2f0a", "\u2f08部的字", "王\u{2ede9}"]) assert.deepEqual([run(t).alerts.length, run(t).notes.length], [0, 1], t);
const out = t => Array.from(t).map(c => String.fromCodePoint(0x1ccd6 + c.charCodeAt(0) - 65)).join("");
for (const t of [out("PAYPAL") + ".", out("PAYPAL") + ", now", "验证码" + out("LOGIN"), "℮bay.com", "∣inkedin.com", "⍺pple", "paypa丨.com", "pay丨pal", "goog〡e.com", "\u{1df71}ohn", "fr\u{1df5d}nd", "𐊡𐊫𐊠.com హలో", "𐊡𐊫𐊠 login ㄅ", "丨inkedin.com", "ㅣogin", "$৪০", "€৪০", "Pay $৪০ now"]) assert.equal(run(t).alerts.length, 1, t);
for (const t of ["5′-UTR", "5′10″", "ratio 3∶1", "500 g ℮", "iPhone丨Apple", "NBA丨湖人", "\u{16d54}\u{16d5a} \u{16d71}\u{16d70} \u{16d57}", "\u{118d0}\u{118d1} \u{118c1}\u{118c2}", "¡Booking.com te ofrece", "│github.com/foo│", "देखें।www.example.com",
  "docker丨kubernetes 教程", "naver blogㅣkakao", "blog.naver.comㅣnews", "丨www.a.com", "謝謝 (ㄒㄧㄝˋ ㄒㄧㄝ˙)", "ㄇㄚˇ", "৪০", "৳৪০", "₹४०", "৪০%", "$৪০ টাকা", "名古屋城的金\u{29f87}"]) assert.equal(run(t).alerts.length, 0, t);
for (const [t, reads] of [["中国\u{3d068}先生", "中国王先生"], ["\u{3d119}国.com", "中国"], ["pay\u{3fb7a}", "X"]]) assert.equal(run(t).alerts[0]?.reads, reads, t);
for (const t of ["\u{3d002}\u{3d068}\u{3d015}", "𓅓𓂂 𓆑𓏏", "𓇓𓏏𓊖𓏏𓌍 𓂂𓏏 𓅓𓆑", "𓆑𓏏\u{13404} 𓎆𓏺", "𓆑𓏏\u{1342b}", "𓆑𓏏\u{143df}𓈖", "𓂂\u{13430}𓈖𓆑", "\u{13437}𓂂\u{13430}𓈖\u{13438}"]) assert.equal(run(t).alerts.length, 0, t);
for (const t of ["\u{3d002}\u{3d068}\u{3d015}，\u{3d003}\u{3d011}。", "\u{3d002}\n\u{3d000}\u{3d007}\n\u{3d015}", "𓎆𓎆𓏺𓏺", "The number 𓎆𓏺 is eleven.", "The sign 𓂂 means grain.", "(𓏤)", "𓆑 3𓏺"]) assert.equal(run(t).alerts.length, 0, t);
for (const t of ["\u{3d119}\u{3d003}\u{3ddbf}\u{3f859}\u{3d068}.com", "https://\u{3d068}\u{3d002}.com", "\u{3d068}.com", "𓂂𓂂.com", "g\u{133f8}ogle", "paypa\u{13ec1}", "g\u{133f8}ogle 𓀀𓂀"]) assert(run(t).alerts.length, t);
for (const t of ["brav\u0117.com", "l\u0119dg\u0117r.com", "ns1.a\u0257obe.com", "@v\u0335isa_rewards", "https://account.booking.com\u3093detail\u3093x.evil.com/en", "微\u200d信安全中心", "Y\u00adou\u00adr P\u00adassword", "int total = 0\u037e\nfor", "if (env\u01c3= 1)", "server\ua789 0.0.0.0"]) assert(run(t).alerts.length, t);
for (const t of ["münchen.de", "Citroën, Nestlé, Škoda", "www.société.fr", "/ɑ/ as in father", "x ∈ ℝ", "E = hν, λ = c/ν", "Ѕидот е висок, а ѕверот спие.", "kırmızıbalık_34", "Τι είναι αυτό\u037e", "ダイエット口コミ", "コミュニケーション力アップ", "Silben\u00adtrennung und Donau\u00addampf\u00adschiff"]) assert.equal(run(t).alerts.length, 0, t);
console.log("fixed cases passed");
