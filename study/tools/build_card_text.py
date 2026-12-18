#!/usr/bin/env python3
"""Build selectable text layers for clean booklet cards and prompt pages.

Run with the bundled Python runtime and Tesseract's German language data:
  python3 study/tools/build_card_text.py

The printed card stays visible. Text PDFs supply their own words and positions;
image-only PDFs use OCR on the same cropped card shown to the learner.
"""

from __future__ import annotations

import concurrent.futures
import csv
import io
import json
import math
import re
import subprocess
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from PIL import Image

from crop_clean_cards import (
    HEADLINE_TOP,
    LANGUAGE_1_COLUMNS,
    LANGUAGE_1_ROWS,
    LANGUAGE_2_BOUNDS,
    PAGE_NUMBERS,
    READING_1,
    READING_2_BOUNDS,
    READING_2_PASSAGE,
    READING_3_BOARD,
    READING_3_LEFT,
    READING_3_TOPS,
)
from render_papers import MIXED_PAPERS, PAPERS
from build_choice_regions import add_choice_regions
from build_card_crops import add_image_crops


STUDY = Path(__file__).resolve().parents[1]
CARDS = STUDY / "resources/cards"
OUTPUT = STUDY / "data/card_text.js"
AUDIT = STUDY / "data/card_text_audit.csv"
SKEWED_ADVERTS = {
    "barbara": ((45, 45, 930, 470), 7),
    "irmgard": ((715, 70, 1460, 580), 5),
    "michaela": ((260, 30, 1240, 620), -10),
}


@dataclass(frozen=True)
class Card:
    resource: str
    name: str
    page: int
    box: tuple[float, float, float, float]
    folder: str = "cards"

    @property
    def path(self) -> Path:
        return STUDY / "resources" / self.folder / f"{self.resource}-{self.name}.webp"

    @property
    def url(self) -> str:
        return f"resources/{self.folder}/{self.path.name}"


def card_specs() -> list[Card]:
    specs: list[Card] = []
    for resource, (headings_page, texts_page, questions_page) in PAGE_NUMBERS.items():
        add = lambda name, page, box: specs.append(Card(resource, name, page, box))
        add("headlines", headings_page, (.075, HEADLINE_TOP.get(resource, .15), .92, .86))
        for number, box in enumerate(READING_1[resource], start=1):
            add(f"r1-q{number:02d}", texts_page, box)
        add("r2-passage", questions_page - 1, READING_2_PASSAGE[resource])
        bounds = READING_2_BOUNDS[resource]
        for number, (top, bottom) in enumerate(zip(bounds, bounds[1:]), start=6):
            add(f"r2-q{number:02d}", questions_page, (.065, top, .91, bottom))
        add("notices", questions_page + 2, READING_3_BOARD[resource])
        tops = READING_3_TOPS[resource]
        for index, top in enumerate(tops):
            bottom = tops[index + 1] - .010 if index < 9 else top + .055
            add(f"r3-q{index + 11:02d}", questions_page + 1,
                (READING_3_LEFT[resource], top - .012, .975, bottom))
        rows = LANGUAGE_1_ROWS[resource]
        columns = LANGUAGE_1_COLUMNS[resource]
        add("l1-letter", questions_page + 3, (.085, .165, .965, rows[0] - .025))
        for number in range(21, 31):
            col, row = divmod(number - 21, 3)
            if number == 30:
                col, row = 3, 0
            left = columns[col] - .012
            right = columns[col + 1] - .010 if col < 3 else columns[4]
            top = rows[row] - .012
            bottom = rows[row + 1] - .010 if row < 2 else rows[2] + .068
            add(f"l1-q{number:02d}", questions_page + 3, (left, top, right, bottom))
        letter_box, bank_box = LANGUAGE_2_BOUNDS[resource]
        add("l2-letter", questions_page + 4, letter_box)
        add("l2-bank", questions_page + 4, bank_box)
    return specs


