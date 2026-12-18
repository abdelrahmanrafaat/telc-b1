#!/usr/bin/env python3
"""Add visually checked choice regions to the existing selectable image layers."""

import json
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "data/card_text.js"

# Notice bounds on a 700px-wide preview, with the image's top edge at zero.
# Each row follows the printed letters a–l. Uneven layouts need explicit bounds.
NOTICE_BOUNDS = {
    "standard": [
        (14, 16, 238, 214), (251, 0, 465, 214), (474, 0, 684, 214),
        (14, 232, 225, 416), (249, 231, 634, 469), (14, 429, 171, 570),
        (12, 608, 310, 683), (187, 478, 373, 581), (389, 479, 628, 668),
        (12, 715, 315, 888), (339, 675, 667, 771), (339, 799, 667, 888),
    ],
    "maria": [
        (21, 12, 239, 254), (244, 29, 447, 257), (447, 12, 674, 232),
        (23, 268, 240, 462), (245, 273, 456, 507), (471, 292, 675, 464),
        (24, 482, 244, 746), (247, 524, 460, 747), (463, 478, 675, 733),
        (26, 777, 221, 970), (225, 777, 482, 970), (484, 743, 677, 970),
    ],
    "barbara": [
        (45, 23, 173, 241), (219, 32, 385, 259), (416, 23, 618, 264),
        (44, 276, 239, 485), (245, 280, 450, 486), (454, 280, 698, 417),
        (44, 492, 319, 684), (326, 492, 514, 674), (537, 423, 695, 733),
        (45, 712, 204, 892), (204, 690, 386, 943), (411, 674, 541, 943),
    ],
    "irmgard": [
        (47, 23, 267, 210), (274, 43, 476, 252), (475, 10, 660, 212),
        (47, 290, 267, 455), (284, 282, 461, 453), (474, 283, 652, 451),
        (47, 475, 252, 734), (252, 489, 443, 678), (443, 461, 655, 601),
        (43, 778, 228, 907), (232, 763, 413, 907), (413, 675, 670, 907),
    ],
    "laura": [
        (27, 19, 240, 205), (244, 19, 482, 224), (482, 17, 650, 214),
        (28, 230, 258, 474), (272, 245, 455, 435), (460, 239, 650, 435),
        (27, 486, 260, 723), (268, 441, 451, 734), (464, 441, 648, 726),
        (29, 750, 210, 926), (210, 751, 456, 927), (464, 739, 649, 927),
    ],
    "hungary": [
        (40, 11, 231, 206), (239, 11, 477, 217), (478, 10, 650, 209),
        (39, 220, 257, 465), (270, 237, 457, 440), (458, 220, 648, 431),
        (40, 478, 263, 722), (265, 432, 451, 729), (464, 432, 648, 722),
        (40, 744, 209, 921), (213, 741, 459, 918), (468, 728, 648, 920),
    ],
    "marc": [
        (23, 26, 277, 189), (294, 27, 521, 188), (528, 32, 683, 238),
        (19, 219, 198, 398), (205, 195, 395, 427), (405, 229, 675, 535),
        (15, 427, 195, 695), (201, 458, 384, 735), (387, 551, 661, 732),
        (19, 729, 251, 878), (256, 748, 426, 873), (429, 740, 658, 879),
    ],
    "michaela": [
        (29, 19, 230, 277), (233, 19, 514, 189), (526, 19, 659, 275),
        (28, 287, 247, 494), (255, 191, 465, 489), (470, 263, 658, 535),
        (29, 510, 201, 682), (213, 497, 419, 714), (432, 543, 659, 664),
        (28, 729, 231, 931), (233, 722, 486, 956), (491, 671, 659, 955),
    ],
}


def add_choice_regions(layers):
    for resource, notices in NOTICE_BOUNDS.items():
        headings = layers[f"resources/cards/{resource}-headlines.webp"]
        words = sorted(
            (word for word in headings["words"] if word[0] > .07 and len(word[4]) > 1 and word[1] > .005),
            key=lambda word: word[1] + word[3] / 2,
        )
        rows = []
        for word in words:
            center = word[1] + word[3] / 2
            if not rows or center - rows[-1][0] > .035:
                rows.append((center, [word]))
            else:
                rows[-1][1].append(word)
        assert len(rows) == 10, (resource, len(rows))
        headings["choices"] = {}
        for letter, (_, row) in zip("abcdefghij", rows):
            top = max(0, min(word[1] for word in row) - .012)
            bottom = min(1, max(word[1] + word[3] for word in row) + .012)
            headings["choices"][letter] = [round(n, 5) for n in (.02, top, .97, bottom - top)]
        board = layers[f"resources/cards/{resource}-notices.webp"]
        height = 700 * board["aspect"]
        board["choices"] = {
            letter: [round(n, 5) for n in (left / 700, top / height, (right - left) / 700, (bottom - top) / height)]
            for letter, (left, top, right, bottom) in zip("abcdefghijkl", notices)
        }
    return layers


def main():
    source = OUTPUT.read_text(encoding="utf-8")
    prefix, data = source.split("window.TELC_CARD_TEXT = ", 1)
    layers = add_choice_regions(json.loads(data.strip().rstrip(";")))
    OUTPUT.write_text(prefix + "window.TELC_CARD_TEXT = "
                      + json.dumps(layers, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print("Added 80 headline and 96 notice choice regions across 8 scanned tests.")


if __name__ == "__main__":
    main()
