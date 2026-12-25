"""Write the download zips to dist/: the everyday set, and the larger add-ons."""
import re
import zipfile
from build import ROOT
from build_text import VERSION

D = ROOT / "dist"
SETS = {
    "": [*(p for p in D.glob("LookalikeS*-*.ttf") if not re.search("Plus|CJK", p.name)), *(D / "web").iterdir(), *D.glob("*.html"), D / "LICENSE-Lookalike-Sans-Serif.txt", D / "LICENSE-Lookalike-CJK.txt", D / "coverage.md", D / "missing.txt"],
    "-CJK": [*D.glob("Lookalike*CJK-*.otf"), D / "LICENSE-Lookalike-CJK.txt"],
    "-CJK-rare": [*D.glob("Lookalike*CJK[234]-*.ttf"), D / "LICENSE-Lookalike-CJK-rare.txt"],
    "-Plus": [*D.glob("Lookalike*Plus*.ttf"), D / "LICENSE-Lookalike-Plus.txt"],
}
for name, files in SETS.items():
    path = D / f"Lookalike-{VERSION}{name}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "docs/fonts.md", "README.md")
        for f in sorted(files):
            z.write(f, f.relative_to(D))
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB, {len(zipfile.ZipFile(path).namelist())} files")
