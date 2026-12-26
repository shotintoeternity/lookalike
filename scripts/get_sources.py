"""Download the open fonts and Unicode files the build starts from into sources/ (about 315 MB).

Every file is listed in sources/sources.json with its address and SHA-256. A file that does not match is not kept.
Files that are already there and match are left alone, so the script can be run again after a failure.

  get_sources.py unicode    only the files under sources/unicode/
"""
import hashlib, io, json, pathlib, sys, tarfile, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

SOURCES = pathlib.Path(__file__).resolve().parent.parent / "sources"


def fetch(url):
    for wait in (2, 6, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "font-build"}), timeout=120) as r:
                return r.read()
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def matches(data, entry):
    return hashlib.sha256(data).hexdigest() == entry["sha256"]


def get(job):
    """One address and the files that come from it."""
    url, entries = job
    try:
        wanted = [e for e in entries if not (SOURCES / e["path"]).exists() or not matches((SOURCES / e["path"]).read_bytes(), e)]
        data = fetch(url) if wanted else None
        for e in wanted:
            part = zipfile.ZipFile(io.BytesIO(data)).read(e["member"]) if "member" in e else data
            if not matches(part, e):
                return f"{e['path']}: the download differs from the listed SHA-256 ({url})"
            path = SOURCES / e["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(part)
        for e in entries:
            if "unpack" in e:
                archive, out = SOURCES / e["path"], SOURCES / e["unpack"]
                if archive.suffix == ".zip":
                    zipfile.ZipFile(archive).extractall(out)
                else:
                    tarfile.open(archive).extractall(out, filter="data")
    except Exception as error:
        return f"{url}: {error}"


if __name__ == "__main__":
    jobs = {}
    for entry in json.loads((SOURCES / "sources.json").read_text("utf-8")):
        if entry["path"].startswith(tuple(sys.argv[1:]) or ""):
            jobs.setdefault(entry["url"], []).append(entry)
    with ThreadPoolExecutor(8) as pool:
        failed = [f for f in pool.map(get, jobs.items()) if f]
    print(f"{sum(map(len, jobs.values()))} files listed, {len(failed)} addresses failed", *failed, sep="\n")
    sys.exit(bool(failed))
