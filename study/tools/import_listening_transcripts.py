#!/usr/bin/env python3
"""Import supplied German VTT captions without removing or rewriting their words."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil

from build_listening_evidence import checked_quote


STUDY = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def timestamp(value: str) -> float:
    result = 0.0
    for component in value.replace(",", ".").split(":"):
        result = result * 60 + float(component)
    return result


def read_vtt(path: Path) -> list[Cue]:
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if not text.startswith("WEBVTT"):
        raise ValueError(f"Not a WebVTT file: {path}")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        timing = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing is None:
            continue
        start, _, end, *_ = lines[timing].split()
        content = " ".join(lines[timing + 1:]).strip()
        if content:
            cues.append(Cue(timestamp(start), timestamp(end), content))
    if not cues or any(cue.start >= cue.end for cue in cues):
        raise ValueError(f"Missing captions or invalid cue timings: {path}")
    if any(right.start < left.start for left, right in zip(cues, cues[1:])):
        raise ValueError(f"Caption cues are out of order: {path}")
    return cues


def split_transcripts(cues: list[Cue], parts: list[dict]) -> list[str]:
    # A caption can contain the end of one Teil and the next model-test heading.
    segments = cues
    starts = [part["startSeconds"] for part in parts]
    for boundary in starts[1:]:
        divided = []
        for cue in segments:
            heading = re.search(r"\bmodelltest\b", cue.text, re.I)
            if cue.start < boundary < cue.end and heading:
                before, after = cue.text[:heading.start()].strip(), cue.text[heading.start():].strip()
                if before:
                    divided.append(Cue(cue.start, boundary, before))
                divided.append(Cue(boundary, cue.end, after))
            else:
                divided.append(cue)
        segments = divided

    grouped: list[list[Cue]] = [[] for _ in parts]
    for cue in segments:
        grouped[max(0, bisect_right(starts, cue.start) - 1)].append(cue)
    transcripts = []
    for group in grouped:
        paragraphs: list[list[str]] = []
        previous = None
        for cue in group:
            if previous is None or cue.start - previous.end >= 5 or re.match(r"Nummer\b", cue.text, re.I):
                paragraphs.append([])
            paragraphs[-1].append(cue.text)
            previous = cue
        transcripts.append("\n\n".join(" ".join(paragraph) for paragraph in paragraphs))

    original = " ".join(cue.text for cue in cues).split()
    imported = " ".join(transcripts).split()
    if imported != original or not all(transcripts):
        raise ValueError("Splitting changed caption words or produced an empty Teil")
    return transcripts


def check_transcripts(record: dict) -> list[str]:
    source = record.get("transcriptSource", {})
    path = STUDY / source.get("file", "missing")
    if not path.is_file():
        return ["original supplied captions are missing"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != source.get("sha256"):
        return ["original supplied captions have changed"]
    try:
        cues = read_vtt(path)
        expected = split_transcripts(cues, record["parts"])
    except (ValueError, KeyError) as error:
        return [str(error)]
    issues = []
    if len(cues) != source.get("cueCount"):
        issues.append("caption cue count changed")
    for part, german in zip(record["parts"], expected):
        transcript = part.get("transcript", {})
        if transcript.get("de") != german:
            issues.append(f"Teil {part['number']}: German transcript differs from the supplied captions")
        if not transcript.get("en", "").strip():
            issues.append(f"Teil {part['number']}: full English translation is missing")
        if "summary" in part:
            issues.append(f"Teil {part['number']}: summary was not replaced")
        for question in part.get("questions", []):
            try:
                checked_quote(part, question.get("evidence", {}).get("de", ""))
            except (ValueError, KeyError) as error:
                issues.append(f"Question {question['number']}: {error}")
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captions", type=Path, required=True, help="Folder containing the 15 supplied VTT files")
    parser.add_argument("--export", type=Path, help="Prepare German transcripts for translation without changing the app")
    parser.add_argument("--translations", type=Path, help="Prepared JSON with a complete English translation for each Teil")
    args = parser.parse_args()
    if not args.export and not args.translations:
        parser.error("Choose --export or --translations")
    files = {}
    for path in args.captions.glob("*.vtt"):
        match = re.search(r"MODELLTEST\s+(\d+)\b", path.name, re.I)
        if match:
            number = int(match[1])
            if number in files:
                raise ValueError(f"Multiple caption files match model test {number}")
            files[number] = path
    if set(files) != set(range(1, 16)):
        raise ValueError(f"Expected model tests 1–15; found {sorted(files)}")

    prepared = {}
    records = []
    for number, path in sorted(files.items()):
        record_path = STUDY / f"data/listening/listening-{number:02d}.json"
        record = json.loads(record_path.read_text(encoding="utf-8"))
        cues = read_vtt(path)
        german = split_transcripts(cues, record["parts"])
        prepared[record["id"]] = {str(i): {"de": text, "en": ""} for i, text in enumerate(german, 1)}
        record["transcriptSource"] = {
            "file": f"resources/listening/captions/listening-{number:02d}.de.vtt",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "format": "vtt", "language": "de", "autoGenerated": True, "cueCount": len(cues),
        }
        records.append((record_path, record, path))

    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(json.dumps(prepared, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Prepared 45 full German transcripts from {sum(item[1]['transcriptSource']['cueCount'] for item in records):,} caption cues.")
    if args.translations:
        translated = json.loads(args.translations.read_text(encoding="utf-8"))
        for _, record, _ in records:
            for part in record["parts"]:
                key = str(part["number"])
                transcript = translated[record["id"]][key]
                if transcript["de"] != prepared[record["id"]][key]["de"] or not transcript.get("en", "").strip():
                    raise ValueError(f"Missing translation or changed source: {record['id']} Teil {key}")
                part.pop("summary", None)
                part["transcript"] = {language: transcript[language] for language in ("de", "en")}
        for record_path, record, path in records:
            target = STUDY / record["transcriptSource"]["file"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Replaced summaries with 45 full German/English transcripts; original VTT files preserved.")


if __name__ == "__main__":
    main()
