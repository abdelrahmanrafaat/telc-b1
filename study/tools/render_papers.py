#!/usr/bin/env python3
"""Render the clean papers used by the single-screen simulations.

Run with the Codex bundled Python runtime. The page list deliberately stops
before the answer keys, so an exam session cannot reveal them by accident.
"""

import argparse
from pathlib import Path

import pypdfium2 as pdfium
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "study" / "resources" / "pages"
PAPERS = {
    "standard": (ROOT / "study/resources/telc_deutsch_b1_zd_uebungstest_1.pdf", range(8, 24)),
    "hungary": (ROOT / "Telc/Mara (2).pdf", range(10, 30)),
    # This crisp school-format excerpt has reading, writing and an answer key.
    # Pages 9-11 need missing audio, so they are disabled in the simulator.
    "maria": (ROOT / "23-Maria/Maria.pdf", [*range(1, 9), 12]),
    "irmgard": (ROOT / "Telc/TELC_Ubungstest_2_Zertifikat_Deutsch_B1_Uberarbeitete_Auflage_2019.pdf", [*range(7, 15), *range(18, 23)]),
    "barbara": (ROOT / "Telc/Barbara.pdf", [*range(7, 15), *range(18, 23)]),
    "michaela": (ROOT / "Telc/Michaela.pdf", [*range(7, 15), *range(18, 23)]),
}
MIXED_PAPERS = {
    "laura": [(ROOT / "000-final /27- Laura/Laura.pdf", [*range(1, 9), 12]), (ROOT / "Telc/Laura.pdf", range(20, 24))],
    "marc": [(ROOT / "29-Marc/Marc.pdf", [*range(1, 9), 12]), (ROOT / "Telc/Marc.pdf", range(20, 24))],
}


def render_page(document: pdfium.PdfDocument, number: int, destination: Path, scale: float) -> None:
    page = document[number - 1]
    width, _ = page.get_size()
    bitmap = page.render(scale=min(scale, 1900 / width)).to_pil().convert("RGB")
    bitmap.save(destination, format="WEBP", quality=90, method=6)
    print(f"{destination.relative_to(ROOT)} {bitmap.width}x{bitmap.height} {destination.stat().st_size // 1024} KiB")


def render(selected: set[str] | None = None) -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, (source, pages) in PAPERS.items():
        if selected is not None and name not in selected:
            continue
        document = pdfium.PdfDocument(str(source))
        for number in pages:
            destination = OUTPUT / f"{name}-p{number:02d}.webp"
            render_page(document, number, destination, 2.5)
        if name == "standard":
            for number in (44, 45):
                render_page(document, number, OUTPUT / f"standard-transcript-p{number}.webp", 2.5)
    for name, parts in MIXED_PAPERS.items():
        if selected is not None and name not in selected:
            continue
        for source, pages in parts:
            document = pdfium.PdfDocument(str(source))
            for number in pages:
                render_page(document, number, OUTPUT / f"{name}-p{number:02d}.webp", 2.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", action="append", choices=[*PAPERS, *MIXED_PAPERS], help="Render one simulation; repeat for more. Omit to render every clean booklet.")
    args = parser.parse_args()
    render(set(args.paper) if args.paper else None)