def page_specs() -> list[Card]:
    source = (STUDY / "data/typed_papers.js").read_text(encoding="utf-8")
    papers = json.loads(source.split("=", 1)[1].strip().rstrip(";"))["papers"]
    paths = {image for paper in papers for section in paper["sections"].values()
             for image in section.get("images", [])}
    specs = []
    for path in sorted(paths):
        assert Path(path).parent == Path("resources/pages"), path
        match = re.fullmatch(r"(.+)-p(\d+)\.webp", Path(path).name)
        assert match, path
        resource, number = match.groups()
        specs.append(Card(resource, f"p{number}", int(number), (0, 0, 1, 1), "pages"))
    assert {spec.url for spec in specs} == paths
    return specs


def clean_word(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip()


def normalized_box(
    bounds: tuple[float, float, float, float],
    crop: tuple[float, float, float, float],
) -> list[float] | None:
    left, top, right, bottom = crop
    x0, y0, x1, y1 = bounds
    x = (x0 - left) / (right - left)
    y = (y0 - top) / (bottom - top)
    width = (x1 - x0) / (right - left)
    height = (y1 - y0) / (bottom - top)
    if not (0 <= x + width / 2 <= 1 and 0 <= y + height / 2 <= 1):
        return None
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(1, x + width)
    y1 = min(1, y + height)
    if x1 <= x0 or y1 <= y0:
        return None
    box = [round(x0, 5), round(y0, 5), round(x1 - x0, 5), round(y1 - y0, 5)]
    return box if box[2] > 0 and box[3] > 0 else None


def native_words(card: Card, page: pdfplumber.page.Page) -> list[list]:
    left, top, right, bottom = card.box
    crop = (left * page.width, top * page.height, right * page.width, bottom * page.height)
    found = page.crop(crop).extract_words(use_text_flow=True, expand_ligatures=True)
    words = []
    for word in found:
        text = clean_word(word["text"])
        box = normalized_box((word["x0"], word["top"], word["x1"], word["bottom"]), crop)
        if text and box:
            words.append([*box, text])
    return words


def ocr_words(card: Card) -> tuple[list[list], int]:
    with Image.open(card.path) as image:
        width, height = image.size
    psm = "3" if card.folder == "pages" or card.name in {"headlines", "r2-passage", "notices", "l1-letter", "l2-letter"} or card.name.startswith("r1-") else "6"
    result = subprocess.run(
        ["tesseract", str(card.path), "stdout", "-l", "deu", "--psm", psm, "tsv"],
        capture_output=True, text=True, check=True,
    )
    words = []
    low_confidence = 0
    # Tesseract emits literal quote marks in TSV fields without CSV escaping.
    for row in csv.DictReader(io.StringIO(result.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] != "5":
            continue
        text = clean_word(row["text"])
        if not text or not re.search(r"\w", text):
            continue
        confidence = float(row["conf"])
        if confidence < 20:
            low_confidence += 1
            continue
        x = int(row["left"])
        y = int(row["top"])
        w = int(row["width"])
        h = int(row["height"])
        box = normalized_box((x, y, x + w, y + h), (0, 0, width, height))
        if box:
            words.append([*box, text])
    return words, low_confidence


def add_deskewed_advert(card: Card, words: list[list]) -> list[list]:
    if card.name != "l2-letter" or card.resource not in SKEWED_ADVERTS:
        return words
    (left, top, right, bottom), angle = SKEWED_ADVERTS[card.resource]
    with Image.open(card.path) as image:
        width, height = image.size
        crop = image.crop((left, top, right, bottom))
        rotated = crop.rotate(angle, expand=True, fillcolor="white")
        buffer = io.BytesIO()
        rotated.save(buffer, format="PNG")
    result = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", "deu", "--psm", "6", "tsv"],
        input=buffer.getvalue(), capture_output=True, check=True,
    )
    rotated_words = []
    radians = math.radians(angle)
    cosine, sine = math.cos(radians), math.sin(radians)
    for row in csv.DictReader(io.StringIO(result.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] != "5" or float(row["conf"]) < 30:
            continue
        text = clean_word(row["text"])
        if not re.search(r"\w", text):
            continue
        if card.resource == "barbara" and text == "[71":
            continue
        text = {
            "barbara": {"hei": "bei"},
            "irmgard": {"Altersguppen": "Altersgruppen"},
            "michaela": {"KronenZeitung,": "Kronen Zeitung,"},
        }.get(card.resource, {}).get(text, text)
        dx = int(row["left"]) - rotated.width / 2
        dy = int(row["top"]) - rotated.height / 2
        x = left + crop.width / 2 + cosine * dx - sine * dy
        y = top + crop.height / 2 + sine * dx + cosine * dy
        word_width = int(row["width"])
        word_height = int(row["height"])
        if 0 <= x + word_width / 2 <= width and 0 <= y + word_height / 2 <= height:
            rotated_words.append([
                round(x / width, 5), round(y / height, 5),
                round(word_width / width, 5), round(word_height / height, 5),
                text, angle,
            ])
    assert len(rotated_words) >= 20, (card.url, len(rotated_words))
    remaining = [word for word in words if not (
        left <= (word[0] + word[2] / 2) * width <= right
        and top <= (word[1] + word[3] / 2) * height <= bottom
    )]
    return rotated_words + remaining


def correct_short_options(card: Card, words: list[list]) -> list[list]:
    if not card.name.startswith("l1-q"):
        return words
    for word in words:
        word[4] = {"ce": "c", "eG": "c", "cC": "c"}.get(word[4], word[4])
    if card.resource == "michaela":
        for word in words:
            word[4] = {"27a": "27 a", "_mietete": "mietete"}.get(word[4], word[4])
    return words


def overlap(left: list[list], right: list[list]) -> float:
    def tokens(words: list[list]) -> Counter[str]:
        return Counter(re.sub(r"\W", "", word[4].casefold()) for word in words if re.search(r"\w", word[4]))
    a, b = tokens(left), tokens(right)
    return round(sum((a & b).values()) / max(1, min(sum(a.values()), sum(b.values()))), 3)


def source_pdf(resource: str, page: int) -> Path:
    if resource in PAPERS:
        return PAPERS[resource][0]
    return next(source for source, pages in MIXED_PAPERS[resource] if page in pages)


def main() -> None:
    cards = card_specs()
    assert len(cards) == 288 and {card.path for card in cards} == set(CARDS.glob("*.webp"))
    pages = page_specs()
    assert len(pages) == 39
    images = cards + pages
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        ocr = dict(zip(images, pool.map(ocr_words, images)))
    payload = {}
    audit = []
    for source in sorted({source_pdf(item.resource, item.page) for item in images}):
        with pdfplumber.open(source) as document:
            for card in (item for item in images if source_pdf(item.resource, item.page) == source):
                with Image.open(card.path) as image:
                    aspect = round(image.height / image.width, 6)
                page = document.pages[card.page - 1]
                native = native_words(card, page) if len(page.extract_words()) >= 30 else []
                recognized, low_confidence = ocr[card]
                recognized = add_deskewed_advert(card, recognized)
                recognized = correct_short_options(card, recognized)
                use_native = len(native) >= 2 and len(native) >= len(recognized) * .55
                chosen = native if use_native else recognized
                assert chosen, card.url
                payload[card.url] = {"aspect": aspect, "source": "pdf" if use_native else "ocr", "words": chosen}
                audit.append({
                    "card": card.url,
                    "source": "pdf" if use_native else "ocr",
                    "words": len(chosen),
                    "pdf_words": len(native),
                    "ocr_words": len(recognized),
                    "token_overlap": overlap(native, recognized) if native else "",
                    "low_confidence_ocr_words": low_confidence,
                })
    add_choice_regions(payload)
    add_image_crops(payload)
    OUTPUT.write_text("// Generated by study/tools/build_card_text.py.\nwindow.TELC_CARD_TEXT = "
                      + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    with AUDIT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(audit[0]))
        writer.writeheader()
        writer.writerows(audit)
    print(f"Wrote {len(payload)} text layers ({sum(row['source'] == 'pdf' for row in audit)} PDF, "
          f"{sum(row['source'] == 'ocr' for row in audit)} OCR) to {OUTPUT}")


if __name__ == "__main__":
    main()
