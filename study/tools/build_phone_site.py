#!/usr/bin/env python3
"""Build the current app into a minified, self-contained static hosting upload."""

from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


SOURCE = Path(__file__).resolve().parents[1]
OUTPUT = SOURCE.parent / "telc-b1-upload"
ARCHIVE = OUTPUT.with_suffix(".zip")
REPORT = SOURCE.parent / "telc-b1-upload.build.json"
MARKER = ".generated-telc-upload"
TOOLS = Path(__file__).resolve().parent
SIMULATION_FILES = ["data/typed_papers.js", "data/card_text.js", "data/listening.js", "simulator.js"]
RUNTIME_FILES = ["index.html", "style.css", "card-deck.css", "data/vocab.js", "app.js", *SIMULATION_FILES]


def data_script(path):
    content = (SOURCE / path).read_text(encoding="utf-8")
    match = re.search(r"\bwindow\.(\w+)\s*=\s*(.+);\s*$", content, re.S)
    if not match:
        raise ValueError(f"Cannot read generated data: {path}")
    return match[1], json.loads(match[2])


def referenced_assets(value):
    if isinstance(value, dict):
        for child in value.values():
            yield from referenced_assets(child)
    elif isinstance(value, list):
        for child in value:
            yield from referenced_assets(child)
    elif isinstance(value, str) and value.startswith("resources/"):
        yield value


def replace_assets(value, replacements):
    if isinstance(value, dict):
        return {replacements.get(key, key): replace_assets(child, replacements) for key, child in value.items()}
    if isinstance(value, list):
        return [replace_assets(child, replacements) for child in value]
    if isinstance(value, str):
        return replacements.get(value, value)
    return value


