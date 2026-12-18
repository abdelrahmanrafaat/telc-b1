#!/usr/bin/env python3
"""Catalog the supplied playlist and check listening assets before enabling them."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from import_listening_transcripts import check_transcripts


STUDY = Path(__file__).resolve().parents[1]
PLAYLIST = "https://www.youtube.com/playlist?list=PLrsXRzvIseAe2EAEL899clfXrSAylGg52"


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def catalog(initial_data: Path) -> dict:
    videos = {}
    for node in walk(json.loads(initial_data.read_text(encoding="utf-8"))):
        video = node.get("lockupViewModel", {})
        if video.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
            continue
        title = video["metadata"]["lockupMetadataViewModel"]["title"]["content"]
        match = re.search(r"MODELLTEST\s+(\d+)", title, re.I)
        if not match:
            continue
        number = int(match[1])
        badges = [
            item["thumbnailBadgeViewModel"]["text"]
            for item in walk(video["contentImage"])
            if "thumbnailBadgeViewModel" in item
        ]
        duration = next(text for text in badges if re.fullmatch(r"\d+:\d{2}", text))
        minutes, seconds = map(int, duration.split(":"))
        videos[number] = {
            "id": f"listening-{number:02d}",
            "number": number,
            "title": f"Listening test {number:02d}",
            "sourceTitle": title,
            "sourceUrl": f"https://www.youtube.com/watch?v={video['contentId']}",
            "durationSeconds": minutes * 60 + seconds,
            "pairedTestNumbers": [number * 2 - 1, number * 2],
        }
    if set(videos) != set(range(1, 16)):
        raise ValueError(f"Expected listening tests 1–15, found {sorted(videos)}")
    return {"playlist": PLAYLIST, "creator": "Deutsch B'darija", "tests": [videos[n] for n in sorted(videos)]}


def check(source: dict, asset_directory: Path, require_audio: bool = True) -> list[str]:
    issues = []
    audio_paths = set()
    for test in source["tests"]:
        test_id = test["id"]
        task_path = asset_directory / f"{test_id}.json"
        if not task_path.is_file():
            issues.append(f"{test_id}: questions, key, section timings and audio still required")
            continue
        task = json.loads(task_path.read_text(encoding="utf-8"))
        parts = task.get("parts", [])
        if len(parts) != 3:
            issues.append(f"{test_id}: expected three listening parts")
            continue
        numbers = []
        previous_end = 0
        for part_number, (part, count) in enumerate(zip(parts, (5, 10, 5)), 1):
            if part.get("number") != part_number:
                issues.append(f"{test_id}: expected part {part_number}")
            audio_path = part.get("audio", "missing")
            audio = STUDY / audio_path
            if require_audio and (not audio.is_file() or audio.stat().st_size < 1000):
                issues.append(f"{test_id}: part {part_number} audio file missing")
            if audio_path in audio_paths:
                issues.append(f"{test_id}: part {part_number} must have its own audio clip")
            audio_paths.add(audio_path)
            questions = part.get("questions", [])
            if len(questions) != count:
                issues.append(f"{test_id}: part {part.get('number')} needs {count} questions")
            for question in questions:
                numbers.append(question.get("number"))
                if not question.get("statement") or question.get("answer") not in ("r", "f"):
                    issues.append(f"{test_id}: incomplete question {question.get('number')}")
                if not question.get("en"):
                    issues.append(f"{test_id}: missing English review translation {question.get('number')}")
            start, end = part.get("startSeconds", -1), part.get("endSeconds", -1)
            if not 0 <= previous_end <= start < end <= test["durationSeconds"]:
                issues.append(f"{test_id}: invalid or overlapping section timings")
            previous_end = end
        if numbers != list(range(41, 61)):
            issues.append(f"{test_id}: expected question numbers 41–60")
        issues.extend(f"{test_id}: {issue}" for issue in check_transcripts(task))
        if not task.get("questionsVerified") or not task.get("keyVerified"):
            issues.append(f"{test_id}: questions and key need verification against the source")
    return issues


def generated_data(source: dict, asset_directory: Path) -> str:
    tests = []
    for item in source["tests"]:
        record = json.loads((asset_directory / f"{item['id']}.json").read_text(encoding="utf-8"))
        tests.append({key: item[key] for key in ("id", "number", "title", "sourceUrl", "pairedTestNumbers")} | {
            "parts": record["parts"],
        })
    return "// Generated by tools/import_listening.py.\nwindow.TELC_LISTENING = " + json.dumps({"tests": tests}, ensure_ascii=False, separators=(",", ":")) + ";\n"


def encode_audio(number: int, work: Path, asset_directory: Path) -> None:
    from imageio_ffmpeg import get_ffmpeg_exe

    record_path = asset_directory / f"listening-{number:02d}.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    source = next(work.glob(f"listening-{number:02d}.f*.m4a"), None)
    if source is None:
        source = STUDY / f"resources/listening/listening-{number:02d}.m4a"
    if not source.is_file():
        raise FileNotFoundError(f"Download source audio first with --download {number}")
    total_bytes = 0
    for part in record["parts"]:
        part["audio"] = f"resources/listening/listening-{number:02d}-teil-{part['number']}.m4a"
        target = STUDY / part["audio"]
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
            "-ss", str(part["startSeconds"]), "-i", str(source),
            "-t", str(part["endSeconds"] - part["startSeconds"]), "-vn",
            "-c:a", "aac", "-b:a", "48k", "-ac", "1", "-ar", "32000",
            "-movflags", "+faststart", str(target),
        ], check=True)
        total_bytes += target.stat().st_size
    record.pop("audio", None)
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Encoded listening {number:02d}: 3 clips, {total_bytes / 1024**2:.1f} MB.", flush=True)


def extract_frames(number: int, work: Path) -> None:
    from imageio_ffmpeg import get_ffmpeg_exe

    source = next(work.glob(f"listening-{number:02d}.f*.mp4"))
    target = work / f"scenes-{number:02d}"
    target.mkdir(exist_ok=True)
    log = target / "frames.log"
    times = re.findall(r"Parsed_showinfo.*? n:\s*(\d+).*?pts_time:([\d.]+)", log.read_text()) if log.is_file() else []
    if not times or len(list(target.glob("scene-*.png"))) != len(times):
        result = subprocess.run([
            get_ffmpeg_exe(), "-hide_banner", "-y", "-skip_frame", "nokey", "-i", str(source),
            "-vf", r"select=eq(n\,0)+gt(scene\,0.02),showinfo", "-fps_mode", "vfr",
            str(target / "scene-%03d.png"),
        ], capture_output=True, text=True, check=True)
        log.write_text(result.stderr, encoding="utf-8")
        times = re.findall(r"Parsed_showinfo.*? n:\s*(\d+).*?pts_time:([\d.]+)", result.stderr)
    scenes = []
    for frame, (_, time) in zip(sorted(target.glob("scene-*.png")), times):
        text = subprocess.run(["tesseract", str(frame.resolve()), "stdout", "-l", "deu", "--psm", "6"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
        frame.with_suffix(".txt").write_text(text, encoding="utf-8")
        scenes.append({"file": frame.name, "time": float(time), "text": text})
    (target / "scenes.json").write_text(json.dumps(scenes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Listening {number:02d}: extracted {len(scenes)} reference screens.", flush=True)


def draft_test(number: int, work: Path) -> None:
    scenes_path = work / f"scenes-{number:02d}/scenes.json"
    scenes = json.loads(scenes_path.read_text(encoding="utf-8"))
    parts = {}
    keys = None
    key_time = None
    for scene in scenes:
        text = scene["text"]
        if len(text) < 400 and len(re.findall(r"[RF]", text)) >= 15:
            candidate = re.findall(r"[RF]", text)
            if len(candidate) != 20:
                image = scenes_path.parent / scene["file"]
                key_text = subprocess.run([
                    "tesseract", str(image.resolve()), "stdout", "-l", "eng", "--psm", "6",
                    "-c", "tessedit_char_whitelist=0123456789RF",
                ], capture_output=True, text=True, errors="replace", check=True).stdout
                candidate = re.findall(r"[RF]", key_text)
            if len(candidate) == 20:
                keys = [letter.lower() for letter in candidate]
                key_time = min(key_time, scene["time"]) if key_time is not None else scene["time"]
            continue
        questions = []
        for line in text.splitlines():
            line = re.sub(r"\s+(?:E?[\[\]|]*[RF][\[\]|]*)+\s*$", "", line.strip())
            match = re.search(r"((?:4[1-9]|5\d|60))[.,]\s+(.+)", line)
            if match and match.start() <= 7:
                questions.append({"number": int(match[1]), "statement": match[2]})
            elif questions and line and re.match(r"^[A-Za-zÄÖÜäöü]", line):
                questions[-1]["statement"] += " " + line
        if not questions:
            continue
        part_number = 1 if questions[0]["number"] < 46 else 2 if questions[0]["number"] < 56 else 3
        if part_number not in parts or len(questions) > len(parts[part_number]["questions"]):
            parts[part_number] = {"number": part_number, "startSeconds": 0 if part_number == 1 else scene["time"], "questions": questions}
    if not keys or set(parts) != {1, 2, 3}:
        raise ValueError(f"Listening {number:02d}: cannot extract complete sections and 20 answer keys")
    for part_number, part in parts.items():
        part["audio"] = f"resources/listening/listening-{number:02d}-teil-{part_number}.m4a"
        part["endSeconds"] = parts[part_number + 1]["startSeconds"] if part_number < 3 else key_time
        for question in part["questions"]:
            question["answer"] = keys[question["number"] - 41]
    output = work / "drafts"
    output.mkdir(exist_ok=True)
    target = output / f"listening-{number:02d}.json"
    if target.exists():
        raise FileExistsError(f"Draft already exists; preserve reviewed corrections: {target}")
    target.write_text(json.dumps({
        "id": f"listening-{number:02d}",
        "questionsVerified": False, "keyVerified": False, "parts": [parts[n] for n in (1, 2, 3)],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Drafted listening {number:02d}; verify the questions and key before publishing.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, help="Saved YouTube ytInitialData JSON")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--download", type=int, nargs="+", help="Download numbered source audio and temporary question-reference video with yt-dlp")
    parser.add_argument("--work", type=Path, default=Path("/tmp/telc-listening-research"))
    parser.add_argument("--frames", type=int, nargs="+", help="Extract source question screens and OCR for review")
    parser.add_argument("--draft", type=int, nargs="+", help="Draft structured questions from reviewed reference screens")
    parser.add_argument("--encode", type=int, nargs="+", help="Create a separate compressed audio clip for each Teil, excluding the solutions")
    parser.add_argument("--build", action="store_true", help="Publish only complete, verified listening tests")
    parser.add_argument("--assets", type=Path, default=STUDY / "data/listening")
    args = parser.parse_args()
    target = STUDY / "data/listening_sources.json"
    if args.catalog:
        data = catalog(args.catalog)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Cataloged {len(data['tests'])} listening sources and 30 proposed test pairings.")
    if args.check:
        issues = check(json.loads(target.read_text(encoding="utf-8")), args.assets)
        for issue in issues:
            print(issue)
        if issues:
            raise SystemExit(1)
        expected = generated_data(json.loads(target.read_text(encoding="utf-8")), args.assets)
        if (STUDY / "data/listening.js").read_text(encoding="utf-8") != expected:
            raise SystemExit("Listening data is stale; run import_listening.py --build")
        count = len(json.loads(target.read_text(encoding="utf-8"))["tests"])
        print(f"All {count} listening sets have {count * 3} separate audio clips, complete German/English transcripts, questions, keys and valid timings.")
    if args.download:
        data = json.loads(target.read_text(encoding="utf-8"))
        requested = set(args.download)
        if not requested <= {test["number"] for test in data["tests"]}:
            parser.error("Listening numbers must exist in listening_sources.json")
        args.work.mkdir(parents=True, exist_ok=True)
        for test in data["tests"]:
            if test["number"] not in requested:
                continue
            subprocess.run([
                sys.executable, "-m", "yt_dlp", "--force-ipv4", "--no-playlist",
                "--js-runtimes", "node", "--socket-timeout", "15", "--retries", "1",
                "--sleep-requests", "1", "--no-progress", "--write-info-json",
                "-f", "bestaudio[ext=m4a],bestvideo[ext=mp4][height<=720]",
                "-o", str(args.work / f"{test['id']}.f%(format_id)s.%(ext)s"), test["sourceUrl"],
            ], check=True)
    if args.frames:
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda number: extract_frames(number, args.work), args.frames))
    if args.draft:
        for number in args.draft:
            draft_test(number, args.work)
    if args.encode:
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda number: encode_audio(number, args.work, args.assets), args.encode))
    if args.build:
        source = json.loads(target.read_text(encoding="utf-8"))
        issues = check(source, args.assets)
        if issues:
            raise SystemExit("\n".join(issues))
        (STUDY / "data/listening.js").write_text(generated_data(source, args.assets), encoding="utf-8")
        count = len(source["tests"])
        print(f"Built {count} listening sets, {count * 3} parts and {count * 20} objective questions.")


if __name__ == "__main__":
    main()
