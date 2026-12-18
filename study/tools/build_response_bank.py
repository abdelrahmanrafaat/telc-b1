"""Build and check the answer-sentence section in the offline study page."""

from __future__ import annotations

import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re


STUDY = Path(__file__).resolve().parents[1]
START = "<!-- response-bank:start -->"
END = "<!-- response-bank:end -->"


def load() -> tuple[dict, dict[int, dict]]:
    bank = json.loads((STUDY / "data/response_bank.json").read_text(encoding="utf-8"))
    source = (STUDY / "data/typed_papers.js").read_text(encoding="utf-8")
    tests = json.loads(source.split("=", 1)[1].strip().rstrip(";"))["papers"]
    return bank, {test["number"]: test for test in tests}


def validate(bank: dict, tests: dict[int, dict]) -> None:
    assert set(bank) == {"writing", "speaking"}
    seen: set[str] = set()
    for part in ("writing", "speaking"):
        section = bank[part]
        assert len(section["groups"]) == 5
        assert sum(len(group["sentences"]) for group in section["groups"]) == 25
        for group in section["groups"]:
            assert len(group["sentences"]) == 5
            assert group["tests"]
            assert all(number in tests and tests[number]["sections"][part]["mode"] == part for number in group["tests"])
            for sentence in group["sentences"]:
                german, english = sentence["de"], sentence["en"]
                assert german.endswith((".", "?", "!")) and "..." not in german and "\n" not in german
                assert english and german not in seen
                seen.add(german)
        for model in section["models"]:
            test = tests[model["test"]]
            source_section = test["sections"][part]
            assert source_section["mode"] == part
            if part == "writing":
                task = source_section["tasks"][model["task_index"]]
                assert len(model["covers"]) == len(task["points"])
                assert len(model["paragraphs"]) >= 3
                body_words = len(" ".join(model["paragraphs"][1:-1]).split())
                assert body_words >= task.get("minWords", 0), (model["test"], body_words)
            elif model["kind"] == "speech":
                assert len(" ".join(model["paragraphs"]).split()) >= 45
            else:
                assert model["kind"] == "dialogue" and len(model["turns"]) >= 6
                assert {turn["speaker"] for turn in model["turns"]} == {"A", "B"}
    assert len(seen) == 50
    assert len(bank["writing"]["models"]) == 4 and len(bank["speaking"]["models"]) == 3


def model_html(model: dict, part: str, tests: dict[int, dict]) -> list[str]:
    test = tests[model["test"]]
    label = f"Test {test['number']:02d} · {test['name']}"
    href = f"index.html?phase=simulation&amp;format={escape(test['id'])}&amp;stage={part}"
    lines = [
        '          <details class="response-model">',
        f'            <summary><span class="response-model-source">{escape(label)}</span><strong>{escape(model["title"])}</strong><span class="response-chevron" aria-hidden="true">⌄</span></summary>',
        '            <div class="response-model-body">',
        f'              <p class="response-model-context">{escape(model["context"])}</p>',
    ]
    if part == "writing":
        covers = "".join(f"<li>{escape(point)}</li>" for point in model["covers"])
        lines.append(f'              <ul class="response-coverage" aria-label="Points covered">{covers}</ul>')
        lines.append('              <div class="response-letter" lang="de">')
        lines.extend(f'                <p>{escape(paragraph).replace(chr(10), "<br>")}</p>' for paragraph in model["paragraphs"])
        lines.append('              </div>')
    elif model["kind"] == "speech":
        lines.append('              <div class="response-speech" lang="de">')
        lines.extend(f'                <p>{escape(paragraph)}</p>' for paragraph in model["paragraphs"])
        lines.append('              </div>')
    else:
        lines.append('              <div class="response-dialogue" lang="de">')
        for turn in model["turns"]:
            lines.append(f'                <div class="response-turn"><span aria-label="Speaker {turn["speaker"]}">{turn["speaker"]}</span><p>{escape(turn["text"])}</p></div>')
        lines.append('              </div>')
    lines += [
        f'              <a class="response-try" href="{href}">Try this test task →</a>',
        '            </div>',
        '          </details>',
    ]
    return lines


def render(bank: dict, tests: dict[int, dict]) -> str:
    cards = {}
    for part in ("writing", "speaking"):
        cards[part] = [
            {"id": f"{part}-{index}", "group": group["title"], **sentence}
            for index, (group, sentence) in enumerate(
                ((group, sentence) for group in bank[part]["groups"] for sentence in group["sentences"]), 1
            )
        ]
    payload = json.dumps(cards, ensure_ascii=False).replace("<", "\\u003c")
    lines = [
        f'      <script type="application/json" id="response-card-data">{payload}</script>',
        '      <div class="vocab-shell panel">',
        '        <div class="vocab-toolbar">',
        '          <div class="segmented" role="group" aria-label="Sentence deck">',
        '            <button type="button" class="active" data-response-part="writing" aria-pressed="true">Writing <span>25</span></button>',
        '            <button type="button" data-response-part="speaking" aria-pressed="false">Speaking <span>25</span></button>',
        '          </div>',
        '          <label class="check-label"><input id="response-review-only" type="checkbox"> Needs review only</label>',
        '        </div>',
        '        <div id="response-flashcard" class="flashcard sentence-card" aria-live="polite"></div>',
        '        <p id="response-empty" class="empty-state" hidden>All sentences in this deck are marked known. Uncheck “Needs review only” to see them again.</p>',
        '      </div>',
        '      <details class="panel response-panel response-examples">',
        '        <summary><span class="response-summary-copy"><strong>Full answer examples</strong></span><span class="response-chevron" aria-hidden="true">⌄</span></summary>',
        '        <div class="response-content">',
    ]
    for part in ("writing", "speaking"):
        lines.append(f'          <div class="response-models"><h3>{"Email" if part == "writing" else "Speaking"}</h3>')
        for model in bank[part]["models"]:
            lines.extend(model_html(model, part, tests))
        lines.append('          </div>')
    lines += ['        </div>', '      </details>']
    return "\n".join(lines)


class VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hidden = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.hidden += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.hidden -= 1

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def check_visible_copy() -> None:
    for name in ("index.html", "practice.html"):
        source = (STUDY / name).read_text(encoding="utf-8")
        parser = VisibleText()
        parser.feed(source)
        assert not re.search(r"\bpaper(s)?\b", " ".join(parser.parts), flags=re.I), name
    assert "listening-drill" not in (STUDY / "index.html").read_text(encoding="utf-8")
    assert "listening-drill" not in (STUDY / "app.js").read_text(encoding="utf-8")


def build(check_only: bool = False) -> None:
    bank, tests = load()
    validate(bank, tests)
    page = STUDY / "index.html"
    source = page.read_text(encoding="utf-8")
    assert source.count(START) == source.count(END) == 1
    before, rest = source.split(START, 1)
    old, after = rest.split(END, 1)
    generated = "\n" + "\n".join("  " + line for line in render(bank, tests).splitlines()) + "\n        "
    if check_only:
        assert old == generated, "Response bank HTML is stale; run build_response_bank.py"
        check_visible_copy()
    elif old != generated:
        page.write_text(before + START + generated + END + after, encoding="utf-8")
    print("OK: 50 answer sentences, 4 complete email examples, 3 speaking examples.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the generated section without changing files")
    args = parser.parse_args()
    build(args.check)
