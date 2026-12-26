"""Make everything the tests on GitHub's machines need, from the fonts and tools of a release.

  prepare.py folder    the folder holds Lookalike-*.zip and lookalike-extension-chrome-*.zip

The checker, the extension and the test pages come from this copy of the repository. Only the fonts and the tables of
Chinese characters, which take the full set of source fonts to make, come from the release.
"""
import json, subprocess, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def one(pattern):
    found = [p for p in Path(sys.argv[1]).glob(pattern)]
    assert len(found) == 1, f"{pattern}: {found}"
    return zipfile.ZipFile(found[0])


if __name__ == "__main__":
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    one("Lookalike-[0-9]*.zip").extractall(ROOT / "dist")
    text = json.loads(one("lookalike-extension-chrome-*.zip").read("data.js").decode().split("=", 1)[1].strip().rstrip(";"))
    (build / "check-data.json").write_text(text, "utf-8")
    data = json.loads(text)
    (build / "copies.json").write_text(json.dumps({c: a for c, a, _ in data["copies"]}, ensure_ascii=False), "utf-8")
    (build / "han.json").write_text(json.dumps([data["han"], data["rare"]]), "utf-8")
    jobs = [subprocess.Popen([sys.executable, str(ROOT / j[0]), *j[1:]]) for j in (
        ["tests/samples.py"], ["scripts/make_tools.py"], ["scripts/make_check_page.py", "page"], ["tests/device/make.py"], ["tests/engine/make.py", str(build / "engine")])]
    sys.exit(any([j.wait() for j in jobs]))