def fingerprint(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    target = path.with_name(f"{path.stem}.{digest}{path.suffix}")
    path.rename(target)
    return target


def minified_asset(destination, name, content, metrics):
    path = destination / "assets" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    subprocess.run(["node", str(TOOLS / "minify_site.cjs"), str(path)], check=True)
    output_bytes = path.stat().st_size
    deployed = fingerprint(path).relative_to(destination).as_posix()
    metrics[deployed] = {"inputBytes": len(content.encode("utf-8")), "outputBytes": output_bytes}
    return deployed


def build_media(destination, name):
    source = SOURCE / name
    target = destination / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix == ".webp":
        subprocess.run([
            "cwebp", "-quiet", "-q", "76", "-m", "6", str(source), "-o", str(target),
        ], check=True)
        if target.stat().st_size >= source.stat().st_size:
            shutil.copyfile(source, target)
    else:
        shutil.copyfile(source, target)
    return name, fingerprint(target).relative_to(destination).as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-content-check", action="store_true",
                        help="Run only the build; CI validates content in its parallel Tests job")
    args = parser.parse_args()
    if OUTPUT.exists() and not (OUTPUT / MARKER).is_file():
        raise SystemExit(f"Refusing to replace an existing unmanaged folder: {OUTPUT}")
    if not args.skip_content_check:
        subprocess.run(["python3", str(TOOLS / "check_study.py"), "--runtime-only"], check=True)
    datasets = {path: data_script(path) for path in ["data/vocab.js", *SIMULATION_FILES[:-1]]}
    media = sorted(set(referenced_assets(datasets["data/typed_papers.js"][1]))
                   | set(referenced_assets(datasets["data/listening.js"][1])))
    inputs = sorted(set(RUNTIME_FILES) | set(media))
    missing = [name for name in inputs if not (SOURCE / name).is_file()]
    if missing:
        raise SystemExit(f"Missing app files: {', '.join(missing)}")
    source_hashes = {name: hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() for name in inputs}

    with tempfile.TemporaryDirectory(prefix=".telc-b1-build-", dir=SOURCE.parent) as temporary:
        staging = Path(temporary) / "site"
        staging.mkdir()
        with ThreadPoolExecutor(max_workers=4) as pool:
            replacements = dict(pool.map(lambda name: build_media(staging, name), media))

        def generated(path):
            variable, data = datasets[path]
            return f"window.{variable}=" + json.dumps(replace_assets(data, replacements), ensure_ascii=False, separators=(",", ":")) + ";\n"

        minification = {}
        simulation = minified_asset(staging, "simulation.js", "\n;\n".join([
            *(generated(path) for path in SIMULATION_FILES[:-1]),
            (SOURCE / "simulator.js").read_text(encoding="utf-8"),
        ]), minification)
        styles = minified_asset(staging, "app.css", "\n".join((SOURCE / name).read_text(encoding="utf-8") for name in ["style.css", "card-deck.css"]), minification)
        preparation = (SOURCE / "app.js").read_text(encoding="utf-8")
        loader = re.search(r"simulationLoad = (\[[^\]]+\])\.reduce", preparation)
        if not loader or json.loads(loader[1]) != SIMULATION_FILES:
            raise ValueError("Simulation loader changed; update the deployment bundler")
        preparation = preparation[:loader.start(1)] + json.dumps([simulation]) + preparation[loader.end(1):]
        preparation, count = re.subn(r"script\.src = `\$\{src\}\?v=[^`]+`;", "script.src = src;", preparation)
        if count != 1:
            raise ValueError("Cannot update the simulation script URL")
        main_script = minified_asset(staging, "preparation.js", generated("data/vocab.js") + "\n;\n" + preparation, minification)

        html = (SOURCE / "index.html").read_text(encoding="utf-8")
        html, css_count = re.subn(r'<link rel="stylesheet" href="(?:style\.css|card-deck\.css)(?:\?[^\"]*)?">\s*', "", html)
        html, js_count = re.subn(r'<script src="(?:data/vocab\.js|app\.js)(?:\?[^\"]*)?" defer></script>\s*', "", html)
        if (css_count, js_count) != (2, 2):
            raise ValueError("App entry points changed; update the deployment bundler")
        html = html.replace("</head>", f'<link rel="stylesheet" href="{styles}">\n<script src="{main_script}" defer></script>\n</head>')
        index = staging / "index.html"
        index.write_text(html, encoding="utf-8")
        subprocess.run(["node", str(TOOLS / "minify_site.cjs"), str(index)], check=True)
        minification["index.html"] = {"inputBytes": len(html.encode("utf-8")), "outputBytes": index.stat().st_size}
        (staging / "_headers").write_text(
            "/\n  Cache-Control: public, max-age=0, must-revalidate\n"
            "/index.html\n  Cache-Control: public, max-age=0, must-revalidate\n"
            "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n"
            "/resources/*\n  Cache-Control: public, max-age=31536000, immutable\n",
            encoding="utf-8",
        )
        (staging / MARKER).write_text("Built by study/tools/build_phone_site.py\n", encoding="utf-8")
        files = sorted(path for path in staging.rglob("*") if path.is_file())
        archive_path = Path(temporary) / ARCHIVE.name
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in files:
                archive.write(path, path.relative_to(staging).as_posix())
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() or "index.html" not in archive.namelist():
                raise ValueError("Deployment ZIP failed its integrity check")
        if any(hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() != digest for name, digest in source_hashes.items()):
            raise ValueError("App source changed during the build; rebuild before publishing")

        report = {
            "files": len(files), "inputBytes": sum((SOURCE / name).stat().st_size for name in inputs),
            "outputBytes": sum(path.stat().st_size for path in files), "zipBytes": archive_path.stat().st_size,
            "audioClips": len([name for name in media if name.endswith(".m4a")]),
            "images": len([name for name in media if name.endswith(".webp")]),
            "styles": styles, "preparation": main_script, "simulation": simulation,
            "minification": minification,
            "media": replacements, "sourceHashes": source_hashes,
        }
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        staging.rename(OUTPUT)
        archive_path.replace(ARCHIVE)
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Ready: {OUTPUT} ({report['files']} files, {report['outputBytes'] / 1024**2:.1f} MiB)")
    print(f"ZIP: {ARCHIVE} ({report['zipBytes'] / 1024**2:.1f} MiB)")
    print("Minified HTML/CSS/JS, 2 JS bundles, fingerprinted assets and hosting cache headers.")
    for name, sizes in report["minification"].items():
        saved = 100 * (1 - sizes["outputBytes"] / sizes["inputBytes"])
        print(f"  {name}: {sizes['inputBytes']:,} → {sizes['outputBytes']:,} bytes ({saved:.1f}% smaller)")
    print(f"Included {report['audioClips']} original audio clips and {report['images']} optimized images.")


if __name__ == "__main__":
    main()
