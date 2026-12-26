# Lookalike

**See the Unicode characters that pass for other characters.**

Created by [@jvanschaack](https://github.com/jvanschaack), who built the fonts and every tool here.

![Four fake web addresses. In Arial they look real. In Lookalike the fake letter is cut out of a solid block, and a real Russian word stays plain](docs/images/lookalike-pairs.png)

To you, `paypal.com` and `pаypal.com` are the same. To a computer they are two different addresses, because the first "a" in the second one is a
Russian letter. Unicode has thousands of characters like that. Scam emails, copycat sites and tampered code use them to fool people.

Lookalike makes the fake letter stand out, and leaves real Russian, Greek and other text alone as far as it can.

> **No mark does not mean safe.** Lookalike misses some fakes, and a fake address can also be made of plain English letters, such as `paypa1.com`.

## Letters that fool people

| Looks like | Really is | Code | In a fake |
|---|---|---|---|
| a | Cyrillic а | U+0430 | `аpple.com` |
| c | Cyrillic с | U+0441 | `miсrosoft.com` |
| o | Greek ο | U+03BF | `gοogle.com` |
| o | Armenian օ | U+0585 | `gօogle.com` |
| A | Greek Α | U+0391 | `Αmazon.com` |
| A | Cherokee Ꭺ | U+13AA | `Ꭺmazon.com` |
| l | Roman numeral ⅼ | U+217C | `ⅼinkedin.com` |

The pairs come from Unicode's own [list of confusable characters](https://www.unicode.org/reports/tr39/), and from lists made by comparing drawings.

## Pick a tool

| You want to | Use | What it does |
|---|---|---|
| Check one suspicious message or address | [Paste checker](docs/guide.md#paste-checker) | Names each look-alike in the text you paste |
| Browse and read webmail | [Browser extension](docs/guide.md#browser-extension) | Marks look-alikes on the page and checks where links lead |
| Check messages on your phone | [Android app](docs/guide.md#android-app) | Checks text you select or share from any app |
| Review code, or watch for names that copy yours | [Command line](docs/guide.md#command-line) | Checks files, git changes and lists of domains or user names |
| See look-alikes as you read | [Fonts](docs/guide.md#fonts) | Lookalike Sans and Serif, laid out like Arial and Times New Roman |

The tools check text on your own device and send it nowhere. Get them all on the [Releases](../../releases) page.

If you're not sure which to use, start with the paste checker. It sees the whole text, so it catches more than the fonts do.

## How well it works

| Test | Fonts | Paste checker |
|---|---|---|
| Fakes caught, out of 194 | 154 | 188, 18 of them only as a milder note |
| False alarms in ordinary text | 0.56% of words | 2.3% of paragraphs |

The test set includes some hidden characters as well as look-alikes. The same samples helped tune the rules, so expect somewhat worse results on
new text. The guide has [results on fresh samples](docs/guide.md#how-well-it-works), [which apps the fonts work in](docs/guide.md#where-the-fonts-work)
and [what gets missed](docs/guide.md#known-limits).

This is a prototype: fonts 0.7, tools 0.1.4.

## Help

- **Found a look-alike we miss, or real text marked by mistake?** [Open an issue](../../issues) with the exact text.
- **Want to add a pair or change a rule?** See [Change it](docs/guide.md#change-it).
- **Want to build it?** See [Build it yourself](docs/guide.md#build-it-yourself).

## Credits

[@jvanschaack](https://github.com/jvanschaack) designed and built Lookalike: the fonts, the rules that mark fakes, the paste checker, the browser
extension, the Android app, the command line tool and the tests. [@shotintoeternity](https://github.com/shotintoeternity) had the idea of a font that
shows fakes, and maintains the project.

The fonts are made from other people's open fonts, [listed in the guide](docs/guide.md#license-and-credits). Their authors did not make or endorse Lookalike.

**Related project:** [Symbology](https://github.com/shotintoeternity/symbology), a font for every sign people have used to communicate. It doesn't mark fakes.

## License

- **Fonts:** [SIL Open Font License 1.1](https://openfontlicense.org). Use, change and share them, but do not sell them on their own.
- **Code:** [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), whichever you prefer.
- **Unicode data:** [Unicode License v3](LICENSE-UNICODE).
- **Test text:** from Wikipedia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
