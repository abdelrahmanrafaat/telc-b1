#!/usr/bin/env python3
"""Count deck headwords in the extracted telc papers.

Counts are exact surface forms, not lemmas. A zero can mean an inflected form,
OCR error, or a strategically useful word absent from this sample. The 30
numbered sets are the main comparison corpus; the other 15 PDFs include
copies and handouts, so their counts are reported separately.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path


STUDY = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r"[A-Za-zÄÖÜäöüß]+")


def documents(folder: str) -> list[Counter[str]]:
    manifest = json.loads((STUDY / f"data/{folder}/manifest.json").read_text())
    root = STUDY.parent
    return [
        Counter(word.casefold() for word in TOKEN.findall((root / row["text"]).read_text()))
        for row in manifest
    ]


def entries() -> list[tuple[str, str, str]]:
    result = []
    section = group = ""
    for line in (STUDY / "data/vocab.txt").read_text().splitlines():
        if line.startswith("["):
            section, group = line[1:-1].split(":", 1)
        elif "|" in line and not line.startswith("#"):
            result.append((section, group, line.split("|", 1)[0]))
    return result


def main() -> None:
    primary = documents("corpus")
    supplemental = documents("supplemental")
    out = STUDY / "data/vocab_audit.csv"
    rows = []
    for section, group, term in entries():
        headword = term.removeprefix("sich ").casefold()
        # Multiword reflexive verbs are checked by their lexical verb alone.
        primary_hits = [doc[headword] for doc in primary]
        extra_hits = [doc[headword] for doc in supplemental]
        rows.append({
            "list": section,
            "group": group,
            "headword": term,
            "numbered_sets_with_exact_form": sum(bool(n) for n in primary_hits),
            "exact_uses_in_numbered_sets": sum(primary_hits),
            "supplemental_pdfs_with_exact_form": sum(bool(n) for n in extra_hits),
            "exact_uses_in_supplemental_pdfs": sum(extra_hits),
        })
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for section in ("words", "verbs"):
        part = [row for row in rows if row["list"] == section]
        print(
            f"{section}: {len(part)} entries; "
            f"{sum(row['numbered_sets_with_exact_form'] > 0 for row in part)} "
            "have an exact headword match in the 30 numbered sets; "
            f"{sum(row['numbered_sets_with_exact_form'] >= 5 for row in part)} "
            "match at least five sets"
        )
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
