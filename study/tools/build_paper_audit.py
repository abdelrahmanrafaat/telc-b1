#!/usr/bin/env python3
"""Audit all 45 original PDFs and the one reference PDF saved with the site."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "study"

EXCLUSIONS = {
    22: "Annotated, photographed duplicate of the Laura/Mara reading set.",
}

SHORT_PARTS = {"reading1": "R1", "reading2": "R2", "reading3": "R3", "language1": "L1", "language2": "L2"}
SITE_REFERENCE = {
    "source_pdf": "study/resources/telc_deutsch_b1_zd_uebungstest_1.pdf",
    "numbered_set": "20", "pages": "48", "decision": "site reference copy", "simulation": "",
    "reason": "Full standard Übungstest 1 booklet used for Marianne's unmarked source cards; its written questions duplicate numbered set 20, so it adds no independent paper.",
}


def load_papers() -> list[dict]:
    source = (STUDY / "data/typed_papers.js").read_text(encoding="utf-8")
    prefix = "window.TELC_TYPED_PAPERS = "
    assert source.startswith(prefix) and source.endswith(";\n")
    return json.loads(source[len(prefix):-2])["papers"]


def profile_reason(paper: dict) -> str:
    sections = paper["sections"]
    enabled = [part for part in SHORT_PARTS if sections[part]["mode"] != "unavailable"]
    disabled = [part for part in SHORT_PARTS if part not in enabled]
    scoreable = sum(not question.get("disabled") for part in enabled for question in sections[part]["questions"])
    disabled_items = [str(question["number"]) for part in enabled for question in sections[part]["questions"] if question.get("disabled")]
    pieces = [
        f"{paper['sourceKind']}; {scoreable}/40 reading and language items answerable directly on the page",
        f"enabled: {', '.join(SHORT_PARTS[part] for part in enabled)}",
    ]
    if disabled:
        pieces.append(f"disabled: {', '.join(SHORT_PARTS[part] for part in disabled)}")
    if disabled_items:
        pieces.append(f"individual items disabled: {', '.join(disabled_items)}")
    pieces.append("writing available" if sections["writing"]["mode"] != "unavailable" else "writing disabled")
    pieces.append("speaking available" if sections["speaking"]["mode"] != "unavailable" else "speaking disabled")
    pieces.append("paired listening practice available from the 15-test playlist; original matching audio unverified")
    if paper.get("repeats"):
        pieces.append(paper["repeats"])
    return "; ".join(pieces) + "."


def audit_rows(primary: list[dict], extra: list[dict], papers: list[dict]) -> list[dict]:
    by_number = {paper["number"]: paper for paper in papers}
    assert len(by_number) == len(papers) == 29
    assert set(by_number) == set(range(1, 31)) - {22}
    assert set(EXCLUSIONS) == set(range(1, 31)) - set(by_number)
    rows = []
    for source in primary:
        number = source["number"]
        paper = by_number.get(number)
        rows.append({
            "source_pdf": source["source"], "numbered_set": str(number),
            "pages": str(source["pages"]),
            "decision": "included" if paper else "excluded",
            "simulation": paper["id"] if paper else "",
            "reason": profile_reason(paper) if paper else EXCLUSIONS[number],
        })
    for source in extra:
        decision, numbered_set, reason = SUPPLEMENTAL[source["source"]]
        rows.append({
            "source_pdf": source["source"], "numbered_set": numbered_set,
            "pages": str(source["pages"]), "decision": decision,
            "simulation": by_number[int(numbered_set)]["id"] if decision == "supporting source" else "",
            "reason": reason,
        })
    rows.append(SITE_REFERENCE.copy())
    return rows

SUPPLEMENTAL = {
    "000-final /19- Alex und cora  /Alex und cora  (2) (1)_231016_173139_231202_175435.pdf": ("altered duplicate", "19", "Alternate Alex/Cora copy has damaged headings and premarked answers; Q18 was checked against the actual notices and has no match."),
    "000-final /19- Alex und cora  /‎⁨نموذج Alex und cora كامل⁩.pdf": ("supporting source", "19", "Supplies readable Reading 2 choices and the four-point writing prompt for the typed Alex/Cora profile; marked answer pages are hidden."),
    "000-final /20-Marianne/Marinne.pdf": ("poor duplicate", "20", "Low-quality photographed fragment of Marianne."),
    "000-final /22- Laura/MARA (hören is diffrent).pdf": ("mixed duplicate", "28", "Mara task pages plus a Laura writing page; no new question set."),
    "Telc/Barbara 1.pdf": ("duplicate booklet", "25", "Alternate full Übungstest 3 copy; Telc/Barbara.pdf is used."),
    "Telc/Barbara.pdf": ("simulation source", "25", "Readable full Übungstest 3, including speaking pages."),
    "Telc/Laura.pdf": ("simulation source", "27", "Readable full Übungstest 6, including speaking pages."),
    "Telc/Mara (2).pdf": ("simulation source", "28", "Readable Hungary booklet with different writing format; questions 1–40 duplicate Laura."),
    "Telc/Marc.pdf": ("simulation source", "29", "Readable full Übungstest 5, including speaking pages."),
    "Telc/Michaela 1.pdf": ("duplicate booklet", "30", "Byte-identical copy of Telc/Michaela.pdf."),
    "Telc/Michaela.pdf": ("simulation source", "30", "Readable full Übungstest 4, including speaking pages."),
    "Telc/TELC_Ubungstest_2_Zertifikat_Deutsch_B1_Uberarbeitete_Auflage_2019.pdf": ("simulation source", "26", "Readable full Übungstest 2, including speaking pages."),
    "mondlich/b1 telc teil 2 sprechen.pdf": ("handout", "", "Speaking topic handout, not an independent exam."),
    "scheiben/letter1.pdf": ("handout", "", "Writing example, not an independent exam."),
    "scheiben/schreiben 19 thema telc b1.pdf": ("handout", "", "Writing-topic handout, not an independent exam."),
}


def main() -> None:
    primary = json.loads((STUDY / "data/corpus/manifest.json").read_text())
    extra = json.loads((STUDY / "data/supplemental/manifest.json").read_text())
    papers = load_papers()
    assert len(primary) == 30 and len(extra) == 15
    assert {row["source"] for row in extra} == set(SUPPLEMENTAL)
    output = STUDY / "data/paper_audit.csv"
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["source_pdf", "numbered_set", "pages", "decision", "simulation", "reason"])
        writer.writeheader()
        writer.writerows(audit_rows(primary, extra, papers))
    print(f"Wrote {output.relative_to(ROOT)}: 46 PDF paths (45 original, one site reference), {len(papers)} answerable paper profiles")


if __name__ == "__main__":
    main()
