#!/usr/bin/env python3
"""Check the actual hosting folder and ZIP against the current source app."""

import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlsplit
import zipfile

from build_phone_site import ARCHIVE, OUTPUT, REPORT, SOURCE, data_script, referenced_assets


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attributes):
        for name, value in attributes:
            if name in ("href", "src") and value:
                parsed = urlsplit(value)
                if not parsed.scheme and not parsed.netloc and parsed.path:
                    self.paths.append(unquote(parsed.path))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    files = sorted(path.relative_to(OUTPUT).as_posix() for path in OUTPUT.rglob("*") if path.is_file())
    assert len(files) == report["files"]
    assert sum((OUTPUT / name).stat().st_size for name in files) == report["outputBytes"]
    assert ARCHIVE.stat().st_size == report["zipBytes"]
    for name, expected in report["sourceHashes"].items():
        assert digest(SOURCE / name) == expected, f"Build is stale: {name}"

    links = Links()
    links.feed((OUTPUT / "index.html").read_text(encoding="utf-8"))
    assert all((OUTPUT / name).is_file() for name in links.paths), "Broken entry-page link"
    for name in [report["styles"], report["preparation"], report["simulation"], *report["media"].values()]:
        path = OUTPUT / name
        assert path.is_file(), f"Missing deployment asset: {name}"
        assert path.stem.rsplit(".", 1)[-1] == digest(path)[:12], f"Incorrect asset fingerprint: {name}"
    for original, deployed in report["media"].items():
        assert (OUTPUT / deployed).stat().st_size <= (SOURCE / original).stat().st_size
        if original.endswith(".m4a"):
            assert digest(OUTPUT / deployed) == digest(SOURCE / original), f"Audio was changed: {original}"
    expected_media = set(referenced_assets(data_script("data/typed_papers.js")[1])) | set(referenced_assets(data_script("data/listening.js")[1]))
    assert set(report["media"]) == expected_media, "Deployment media differs from current app"
    assert report["audioClips"] == sum(name.endswith(".m4a") for name in expected_media)
    assert report["images"] == sum(name.endswith(".webp") for name in expected_media)
    assert set(report["minification"]) == {"index.html", report["styles"], report["preparation"], report["simulation"]}
    for name, sizes in report["minification"].items():
        assert (OUTPUT / name).stat().st_size == sizes["outputBytes"], f"Minification report mismatch: {name}"
        assert 0 < sizes["outputBytes"] < sizes["inputBytes"], f"No minification savings: {name}"
    assert len(list((OUTPUT / "assets").glob("*.js"))) == 2
    assert len(list((OUTPUT / "assets").glob("*.css"))) == 1
    assert not (OUTPUT / "tools").exists()
    assert not (OUTPUT / "design-directions.html").exists()
    for name in (report["preparation"], report["simulation"]):
        subprocess.run(["node", "--check", str(OUTPUT / name)], check=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == files
        for name in files:
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest(OUTPUT / name), f"ZIP mismatch: {name}"
    print(f"OK: {len(files)} hosting files; ZIP matches the folder and current app source.")
    print(f"OK: {report['audioClips']} unchanged audio clips, {report['images']} optimized images, 2 minified JS bundles, 1 CSS bundle and valid asset fingerprints.")


if __name__ == "__main__":
    main()
