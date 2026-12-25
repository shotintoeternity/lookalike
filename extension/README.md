# Lookalike check, browser extension 0.1

Marks letters that pass for other letters, and hidden characters, on the pages and webmail you read.

- **Red block:** a letter that is not the one it looks like, or a link or form whose real address passes for another.
- **Yellow:** the letters on both sides of a hidden character.
- **Number on the button:** how many things to look at closely. Click the button to see what each one is.

No mark is not proof that a page is safe. A plain English address can still be a fake.

## Install

Chrome or Edge (119 or newer):

1. Unpack `lookalike-extension-chrome` into a folder you will keep.
2. Open `chrome://extensions` or `edge://extensions` and turn on Developer mode.
3. Choose Load unpacked and pick the folder.
4. Reload pages that were already open.

Firefox (140 or newer): open `about:debugging#/runtime/this-firefox`, choose Load Temporary Add-on and pick
the `lookalike-extension-firefox` zip. Firefox removes it when it closes, because the add-on is not signed by Mozilla yet.

## Privacy

It has to read the text of every page to check it. It keeps nothing about pages, makes no network requests, and loads no code
from outside. The only thing it saves is which sites you turned it off for. The page itself is not changed, only painted over.

## What it does not see

- Text in pictures, videos and PDF files, and what you type into boxes.
- Browser pages and extension stores, where no extension may run.
- Pages longer than about 400,000 unusual characters, after that point. The button says so.
- Plain tricks such as rn for m or a zero for an o.
- Text that a page's styles add before or after an element.

A page made to deceive can detect the marks or paint over them. The list behind the button is out of its reach.

## License

MIT or Apache License 2.0, whichever you prefer. The character data is made from Unicode data, under the Unicode License v3.
The font that comes with it is under the SIL Open Font License 1.1.
