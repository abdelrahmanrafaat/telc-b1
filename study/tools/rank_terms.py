#!/usr/bin/env python3
"""Show recurring terms missing from the current deck across 30 exam sets.

This is a review aid, not an automatic vocabulary selector. OCR errors and
inflected forms need human judgment before a term enters the deck.
"""

from collections import Counter
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data/corpus"
WORD_RE = re.compile(r"[A-Za-zÄÖÜäöüß]{3,}")


def main() -> None:
    existing = {
        line.split("|", 1)[0].casefold()
        for line in (ROOT / "data/vocab.txt").read_text().splitlines()
        if "|" in line and not line.startswith("#")
    }
    counts: Counter[str] = Counter()
    documents: Counter[str] = Counter()
    for path in sorted(CORPUS.glob("*.txt")):
        words = [word.casefold() for word in WORD_RE.findall(path.read_text())]
        counts.update(words)
        documents.update(set(words))
    for word, count in counts.most_common():
        if word not in existing and documents[word] >= 4 and count >= 10:
            print(f"{documents[word]:2d}\t{count:4d}\t{word}")


if __name__ == "__main__":
    main()
