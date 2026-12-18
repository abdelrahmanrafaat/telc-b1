#!/usr/bin/env python3
"""Audit PDF copies, full telc booklets, and writing/speaking handouts."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from pypdf import PdfReader

from extract_corpus import ROOT, numbered_pdfs, ocr_page

OUT = ROOT / "study" / "data" / "supplemental"


def ocr_rendered(pdf: Path, number: int) -> str:
    """Fallback for JBIG2 images that pypdf cannot decode directly."""
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "page"
        subprocess.run(["pdftoppm", "-f", str(number), "-l", str(number), "-scale-to", "1600",
                        "-png", "-singlefile", str(pdf), str(prefix)], check=True, capture_output=True)
        result = subprocess.run(["tesseract", str(prefix.with_suffix(".png")), "stdout", "-l", "deu", "--psm", "3"],
                                check=True, capture_output=True, text=True)
        return result.stdout


def extract(pdf: Path) -> dict:
    relative = pdf.relative_to(ROOT)
    reader = PdfReader(str(pdf))
    suffix = hashlib.sha1(str(relative).encode()).hexdigest()[:8]
    stem = re.sub(r"[^a-z0-9]+", "-", pdf.stem.casefold()).strip("-")[:40]
    output = OUT / f"{stem}-{suffix}.txt"
    if output.exists():
        text_pages = sum(len((page.extract_text() or "").strip()) >= 300 for page in reader.pages)
        return {"source": str(relative), "text": str(output.relative_to(ROOT)), "pages": len(reader.pages),
                "ocr_pages": len(reader.pages)-text_pages, "text_pages": text_pages}
    parts, methods = [], []
    for number, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        if len(text.strip()) >= 300:
            method = "text"
        else:
            try:
                text = ocr_page(page)
            except Exception:
                text = ocr_rendered(pdf, number)
            method = "ocr"
        parts.append(f"\n\n===== PAGE {number} =====\n{text}")
        methods.append(method)
    output.write_text("".join(parts), encoding="utf-8")
    return {"source": str(relative), "text": str(output.relative_to(ROOT)), "pages": len(parts),
            "ocr_pages": methods.count("ocr"), "text_pages": methods.count("text")}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    selected = {pdf.resolve() for _, pdf in numbered_pdfs()}
    extras = [pdf for pdf in ROOT.rglob("*.pdf") if pdf.resolve() not in selected and "study" not in pdf.parts]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for future in concurrent.futures.as_completed([pool.submit(extract, pdf) for pdf in extras]):
            row = future.result()
            results.append(row)
            print(f"{row['source']}: {row['pages']} pages", flush=True)
    results.sort(key=lambda row: row["source"])
    (OUT / "manifest.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done: {len(results)} supplemental PDFs, {sum(x['pages'] for x in results)} pages")


if __name__ == "__main__":
    main()
