#!/usr/bin/env python3
"""Check the source count, generated exercises, links and answerable parts."""

from __future__ import annotations

import argparse
import csv
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build_paper_audit import SITE_REFERENCE, SUPPLEMENTAL, audit_rows
from build_response_bank import build as check_response_bank
from build_typed_papers import PARTS, validate
from import_listening import check as check_listening_assets, generated_data

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "study"


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.values: list[str] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in {"src", "href"} and value:
                self.values.append(value)
            if name == "id" and value:
                self.ids.add(value)


def load_payload(path: Path, prefix: str) -> dict | list:
    source = path.read_text(encoding="utf-8").strip()
    start = source.find(prefix)
    assert start >= 0 and source.endswith(";"), path
    return json.loads(source[start + len(prefix):-1])


def check_paper_audit(primary: list[dict], extra: list[dict], papers: list[dict]) -> None:
    with (STUDY / "data/paper_audit.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["source_pdf", "numbered_set", "pages", "decision", "simulation", "reason"]
        rows = list(reader)
    assert len(rows) == 46
    assert rows == audit_rows(primary, extra, papers), "Paper audit is stale; run build_paper_audit.py"
    assert sum(row["decision"] == "included" for row in rows) == 29
    assert sum(row["decision"] == "excluded" for row in rows) == 1
    assert sum(row["decision"] == "supporting source" for row in rows) == 1


def check_papers(papers: list[dict], inventory: dict, *, check_sources: bool = True) -> None:
    validate(papers)
    assert [paper["number"] for paper in papers] == [*range(1, 22), *range(23, 31)]
    part_ids = [part[0] for part in PARTS]
    scored_parts = sum(paper["sections"][id]["mode"] != "unavailable" for paper in papers for id in part_ids)
    objective_items = sum(not question.get("disabled") for paper in papers for id in part_ids for question in paper["sections"][id]["questions"])
    full = [paper for paper in papers if all(
        paper["sections"][id]["mode"] != "unavailable"
        and all(not question.get("disabled") for question in paper["sections"][id]["questions"])
        for id in part_ids
    )]
    answer_signatures = {
        tuple(question["answer"] for id in part_ids for question in paper["sections"][id]["questions"])
        for paper in full
    }
    assert inventory == {
        "numberedSets": 30, "sourcePdfs": 45, "siteReferencePdfs": 1, "profiles": 29,
        "fullWrittenProfiles": len(full), "fullAudioSimulations": 0,
        "uniqueFullWrittenSets": len(answer_signatures),
        "scoredParts": scored_parts, "enabledObjectiveItems": objective_items,
        "excludedNumberedSets": [22],
    }
    assert (len(full), len(answer_signatures), scored_parts, objective_items) == (10, 9, 98, 714)
    used_cards: set[Path] = set()
    used_pages: set[Path] = set()
    for paper in papers:
        if check_sources:
            assert (ROOT / paper["source"]).is_file(), paper["source"]
        if paper["sourceKind"] == "Clean booklet":
            assert paper["sections"]["reading1"]["mode"] == "headlineCards"
            assert paper["sections"]["reading2"]["mode"] == "multipleCards"
            assert paper["sections"]["reading3"]["mode"] == "noticeCards"
            assert paper["sections"]["language1"]["mode"] == "grammarCards"
            assert paper["sections"]["language2"]["mode"] == "wordBankCards"
        for section in paper["sections"].values():
            image_refs = list(section.get("images", []))
            image_refs += [section[key] for key in ("headlinesImage", "passageImage", "noticeImage", "letterImage", "bankImage") if key in section]
            image_refs += [question["card"] for question in section.get("questions", []) if "card" in question]
            for image in image_refs:
                path = STUDY / image
                assert path.is_file() and path.stat().st_size > 1000, path
                if path.parent.name == "cards":
                    used_cards.add(path)
                if path.parent.name == "pages" and image in section.get("images", []):
                    used_pages.add(path)
    assert used_cards == set((STUDY / "resources/cards").glob("*.webp"))
    assert len(used_cards) == 288
    assert len(used_pages) == 39
    layers = load_payload(STUDY / "data/card_text.js", "window.TELC_CARD_TEXT = ")
    expected_urls = {str(path.relative_to(STUDY)) for path in used_cards | used_pages}
    assert set(layers) == expected_urls, "Every source card and prompt page needs selectable text"
    for url, layer in layers.items():
        assert layer["source"] in {"pdf", "ocr"} and 0 < layer["aspect"] < 5, url
        if "crop" in layer:
            left, top, width, height = layer["crop"]
            assert 0 <= left < 1 and 0 <= top < 1 and width > 0 and height > 0, url
            assert left + width <= 1.000001 and top + height <= 1.000001, url
        assert len(layer["words"]) >= 5, url
        if url.endswith(("-headlines.webp", "-notices.webp")):
            expected_choices = "abcdefghij" if url.endswith("-headlines.webp") else "abcdefghijkl"
            assert set(layer.get("choices", {})) == set(expected_choices), f"Missing choice regions: {url}"
            for box in layer["choices"].values():
                x, y, width, height = box
                assert 0 <= x < 1 and 0 <= y < 1 and width > 0 and height > 0, (url, box)
                assert x + width <= 1.00001 and y + height <= 1.00001, (url, box)
        for word in layer["words"]:
            assert len(word) in {5, 6} and isinstance(word[4], str) and word[4].strip(), url
            x, y, width, height = word[:4]
            assert 0 <= x <= 1 and 0 <= y <= 1 and 0 < width <= 1 and 0 < height <= 1, (url, word)
            if len(word) == 6:
                assert -15 <= word[5] <= 15, (url, word)
    with (STUDY / "data/card_text_audit.csv").open(newline="", encoding="utf-8") as stream:
        text_audit = list(csv.DictReader(stream))
    assert [row["card"] for row in text_audit] == list(layers)
    assert all(row["source"] == layers[row["card"]]["source"]
               and int(row["words"]) == len(layers[row["card"]]["words"])
               for row in text_audit)
    petra = next(p for p in papers if p["id"] == "petra")
    assert [q["number"] for q in petra["sections"]["language2"]["questions"] if q.get("disabled")] == [35]
    viktor = next(p for p in papers if p["id"] == "viktor")
    assert viktor["sections"]["language1"]["questions"][7]["answer"] == "a"
    assert viktor["sections"]["language2"]["questions"][8]["answer"] == "b"
    rita = next(p for p in papers if p["id"] == "rita")
    assert rita["sections"]["reading3"]["mode"] == "unavailable"
    assert [sum(not q.get("disabled") for q in rita["sections"][id]["questions"]) for id in part_ids] == [5, 5, 0, 10, 10]
    assert ["".join(q["answer"] for q in rita["sections"][id]["questions"]) for id in ["reading1", "reading2", "language1", "language2"]] == ["bcjag", "ccbac", "ccbabaacba", "hibmdoeank"]
    recovered = {paper["number"]: paper for paper in papers if paper["number"] in {19, 21, 24}}
    assert {number: [recovered[number]["sections"][id]["mode"] for id in part_ids] for number in recovered} == {
        19: ["headlines", "multiple", "notices", "cloze", "cloze"],
        21: ["unavailable", "multiple", "notices", "cloze", "cloze"],
        24: ["unavailable", "multiple", "notices", "cloze", "cloze"],
    }
    assert recovered[19]["id"] == "alex-cora"
    assert recovered[19]["sections"]["language1"]["questions"][4]["answer"] == "c"  # besonders gern
    assert recovered[21]["sections"]["reading2"]["questions"][1]["answer"] == "c"  # city habitats
    assert [q["answer"] for q in recovered[24]["sections"]["reading3"]["questions"]][::9] == ["x", "x"]
    for paper in recovered.values():
        task = paper["sections"]["writing"]["tasks"][0]
        assert len(task["points"]) == 4 and len(task["incoming"]) > 300


def check_vocabulary() -> None:
    sections: dict[str, list[str]] = {"words": [], "verbs": []}
    current = None
    for raw in (STUDY / "data/vocab.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("["):
            current = line[1:-1].split(":", 1)[0]
        elif line and not line.startswith("#"):
            term, meaning, example = line.split("|")
            assert term and meaning and example and current in sections
            sections[current].append(term.casefold())
    assert len(sections["words"]) == 300 and len(sections["verbs"]) == 100
    assert all(len(items) == len(set(items)) for items in sections.values())
    with (STUDY / "data/vocab_audit.csv").open(newline="", encoding="utf-8") as stream:
        audit = list(csv.DictReader(stream))
    assert [(row["list"], row["headword"].casefold()) for row in audit] == [
        (name, term) for name in sections for term in sections[name]
    ], "Vocabulary audit is stale; run audit_vocab.py"
    vocab = load_payload(STUDY / "data/vocab.js", "window.TELC_VOCAB = ")
    assert len(vocab["words"]) == 300 and len(vocab["verbs"]) == 100
    article_groups = json.loads((STUDY / "data/vocab_articles.json").read_text(encoding="utf-8"))
    articles = {term: article for article in ("der", "die", "das") for term in article_groups[article]}
    nouns = {entry["term"]: entry.get("article") for entry in vocab["words"] if entry["term"][0].isupper()}
    assert nouns == articles
    assert {entry["term"] for entry in vocab["words"] if entry.get("plural")} == set(article_groups["plural"])


def check_listening(papers: list[dict]) -> None:
    source = json.loads((STUDY / "data/listening_sources.json").read_text(encoding="utf-8"))
    assets = STUDY / "data/listening"
    assert not (issues := check_listening_assets(source, assets)), "\n".join(issues)
    assert (STUDY / "data/listening.js").read_text(encoding="utf-8") == generated_data(source, assets)
    assignments = [number for test in source["tests"] for number in test["pairedTestNumbers"]]
    assert sorted(assignments) == list(range(1, 31))
    assert all(assignments.count(paper["number"]) == 1 for paper in papers)
    assert all(test["pairedTestNumbers"] for test in source["tests"]), "Unused listening set in runtime catalog"
    count = len(source["tests"])
    print(f"OK: {count} listening sets, {count * 3} separate audio clips with complete German/English transcripts, {count * 20} questions, assigned across all 29 active tests.")


def check_html() -> None:
    for html in [STUDY / name for name in ("index.html", "plan.html", "practice.html")]:
        parser = Links()
        parser.feed(html.read_text(encoding="utf-8"))
        if html.name == "index.html":
            assert {"paper-select", "task-content", "score-result", "timer-display"} <= parser.ids
            assert {"data/vocab.js", "app.js"} <= {urlsplit(value).path for value in parser.values}
            app = (STUDY / "app.js").read_text(encoding="utf-8")
            assert all(f'"{script}"' in app for script in ("data/typed_papers.js", "data/card_text.js", "simulator.js"))
        for link in parser.values:
            if link.startswith(("http://", "https://", "data:", "#")):
                continue
            path = unquote(urlsplit(link).path)
            assert (html.parent / path).exists(), f"Broken local link in {html.name}: {link}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-only", action="store_true",
                        help="Check publishable content without requiring original research PDFs")
    args = parser.parse_args()
    primary = json.loads((STUDY / "data/corpus/manifest.json").read_text(encoding="utf-8"))
    extra = json.loads((STUDY / "data/supplemental/manifest.json").read_text(encoding="utf-8"))
    inventoried = {row["source"] for row in primary + extra}
    if not args.runtime_only:
        pdfs = {path for path in ROOT.rglob("*.pdf")
                if path.relative_to(ROOT).parts[0] not in {"research", "archive", "telc-b1-upload", ".git"}}
        original = {str(path.relative_to(ROOT)) for path in pdfs if path.relative_to(ROOT).parts[0] != "study"}
        all_pdfs = {str(path.relative_to(ROOT)) for path in pdfs}
        assert original == inventoried, f"PDF inventory mismatch: {original ^ inventoried}"
        assert all_pdfs == inventoried | {SITE_REFERENCE["source_pdf"]}
    assert len(primary) == 30 and len(extra) == 15 and len(inventoried) == 45
    assert [row["number"] for row in primary] == list(range(1, 31))
    assert sum(row["pages"] for row in primary + extra) == 723
    assert {row["source"] for row in extra} == set(SUPPLEMENTAL)
    for row in primary + extra:
        assert (ROOT / row["text"]).is_file(), row["text"]
        assert row["ocr_pages"] + row["text_pages"] == row["pages"]
    site_pdf = STUDY / "resources/telc_deutsch_b1_zd_uebungstest_1.pdf"
    assert site_pdf.is_file()
    payload = load_payload(STUDY / "data/typed_papers.js", "window.TELC_TYPED_PAPERS = ")
    papers = payload["papers"]
    check_papers(papers, payload["inventory"], check_sources=not args.runtime_only)
    check_paper_audit(primary, extra, papers)
    check_vocabulary()
    check_listening(papers)
    check_html()
    check_response_bank(check_only=True)
    if not args.runtime_only:
        print("OK: 46 source PDFs verified against the inventory.")
    print("OK: 30 numbered sets, 29 test profiles, 10 complete written profiles, 714 scoreable items, 288 source cards, 39 prompt pages, 300 words, 100 verbs.")


if __name__ == "__main__":
    main()
