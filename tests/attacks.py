"""Spoofs. [..] marks the characters that ought to show a block. (id, class, text)"""

A = [
# --- run context: lookalike words beside real words of their own script
("c1","word beside native word","Войти в [аррӏе] сегодня"),
("c2","word beside native word","Ваш банк [раураӏ] поддержка"),
("c3","word beside native word","Поддержка [раураӏ], звоните"),
("c4","word beside native word","Новый сайт: [ѕсоре] уже открыт"),
("c5","word beside native word","Компания «[ѕсоре]» сообщает"),
("c6","word beside native word","Служба [аррӏе]"),
("c7","word beside native word","[аррӏе] поддержка"),
("c8","word beside native word","Κάντε είσοδο στο [ΑΜΑΖΟΝ] τώρα"),
("c9","word beside native word","Η εταιρεία [ΝΙΚΟΝ] σας καλεί"),
("c10","word beside native word","вход в [ВВС] сейчас"),
("c11","word beside native word","наш сайт [сһаѕе] банк"),
("c12","word beside native word","почта [уаһоо] работает"),
("c13","word beside native word","մուտք [ցօօցս] հիմա"),
# --- one native letter inside the word clears the rest
("n1","near-lookalike native letter","[ԝһа]т[ѕарр]"),
("n2","near-lookalike native letter","[ьіпапсе]"),
("n3","near-lookalike native letter","[гоЬіп]"),
("n4","near-lookalike native letter","[іпѕта]"),
("n5","near-lookalike native letter","[ассоцпт].com"),
("n6","near-lookalike native letter","[ассеѕѕ]г"),
("n7","near-lookalike native letter","[ѕсоге].com"),
("n8","near-lookalike native letter","[ѵіѕа-ѕесuге]"),
("n9","near-lookalike native letter","[сгурто]"),
("n10","near-lookalike native letter","[ΑΜΑΖΟΝ]Ͱ"),
("n11","near-lookalike native letter","[ρауραl]"),
("n12","near-lookalike native letter","[һоѕт]"),
("n13","near-lookalike native letter","[ѕкуре]͵"),
("n14","near-lookalike native letter","[ѕһор]҂"),
("n15","near-lookalike native letter","[пікое]"),
("n16","near-lookalike native letter","[рауІраӏ] ꙋ"),
# --- tiny native helper letters touching the word
("h1","helper letter beside the word","ՙ[օոսհ]"),
("h2","helper letter beside the word","ͺ[νοικ]"),
("h3","helper letter beside the word","ʹ[νοικ]"),
# --- mixed scripts
("m1","mixed scripts","p[а]ypal.com"), ("m2","mixed scripts","micros[ο]ft"), ("m3","mixed scripts","[раура]l.com"), ("m4","mixed scripts","g[оο]gle"), ("m5","mixed scripts","[ΑМΑΖОΝ]"),
("m6","mixed scripts","vis[а] привет"), ("m7","mixed scripts","VIS[А] карта"), ("m8","mixed scripts","привет [а]pple"), ("m9","mixed scripts","bitc[о]in и деньги"), ("m10","mixed scripts","m[еtа] і інше"), ("m11","mixed scripts","GO[ОО]LE и т"),
# --- punctuation, digits, length, joiners
("p1","punctuation and length","[аррӏе].com"), ("p2","punctuation and length","(раураӏ)".replace("раураӏ","[раураӏ]")), ("p3","punctuation and length","[ѕсоре]-[ассеѕѕ]"), ("p4","punctuation and length","123[раураӏ]456"),
("p5","punctuation and length","открыть [аррӏе].com"), ("p6","punctuation and length","привет, [аррӏе], пока"), ("p7","punctuation and length","да [рораесерохраѕѕ] да"), ("p8","punctuation and length","да [а]\u200d[рр]\u200d[ӏе] да"), ("p9","punctuation and length","да ([аррӏе]) да"), ("p10","punctuation and length","в [аррӏе]! Да"),
# --- Latin run lookalikes the font does not list
("l1","unlisted Latin","paypa[Ɩ].com"), ("l2","unlisted Latin","app[Ɩ]e"), ("l3","unlisted Latin","[\u212a]raken"), ("l4","unlisted Latin","[ǉ]ubljana.net"), ("l5","unlisted Latin","of[ﬁ]ce"), ("l6","unlisted Latin","twitte[ꭇ].com"), ("l7","unlisted Latin","m[ᴜ]sk"),
("l8","unlisted Latin","p[ɑ]yp[ɑ]l"), ("l9","unlisted Latin","m[ı]crosoft"), ("l10","unlisted Latin","fu[ꜱ]e"), ("l11","unlisted Latin","[ᴅ]ell"), ("l12","unlisted Latin","na[ĳ].com"), ("l13","unlisted Latin","[ﬂ]ickr"), ("l14","unlisted Latin","D[ᴇ]LL"),
# --- unlisted scripts
("s1","unlisted script","[ꓮꓑꓑꓡꓰ]"), ("s2","unlisted script","[ꓐꓐꓚ]"), ("s3","unlisted script","go[ⲟ]gle"), ("s4","unlisted script","P[𐓂]RTAL"), ("s5","unlisted script","g[𐐬]ogle"), ("s6","unlisted script","ᗪELL".replace("ᗪ","[ᗪ]")), ("s7","unlisted script","go[໐]gle"), ("s8","unlisted script","go[ഠ]gle"), ("s9","unlisted script","A[ᒪ]L"), ("s10","unlisted script","ba[ท]k"), ("s11","unlisted script","go[ჿ]gle"), ("s12","unlisted script","[ⴭ]oom"), ("s13","unlisted script","go[ס]gle"), ("s14","unlisted script","go[ہ]gle"), ("s15","unlisted script","app[ا]e"), ("s16","unlisted script","go[ଠ]gle"), ("s17","unlisted script","go[ⲟ]g[ⳑ]e"), ("s18","unlisted script","[ⵏ]BM"),
# --- digits
("d1","digits","[З]65.com"), ("d2","digits","1[๐]0"), ("d3","digits","10[߀]"), ("d4","digits","[٥]"), ("d5","digits","2[᧐]2[᧐]"), ("d6","digits","[৪]8"), ("d7","digits","Office [З]65"), ("d8","digits","ч[З]"),
# --- punctuation lookalikes
("u1","punctuation lookalike","https[׃]//"), ("u2","punctuation lookalike","https[ː]//"), ("u3","punctuation lookalike","https[։]//"), ("u4","punctuation lookalike","google.com[⧸]a.evil.com"), ("u5","punctuation lookalike","google.com[╱]a.evil.com"), ("u6","punctuation lookalike","google[ꓸ]com"), ("u7","punctuation lookalike","my[‑]bank.com"), ("u8","punctuation lookalike","my[⁃]bank.com"), ("u9","punctuation lookalike","google[܂]com"), ("u10","punctuation lookalike","google[٠]com"), ("u11","punctuation lookalike","a[\u037e]b"), ("u12","punctuation lookalike","my[−]bank.com"), ("u13","punctuation lookalike","google.com[∕]a"), ("u14","punctuation lookalike","my[‐]bank"), ("u15","punctuation lookalike","my[˗]bank.com"), ("u16","punctuation lookalike","google.com[⟋]a.evil.com"),
# --- hidden characters
("i1","hidden character","pay[\u200c]pal"), ("i2","hidden character","pay[\u200d]pal"), ("i3","hidden character","pay[\u00ad]pal"), ("i4","hidden character","pay[\u200e]pal"), ("i5","hidden character","pay[\u200f]pal"), ("i6","hidden character","pay[\u206a]pal"), ("i7","hidden character","pay[\ufe0e]pal"), ("i8","hidden character","pay[\U000e0101]pal"), ("i9","hidden character","pay[\u180b]pal"), ("i10","hidden character","pay[\u061c]pal"), ("i11","hidden character","pay[\u17b4]pal"), ("i12","hidden character","pay[\u200b]pal"), ("i13","hidden character","مرحبا[\u202e]gpj.exe"), ("i14","hidden character","ไทย[\u202e]gpj.exe"), ("i15","hidden character","file[\u202e]gpj.exe"), ("i16","hidden character","pay[\U0001d173]pal"),
# --- combining marks and sequences
("k1","combining mark","[ı̇]n"), ("k2","combining mark","i[̇]n"), 
# --- fullwidth and spaces
("w1","fullwidth alone","[ｐａｙｐａｌ]"), ("w2","fullwidth alone","[ｐａｙｐａｌ].com"), ("w3","fullwidth alone","１２３"),
("b1","space","pay[\u2009]pal"), ("b2","space","a[\u2800]b"), ("b3","space","a[\u3000]b"), ("b4","space","a[\u00a0]b"),
# --- plain ASCII sequences (no font mark possible per character; needs a ligature rule)
("a1","ASCII sequence","rnicrosoft.com"), ("a2","ASCII sequence","vvikipedia.org"), ("a3","ASCII sequence","cloclc.com"), ("a4","ASCII sequence","paypaI.com"), ("a5","ASCII sequence","g00gle.com"),
# --- aimed at the proposed rules
("r1","aimed at new rules","наш [рау] банк"),("r2","aimed at new rules","Şifreniz: m[ı]crosoft hesabı"),("r3","aimed at new rules","Kılıç, tw[ı]tter girişi"),("r4","aimed at new rules","medi[α] player"),("r5","aimed at new rules","OPE[С] и другие"),("r6","aimed at new rules","[О]racle и другие"),("r7","aimed at new rules","visit [аррӏе]-банк"),("r8","aimed at new rules","[рау] банк"),("r9","aimed at new rules","V[ӏ]SA цена"),("r10","aimed at new rules","(открыть [арех])"),("r11","aimed at new rules","в [ѕеа] да"),("r12","aimed at new rules","купить [Хе]r[ох]"),
# --- found by reviewers of 0.4
("v1","review of 0.4","l[оса]lhost"), ("v2","review of 0.4","[р]r[осе]ss.exe"), ("v3","review of 0.4","v[оса]l"), ("v4","review of 0.4","t[оке]n"), ("v5","review of 0.4","[НЕА]R"), ("v6","review of 0.4","go[סס]gle"), ("v7","review of 0.4","go[໐໐]gle"), ("v8","review of 0.4","go[ჿჿ]gle"), ("v9","review of 0.4","amazo[ᥒ].com"), ("v10","review of 0.4","yo[ᥙ]tube"), ("v11","review of 0.4","fa[ᥴ]ebook"), ("v12","review of 0.4","paypal[ᱹ]com"), ("v13","review of 0.4","[ƅ]ank"), ("v14","review of 0.4","[𝚨𝚳𝚨𝚭𝚶𝚴]"), ("v15","review of 0.4","ama[ꮓ]on"), ("v16","review of 0.4","se[ꮯ]ure"), ("v17","review of 0.4","[ꮩ]isa"), ("v18","review of 0.4","file[ꓸ]txt"), ("v19","review of 0.4","https[ꓽ]//"), ("v20","review of 0.4","[КІА]"), ("v21","review of 0.4","go[ө]gle"), ("v22","review of 0.4","go[ѳ]gle"), ("v23","review of 0.4","1[\u200d]00"), ("v24","review of 0.4","admin[\u200d].com"), ("v25","review of 0.4","при[\u200d]вет"), ("v26","review of 0.4","a[\U000e0200]b"), ("v27","review of 0.4","a[\u2065]b"), ("v28","review of 0.4","Сервис [О]2 связь"), ("v29","review of 0.4","Vis[а] также"), ("v30","review of 0.4","eBa[у] меня"), ("v31","review of 0.4","Faceboo[к] не работает"), ("v32","review of 0.4","disk[с] 5 файлов"), ("v33","review of 0.4","[Κα]iser"), ("v34","review of 0.4","[ΤΟΥ]OTA"), ("v35","review of 0.4","[Ја]sk"), ("v36","review of 0.4","Войдите на [ок].ru"), ("v37","review of 0.4","Войдите на [х].com"), ("v38","review of 0.4","Offi[се] доступен"), ("v39","review of 0.4","Cis[со] работает"), ("v40","review of 0.4","go[၀]gle"),
# --- characters that are new in 0.5
("new1","new in 0.5",'[\U0001cce5\U0001ccd6\U0001ccee\U0001cce5\U0001ccd6\U0001cce1]'), ("new2","new in 0.5",'go[\U0001e5f1\U0001e5f1]gle'), ("new3","new in 0.5",'go[\U00011de0]gle'), ("new4","new in 0.5",'am[\U0001df5a]zon'), ("new5","new in 0.5",'paypa[\U00016d63]'), ("new6","new in 0.5",'[\U00010956]aypal'), ("new7","new in 0.5",'[\U00016132]isco'), ("new8","new in 0.5",'google.com[\U0001fbd6]a.evil.com'), ("new9","new in 0.5",'mi[\U00016132]rosoft'),
]


def parse(marked):
    """-> plain text, indexes that ought to be marked"""
    text, want, inside = "", set(), False
    for ch in marked:
        if ch in "[]":
            inside = ch == "["
        else:
            if inside:
                want.add(len(text))
            text += ch
    return text, want
