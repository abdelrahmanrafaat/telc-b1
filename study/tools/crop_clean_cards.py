#!/usr/bin/env python3
"""Turn clean booklet pages into question-sized, unmarked image cards.

The crop rectangles were checked against the original page renders. Coordinates
are fractions of the page, so regenerating at another resolution is safe.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageStat

STUDY = Path(__file__).resolve().parents[1]
PAGES = STUDY / "resources/pages"
CARDS = STUDY / "resources/cards"

# resource: (headlines page, texts page, questions page)
PAGE_NUMBERS = {
    "standard": (8, 9, 11), "maria": (1, 2, 4),
    "barbara": (7, 8, 10), "irmgard": (7, 8, 10),
    "laura": (1, 2, 4), "hungary": (10, 11, 13),
    "marc": (1, 2, 4), "michaela": (7, 8, 10),
}

# Five reading texts. Maria and the Hungary booklet put some texts side by side.
# Each tuple is left, top, right, bottom, expressed as a page fraction.
READING_1 = {
    "standard": [( .07, .065, .91, .215), ( .07, .215, .91, .405), ( .07, .405, .91, .535),
                 ( .07, .535, .91, .725), ( .07, .725, .91, .925)],
    "maria": [( .085, .075, .52, .345), ( .52, .065, .915, .375), ( .085, .38, .52, .68),
              ( .51, .405, .915, .69), ( .085, .69, .915, .865)],
    "barbara": [( .075, .07, .91, .255), ( .075, .255, .91, .405), ( .075, .405, .91, .54),
                ( .075, .54, .91, .71), ( .075, .71, .91, .845)],
    "irmgard": [( .075, .07, .91, .25), ( .075, .25, .91, .405), ( .075, .405, .91, .535),
                ( .075, .53, .91, .67), ( .075, .67, .91, .84)],
    "laura": [( .07, .065, .91, .235), ( .07, .235, .91, .405), ( .07, .405, .91, .55),
              ( .07, .55, .91, .69), ( .07, .69, .91, .825)],
    "hungary": [( .07, .065, .91, .25), ( .07, .25, .50, .51), ( .50, .25, .91, .51),
                ( .07, .51, .76, .725), ( .07, .725, .76, .895)],
    "marc": [( .07, .07, .91, .205), ( .07, .205, .91, .34), ( .07, .34, .91, .475),
             ( .07, .475, .91, .615), ( .07, .615, .91, .79)],
    "michaela": [( .065, .07, .91, .215), ( .065, .215, .91, .345), ( .065, .345, .91, .475),
                 ( .065, .475, .91, .605), ( .065, .605, .91, .74)],
}

# The question choices on Reading 2. Each card includes the prompt and a/b/c.
READING_2_BOUNDS = {
    "standard": [.16, .28, .397, .513, .63, .755],
    "maria": [.115, .235, .35, .465, .58, .72],
    "barbara": [.165, .285, .402, .518, .645, .765],
    "irmgard": [.165, .285, .402, .518, .635, .765],
    "laura": [.15, .27, .385, .50, .62, .745],
    "hungary": [.14, .26, .375, .49, .605, .725],
    "marc": [.165, .285, .40, .515, .63, .755],
    "michaela": [.165, .28, .392, .505, .62, .745],
}

# Keep article titles, endings and footnotes while removing the page furniture.
READING_2_PASSAGE = {
    "standard": (.10, .18, .92, .82),
    "maria": (.10, .19, .92, .91),
    "barbara": (.14, .17, .95, .82),
    "irmgard": (.14, .19, .94, .91),
    "laura": (.11, .15, .94, .89),
    "hungary": (.10, .15, .94, .89),
    "marc": (.15, .16, .94, .90),
    "michaela": (.14, .17, .95, .86),
}

HEADLINE_TOP = {"barbara": .17, "irmgard": .17, "marc": .175, "michaela": .17}

# Top edges of the ten numbered situations, checked against each rendered page.
READING_3_TOPS = {
    "standard": [.207, .273, .340, .406, .456, .506, .556, .606, .656, .705],
    "maria": [.210, .260, .326, .393, .443, .509, .559, .626, .692, .759],
    "barbara": [.208, .258, .308, .359, .409, .460, .527, .577, .627, .678],
    "irmgard": [.210, .260, .310, .360, .427, .477, .527, .593, .643, .693],
    "laura": [.204, .270, .337, .397, .453, .518, .577, .631, .698, .764],
    "hungary": [.196, .261, .326, .391, .440, .505, .570, .618, .683, .748],
    "marc": [.210, .260, .324, .372, .423, .472, .522, .588, .639, .688],
    "michaela": [.204, .271, .338, .405, .472, .538, .605, .672, .722, .772],
}
READING_3_LEFT = {
    "standard": .100, "maria": .104, "barbara": .140, "irmgard": .158,
    "laura": .108, "hungary": .100, "marc": .115, "michaela": .135,
}
READING_3_BOARD = {
    "standard": (.075, .072, .940, .910),
    "maria": (.070, .070, .940, .955),
    "barbara": (.040, .065, .970, .975),
    "irmgard": (.040, .065, .970, .975),
    "laura": (.040, .060, .970, .965),
    "hungary": (.040, .060, .970, .965),
    "marc": (.020, .050, .980, .950),
    "michaela": (.040, .060, .970, .975),
}

# The gap choices occupy four columns: 21–23, 24–26, 27–29, then 30.
LANGUAGE_1_COLUMNS = {
    "standard": [.105, .301, .537, .733, .940],
    "maria": [.109, .330, .514, .696, .940],
    "barbara": [.154, .348, .541, .732, .950],
    "irmgard": [.161, .356, .548, .741, .950],
    "laura": [.107, .308, .504, .699, .950],
    "hungary": [.105, .301, .493, .684, .950],
    "marc": [.138, .350, .560, .753, .970],
    "michaela": [.172, .378, .607, .825, .965],
}
LANGUAGE_1_ROWS = {
    "standard": [.661, .728, .794], "maria": [.567, .633, .700],
    "barbara": [.665, .732, .799], "irmgard": [.666, .732, .799],
    "laura": [.661, .727, .793], "hungary": [.646, .711, .776],
    "marc": [.678, .743, .810], "michaela": [.689, .756, .822],
}

# Language 2 keeps the short advert with the letter and the word bank apart.
LANGUAGE_2_BOUNDS = {
    "standard": ((.09, .16, .93, .745), (.09, .745, .93, .90)),
    "maria": ((.09, .16, .93, .745), (.09, .745, .93, .89)),
    "barbara": ((.11, .15, .95, .745), (.11, .745, .95, .91)),
    "irmgard": ((.11, .15, .95, .745), (.11, .745, .95, .90)),
    "laura": ((.08, .14, .96, .745), (.08, .745, .96, .90)),
    "hungary": ((.08, .14, .96, .745), (.08, .745, .96, .90)),
    "marc": ((.08, .14, .97, .745), (.08, .745, .97, .91)),
    "michaela": ((.10, .15, .96, .745), (.10, .745, .96, .91)),
}


def crop(image: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    width, height = image.size
    left, top, right, bottom = box
    assert 0 <= left < right <= 1 and 0 <= top < bottom <= 1, box
    return image.crop((round(left * width), round(top * height), round(right * width), round(bottom * height)))


def save(image: Image.Image, name: str, minimum: int = 160) -> None:
    assert min(image.size) > minimum, (name, image.size)
    assert ImageStat.Stat(image.convert("L")).stddev[0] > 8, f"Blank-looking crop: {name}"
    image.save(CARDS / name, "WEBP", quality=88, method=6)


def main() -> None:
    CARDS.mkdir(parents=True, exist_ok=True)
    for resource, (headings_page, texts_page, questions_page) in PAGE_NUMBERS.items():
        headings = Image.open(PAGES / f"{resource}-p{headings_page:02d}.webp").convert("RGB")
        texts = Image.open(PAGES / f"{resource}-p{texts_page:02d}.webp").convert("RGB")
        passage = Image.open(PAGES / f"{resource}-p{questions_page - 1:02d}.webp").convert("RGB")
        questions = Image.open(PAGES / f"{resource}-p{questions_page:02d}.webp").convert("RGB")
        save(crop(headings, (.075, HEADLINE_TOP.get(resource, .15), .92, .86)), f"{resource}-headlines.webp")
        for number, box in enumerate(READING_1[resource], start=1):
            save(crop(texts, box), f"{resource}-r1-q{number:02d}.webp")
        save(crop(passage, READING_2_PASSAGE[resource]), f"{resource}-r2-passage.webp")
        bounds = READING_2_BOUNDS[resource]
        for offset, (top, bottom) in enumerate(zip(bounds, bounds[1:]), start=6):
            save(crop(questions, (.065, top, .91, bottom)), f"{resource}-r2-q{offset:02d}.webp")
        situations = Image.open(PAGES / f"{resource}-p{questions_page + 1:02d}.webp").convert("RGB")
        notices = Image.open(PAGES / f"{resource}-p{questions_page + 2:02d}.webp").convert("RGB")
        save(crop(notices, READING_3_BOARD[resource]), f"{resource}-notices.webp")
        tops = READING_3_TOPS[resource]
        assert len(tops) == 10 and tops == sorted(tops)
        for index, top in enumerate(tops):
            bottom = tops[index + 1] - .010 if index < 9 else top + .055
            box = (READING_3_LEFT[resource], top - .012, .975, bottom)
            save(crop(situations, box), f"{resource}-r3-q{index + 11:02d}.webp", minimum=75)
        grammar = Image.open(PAGES / f"{resource}-p{questions_page + 3:02d}.webp").convert("RGB")
        rows = LANGUAGE_1_ROWS[resource]
        columns = LANGUAGE_1_COLUMNS[resource]
        save(crop(grammar, (.085, .165, .965, rows[0] - .025)), f"{resource}-l1-letter.webp")
        for number in range(21, 31):
            col, row = divmod(number - 21, 3)
            if number == 30:
                col, row = 3, 0
            left = columns[col] - .012
            right = columns[col + 1] - .010 if col < 3 else columns[4]
            top = rows[row] - .012
            bottom = rows[row + 1] - .010 if row < 2 else rows[2] + .068
            save(crop(grammar, (left, top, right, bottom)), f"{resource}-l1-q{number:02d}.webp", minimum=75)
        words = Image.open(PAGES / f"{resource}-p{questions_page + 4:02d}.webp").convert("RGB")
        letter_box, bank_box = LANGUAGE_2_BOUNDS[resource]
        save(crop(words, letter_box), f"{resource}-l2-letter.webp")
        save(crop(words, bank_box), f"{resource}-l2-bank.webp")
    print(f"Wrote {len(list(CARDS.glob('*.webp')))} source cards to {CARDS}")


if __name__ == "__main__":
    main()
