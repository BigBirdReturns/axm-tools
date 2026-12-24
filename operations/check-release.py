#!/usr/bin/env python3
"""Recompute Operations and verify the exact page and media being published.

Python standard library only. Browser acceptance runs separately against the
same committed page. All generated files stay in --out, outside the site tree.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
GATE_STEP = """      - name: Qualify the operations page before publishing the shared site
        uses: ./.github/actions/qualify-operations
"""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def identity(path: Path) -> dict:
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def run(command: list[str], *, cwd: Path, log: Path) -> None:
    result = subprocess.run(command, cwd=cwd, text=True, encoding="utf-8",
                            errors="replace", stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    log.write_text(result.stdout, encoding="utf-8", newline="\n")
    print(result.stdout, end="", flush=True)
    require(result.returncode == 0,
            f"Command failed ({result.returncode}): {' '.join(command)}; see {log}")


def safe_file(base: Path, relative: str) -> Path:
    require(isinstance(relative, str) and bool(relative), "An asset path is required")
    pure = PurePosixPath(relative)
    require(not pure.is_absolute() and ".." not in pure.parts and "\\" not in relative,
            f"Asset path must stay within its owner directory: {relative}")
    candidate = base.joinpath(*pure.parts).resolve()
    require(candidate.is_relative_to(base.resolve()), f"Asset escapes its owner: {relative}")
    require(candidate.is_file(), f"Missing asset: {candidate}")
    return candidate


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "a":
            values = dict(attrs)
            if values.get("href"):
                self.hrefs.add(values["href"])


def publisher_gates(root: Path = ROOT) -> list[str]:
    """Every existing full-site publisher must run the gate in the upload job."""
    publishers = []
    directory = root / ".github" / "workflows"
    for path in sorted([*directory.glob("*.yml"), *directory.glob("*.yaml")]):
        text = path.read_text(encoding="utf-8")
        # Jobs use the repository's established two-space YAML indentation.
        # A future publisher with another layout must be qualified explicitly.
        jobs = re.split(r"(?m)^  [A-Za-z0-9_-]+:\s*$", text)
        uploads = 0
        for job in jobs:
            if not re.search(r"uses:\s*actions/upload-pages-artifact@", job):
                continue
            uploads += 1
            steps = re.split(r"(?m)(?=^      - )", job)
            seen_gate = False
            for step in steps:
                if "uses: ./.github/actions/qualify-operations" in step:
                    require(step.strip() == GATE_STEP.strip(),
                            f"The Operations publication gate must be unconditional: {path.name}")
                    seen_gate = True
                if re.search(r"uses:\s*actions/upload-pages-artifact@", step):
                    require(seen_gate, f"Pages upload lacks the Operations gate in its job: {path.name}")
        if uploads:
            publishers.append(path.name)
    require(publishers, "No Pages publisher was inspected")
    return publishers


def compare_route(rebuilt: Path, published: Path) -> dict:
    require((rebuilt / "index.html").read_bytes() == (published / "index.html").read_bytes(),
            "Published index.html differs from a fresh build of the retained source")
    rebuilt_files = {file.relative_to(rebuilt).as_posix(): identity(file)
                     for file in rebuilt.rglob("*") if file.is_file()}
    published_files = {file.relative_to(published).as_posix(): identity(file)
                       for file in published.rglob("*") if file.is_file()}
    require(rebuilt_files == published_files,
            "Published route file set or bytes differ from the complete fresh build")
    return rebuilt_files


def probe(path: Path, executable: str) -> dict:
    result = subprocess.run(
        [executable, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=True,
    )
    return json.loads(result.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--node", default="node")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    out = args.out.resolve()
    require(not out.is_relative_to(ROOT.resolve()), "Acceptance output must be outside the public site tree")
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / "release-report.json"
    report = {"schema": "axm-operations-release-acceptance/1", "status": "RUNNING",
              "started_at": datetime.now(timezone.utc).isoformat()}
    try:
        report["commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        report["publishers"] = publisher_gates()
        engines = {}
        for name in ("core.js", "commons-core.js"):
            actual = SOURCE / "engine" / name
            donor = ROOT / "cesmii-proof" / "workbench" / name
            require(actual.read_bytes() == donor.read_bytes(),
                    f"Operations engine differs from the existing workbench: {name}")
            engines[name] = identity(actual)
        report["engine_files"] = engines
        report["engine_sha256"] = hashlib.sha256(
            (SOURCE / "engine/core.js").read_bytes() + b"\n" +
            (SOURCE / "engine/commons-core.js").read_bytes()).hexdigest()
        verifier = ROOT / "cesmii-proof/workbench/verify-capsule.cjs"
        report["existing_verifier"] = identity(verifier)
        report["operation_test_source"] = identity(SOURCE / "test.cjs")

        media = json.loads((SOURCE / "media-manifest.json").read_text(encoding="utf-8"))
        require(media.get("schema") == "axm-operations-media/1", "Unsupported media manifest")
        for relative, expected in media["story_sources"].items():
            require(identity(safe_file(SOURCE, relative)) == expected,
                    f"The recorded story's model or runtime changed and needs media requalification: {relative}")
        report["recorded_story_sources"] = media["story_sources"]
        plant_name = media.get("plant")
        require(plant_name == "la-criolla", "The publication gate requires the La Criolla model")
        source_plant = SOURCE / "plants" / plant_name
        published = SOURCE / plant_name
        report["source_files"] = {
            file.relative_to(SOURCE).as_posix(): identity(file)
            for file in sorted(SOURCE.rglob("*"))
            if file.is_file() and file.relative_to(SOURCE).parts[0] not in
            {plant_name, "out", ".git"} and
            "__pycache__" not in file.parts and file.suffix != ".pyc"
        }
        page = json.loads((source_plant / "page.json").read_text(encoding="utf-8"))
        require(page["operations"] == ["own-brand.json", "private-label.json"],
                "Both modeled production lines must remain in the published example")
        timing = json.loads((source_plant / "show-times.json").read_text(encoding="utf-8"))
        require(timing.get("file") == media["narration"]["published"],
                "Narration timing and published audio path disagree")

        # Copy only the component's canonical source, keeping build and test
        # writes out of the tracked tree and the Pages artifact.
        work = out / "source"
        require(not work.exists(), f"Use a fresh acceptance output directory: {out}")
        shutil.copytree(SOURCE, work, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "*.pyc", "out", plant_name))
        # copytree's name-only ignore would also omit plants/la-criolla.
        shutil.copytree(source_plant, work / "plants" / plant_name)
        plant = work / "plants" / plant_name
        run([args.node, str(work / "test.cjs"), str(plant), str(verifier)],
            cwd=work, log=out / "model-test.log")
        tests = json.loads((plant / "test-report.json").read_text(encoding="utf-8"))
        require(tests.get("status") == "PASS" and tests.get("total", 0) > 0 and
                tests.get("passed") == tests["total"] and
                all(check.get("pass") for check in tests["checks"]),
                "The unchanged operation tests did not pass completely")
        require(tests["engine_sha256"] == report["engine_sha256"], "Tested engine identity differs")
        shutil.copy2(plant / "test-report.json", out / "model-test-report.json")
        report["model_tests"] = {key: tests[key] for key in ("status", "passed", "total")}
        rebuilt_route = out / "rebuilt-route"
        run([sys.executable, str(work / "build.py"), str(plant),
             "--output-dir", str(rebuilt_route), "--publish"],
            cwd=work, log=out / "build.log")
        deployed = published / "index.html"
        report["route"] = compare_route(rebuilt_route, published)
        report["page"] = {"path": deployed.relative_to(ROOT).as_posix(), **identity(deployed)}
        html = deployed.read_text(encoding="utf-8")
        show = json.JSONDecoder().raw_decode(html.split("window.AXM_SHOW=", 1)[1])[0]
        require(show["voice"] == media["narration"]["published"],
                "The published walkthrough does not use its retained narration")
        report["walkthrough_seconds"] = show["seconds"]
        require("Every number here is an example" in html and
                "Not La Criolla's own system" in html,
                "The published page must retain its example and ownership boundaries")
        links = Links()
        links.feed(html)
        local_links = set()
        for href in links.hrefs:
            parsed = urlsplit(href)
            if not parsed.scheme and not parsed.netloc:
                local_links.add(unquote(parsed.path))

        assets = [media["narration"], *media["videos"]]
        require(len(media["videos"]) == 2 and
                {item["shape"] for item in media["videos"]} == {"landscape", "portrait"},
                "The manifest must retain both completed video shapes")
        report["media"] = []
        for item in assets:
            original = safe_file(SOURCE, item["source"])
            released = safe_file(published, item["published"])
            expected = {key: item[key] for key in ("bytes", "sha256")}
            require(identity(original) == expected, f"Source media changed: {item['source']}")
            require(identity(released) == expected, f"Published media differs: {item['published']}")
            rebuilt = safe_file(rebuilt_route, item["published"])
            require(identity(rebuilt) == expected, f"Build did not retain media: {item['published']}")
            metadata = probe(released, args.ffprobe)
            videos = [stream for stream in metadata["streams"] if stream["codec_type"] == "video"]
            audio = [stream for stream in metadata["streams"] if stream["codec_type"] == "audio"]
            require(len(audio) == 1, f"Media must retain one narration stream: {item['published']}")
            duration = float(metadata["format"]["duration"])
            require(abs(duration - item["seconds"]) <= 0.15,
                    f"Media duration differs from its retained identity: {item['published']}")
            observation = {"path": item["published"], **expected, "seconds": duration,
                           "audio_codec": audio[0]["codec_name"]}
            if item in media["videos"]:
                require(item["published"] in local_links,
                        f"The completed film must be linked on the page: {item['published']}")
                require(len(videos) == 1 and videos[0]["codec_name"] == "h264" and
                        audio[0]["codec_name"] == "aac", f"Browser video codec mismatch: {item['published']}")
                width, height = videos[0]["width"], videos[0]["height"]
                require((width, height) == (item["width"], item["height"]),
                        f"Video dimensions differ: {item['published']}")
                require((width > height) == (item["shape"] == "landscape"),
                        f"Video shape differs: {item['published']}")
                require(videos[0]["pix_fmt"] == item["pixel_format"] and
                        int(videos[0]["nb_frames"]) == item["frames"],
                        f"Video frames or pixel format differ: {item['published']}")
                expected_seconds = math.ceil(show["seconds"] * item["fps"]) / item["fps"]
                require(abs(duration - expected_seconds) < 0.05,
                        f"Video no longer covers the complete timed walkthrough: {item['published']}")
                observation.update(width=width, height=height, video_codec=videos[0]["codec_name"])
            else:
                require(not videos and audio[0]["codec_name"] == "mp3", "Narration must remain the existing MP3")
            run([args.ffmpeg, "-v", "error", "-xerror", "-threads", "2", "-i", str(released),
                 "-f", "null", "-"],
                cwd=ROOT, log=out / (Path(item["published"]).stem + "-decode.log"))
            observation["complete_decode"] = "PASS"
            report["media"].append(observation)
        report["supporting_assets"] = []
        for item in media.get("supporting_assets", []):
            original = safe_file(SOURCE, item["source"])
            released = safe_file(published, item["published"])
            expected = {key: item[key] for key in ("bytes", "sha256")}
            require(identity(original) == expected and identity(released) == expected,
                    f"Supporting media differs: {item['published']}")
            report["supporting_assets"].append({"path": item["published"], **expected})
        report["status"] = "PASS"
        print(f"PASS {tests['passed']}/{tests['total']} model checks; exact page, narration and both films; "
              f"{len(report['publishers'])} gated Pages publishers", flush=True)
        return 0
    except Exception as exc:
        report.update(status="FAIL", error=str(exc))
        print("OPERATIONS PUBLICATION HELD: " + str(exc), file=sys.stderr, flush=True)
        return 1
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(main())
