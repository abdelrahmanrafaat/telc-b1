#!/usr/bin/env python3
"""Extract the 30 numbered practice sets for a reproducible vocabulary audit.

Run with the bundled Python runtime after installing Tesseract with German data:
  python3 study/tools/extract_corpus.py
The output is an OCR cache, not a corrected edition of the exams.
"""

from __future__ import annotations

import concurrent.futures
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "study" / "data" / "corpus"
NUMBERED = ROOT / "000-final "


def numbered_pdfs() -> list[tuple[int, Path]]:
    choices: dict[int, Path] = {}
    for folder in NUMBERED.iterdir():
        if not folder.is_dir():
            continue
        match = re.match(r"(\d+)", folder.name)
        if not match:
            continue
        number = int(match.group(1))
        pdfs = list(folder.glob("*.pdf"))
        if not pdfs:
            continue
        # The extra 19/20/22 PDFs are alternate copies or different named sets.
        preference = {19: "Alex und Cora.pdf", 20: "Marianne.pdf", 22: "Laura yeni.pdf"}
        selected = next((p for p in pdfs if p.name == preference.get(number)), pdfs[0])
        choices[number] = selected
    for number, folder in {
        23: ROOT / "23-Maria",
        25: ROOT / "25- Barbara",
        26: ROOT / "26- Irmagad",
        29: ROOT / "29-Marc",
    }.items():
        choices[number] = next(folder.glob("*.pdf"))
    missing = set(range(1, 31)) - set(choices)
    if missing:
        raise RuntimeError(f"Missing numbered exams: {sorted(missing)}")
    return sorted(choices.items())


def ocr_page(page) -> str:
    images = list(page.images)
    if not images:
        return ""
    content = page.get_contents().get_data().decode("latin-1", errors="ignore")
    drawn = re.search(r"/(\w+)\s+Do", content)
    if drawn:
        selected = next((image for image in images if image.name.split(".")[0].casefold() == drawn.group(1).casefold()), None)
    else:
        selected = None
    def size(image):
        with Image.open(io.BytesIO(image.data)) as bitmap:
            return bitmap.width * bitmap.height
    image = selected or max(images, key=size)
    with Image.open(io.BytesIO(image.data)) as bitmap:
        bitmap = bitmap.convert("L")
        if bitmap.width < 1300:
            bitmap = bitmap.resize((bitmap.width * 2, bitmap.height * 2), Image.Resampling.LANCZOS)
        elif bitmap.width > 1800:
            height = round(bitmap.height * 1800 / bitmap.width)
            bitmap = bitmap.resize((1800, height), Image.Resampling.LANCZOS)
        with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
            bitmap.save(tmp.name)
            result = subprocess.run(
                ["tesseract", tmp.name, "stdout", "-l", "deu", "--psm", "3"],
                capture_output=True, text=True, check=True,
            )
            return result.stdout


def extract_one(item: tuple[int, Path]) -> dict:
    number, pdf = item
    reader = PdfReader(str(pdf))
    parts = []
    methods = []
    for index, page in enumerate(reader.pages, 1):
        extracted = page.extract_text() or ""
        if len(extracted.strip()) >= 300:
            text = extracted
            method = "text"
        else:
            text = ocr_page(page)
            method = "ocr"
        parts.append(f"\n\n===== PAGE {index} =====\n{text}")
        methods.append(method)
    output = OUT / f"{number:02d}-{re.sub('[^a-z0-9]+', '-', pdf.stem.lower()).strip('-')}.txt"
    output.write_text("".join(parts), encoding="utf-8")
    return {
        "number": number,
        "name": pdf.stem,
        "source": str(pdf.relative_to(ROOT)),
        "text": str(output.relative_to(ROOT)),
        "pages": len(parts),
        "characters": sum(map(len, parts)),
        "ocr_pages": methods.count("ocr"),
        "text_pages": methods.count("text"),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items = numbered_pdfs()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in concurrent.futures.as_completed([pool.submit(extract_one, x) for x in items]):
            row = result.result()
            results.append(row)
            print(f"{row['number']:02d} {row['name']}: {row['pages']} pages, {row['characters']} chars", flush=True)
    results.sort(key=lambda x: x["number"])
    (OUT / "manifest.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done: {len(results)} numbered exams, {sum(x['pages'] for x in results)} pages")


if __name__ == "__main__":
    main()
