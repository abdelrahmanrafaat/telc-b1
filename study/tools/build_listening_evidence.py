#!/usr/bin/env python3
"""Suggest listening excerpts, then publish reviewed quotes from the supplied captions."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re


STUDY = Path(__file__).resolve().parents[1]
PLAN = STUDY / "data/listening_evidence.json"
STOP = set("aber alle allem allen alles als also am an andere anderen auch auf aus bei bin bis das dass dein dem den der des dich die diese diesem diesen dieser dieses dir doch du durch ein eine einem einen einer eines er es etwas für ganz geht gibt haben hat hätte ich im in ist ja kann keine keinen kein können man mehr mein meine mit muss nach nicht noch nun nur ob oder schon sehr sich sie sind so soll sollen sprecher sprecherin text texte und uns unser unsere vom von vor war waren was weil wenn werden wie wieder wir wird wo zu zum zur über hören hören sie aufgabe aufgaben nummer lesen jetzt einmal zweimal".split())


def terms(text):
    words = re.findall(r"[a-zäöüß]+", text.lower())
    return [re.sub(r"(?:ern|en|er|es|e|n|s)$", "", word) for word in words if word not in STOP and len(word) > 2]


def scope(text, part, number):
    if part == 2:
        return 0, len(text)
    markers = [match for match in re.finditer(r"\bNummer\s+(4[1-5]|5[6-9]|60)\b(?!\s+bis)", text, re.I)]
    own = next((match for match in markers if int(match[1]) == number), None)
    if own is None:
        return 0, len(text)
    end = next((match.start() for match in markers if match.start() > own.start() and int(match[1]) != number), len(text))
    return own.end(), end


def suggestion(part, question):
    text = " ".join(part["transcript"]["de"].split())
    first, last = scope(text, part["number"], question["number"])
    words = list(re.finditer(r"\S+", text[first:last]))
    if len(words) <= 65:
        return text[first:last].strip()
    query = set(terms(question["statement"]))
    document = Counter(terms(text))
    weights = {term: math.log(2 + sum(document.values()) / (1 + document[term])) for term in query}
    best = None
    for i in range(0, max(1, len(words) - 25), 3):
        end = min(len(words), i + 55)
        candidate = text[first + words[i].start():first + words[end - 1].end()]
        found = set(terms(candidate))
        score = sum(weight for term, weight in weights.items() if any(term == word or (min(len(term), len(word)) >= 5 and (term.startswith(word) or word.startswith(term))) for word in found))
        if best is None or score > best[0]:
            best = (score, candidate)
    return best[1]


def checked_quote(part, quote):
    normalized = " ".join(quote.split())
    source = " ".join(part["transcript"]["de"].split())
    if not normalized or normalized not in source:
        raise ValueError(f"Quote is not verbatim in Teil {part['number']}: {normalized[:100]}")
    if len(normalized.split()) > 140:
        raise ValueError(f"Quote is too long for question feedback: {len(normalized.split())} words")
    return normalized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suggest", type=Path, help="Write unreviewed candidate quotes to this file")
    parser.add_argument("--apply", type=Path, nargs="?", const=PLAN, help="Publish reviewed German quotes from this JSON file")
    args = parser.parse_args()
    if not args.suggest and not args.apply:
        parser.error("Choose --suggest or --apply")
    sources = json.loads((STUDY / "data/listening_sources.json").read_text(encoding="utf-8"))["tests"]
    paths = [STUDY / "data/listening" / f"{source['id']}.json" for source in sources]
    records = [(path, json.loads(path.read_text(encoding="utf-8"))) for path in paths]
    if args.suggest:
        draft = {record["id"]: {str(question["number"]): {"de": suggestion(part, question)} for part in record["parts"] for question in part["questions"]} for _, record in records}
        args.suggest.parent.mkdir(parents=True, exist_ok=True)
        args.suggest.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Drafted {len(records) * 20} candidates. Review each question and its source context before publishing.")
    if args.apply:
        plan = json.loads(args.apply.read_text(encoding="utf-8"))
        if set(plan) != {record["id"] for _, record in records}:
            raise ValueError("Expected reviewed quotes for exactly the active listening sets")
        count = 0
        for _, record in records:
            quotes = plan[record["id"]]
            if set(quotes) != {str(n) for n in range(41, 61)}:
                raise ValueError(f"Expected one quote for every question in {record['id']}")
            for part in record["parts"]:
                for question in part["questions"]:
                    evidence = quotes[str(question["number"])]
                    question["evidence"] = {"de": checked_quote(part, evidence["de"])}
                    count += 1
        for path, record in records:
            path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Published {count} reviewed, verbatim question quotes across {len(records)} listening sets.")


if __name__ == "__main__":
    main()
