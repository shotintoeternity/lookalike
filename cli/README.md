# lookalike, command-line checker 0.1

Finds letters that pass for other letters, and hidden characters, in files, git changes and lists of names.
One file, `lookalike.js`. It needs Node 18 or newer, nothing else, and never uses the network.

    node lookalike.js src docs                 files and folders
    type mail.txt | node lookalike.js          standard input
    node lookalike.js --staged                 only lines added in the next commit
    node lookalike.js --diff origin/main...HEAD
    node lookalike.js --names --protect ours.txt new-domains.txt

Exit code: 0 nothing found, 1 something found, 2 something could not be checked. Finding nothing is not proof that a text is safe.

## Names and domains

`--names` reads each line as one site, address or user name, and also reads the `xn--` form. With `--protect`, it also reports
names that pass for one of yours: `paypa1.com`, `secure-paypaI.net`, `rnicrosoft.com`. Put one name on each line of that file.

## Stop a commit or a pull request

Copy `pre-commit` to `.git/hooks/pre-commit` and set the path in it. In GitHub Actions:

    - uses: actions/checkout@v4
      with: { fetch-depth: 0 }
    - run: node tools/lookalike.js --diff origin/${{ github.base_ref }}...HEAD

`--format sarif` writes a report that code scanning tools can read, and `--format json` one for your own scripts.

## Accept what is fine

Put it in `.lookalike-allow` in the folder you run from, or name another file with `--allow`:

    # a word, a character, or files
    хост
    U+200B
    path: src/locales/**

A pull request can change this file too, so read changes to it with care.

## Good to know

- `--notes` also shows what is probably harmless.
- Files with a zero byte near the start count as binary and are skipped. So are `.git` and `node_modules` inside a folder.
- Text must be UTF-8, or UTF-16 with a byte order mark.
- A single carriage return, which can hide the start of a line in a terminal, is not reported.
- With a subdomain on the protect list, such as `mail.google.com`, the names compared are the whole name and `google`.
- In reports, a fake letter stands in brackets and a hidden character is written out, as in `p[а]ypal` and `ad<U+200B>min`.

## License

MIT or Apache License 2.0, whichever you prefer. The character data is made from Unicode data, under the Unicode License v3.
