#!/usr/bin/env python3
"""Build the deterministic Research Studio source and runnable public-experiment ZIP."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERIFIED_PINS = {}
FILES = (
    "LICENSE", "README.md", "QUALIFICATION.md", "supervise_service.py",
    "index.html", "base.css", "public.css", "public-experiment.js", "data/public-experiment.json",
    "app/LICENSE", "app/schism.json", "app/studio.py", "app/web/README.md",
    "app/web/app.js", "app/web/index.html", "app/web/style.css",
    "tests/test_studio.py", "tests/test_supervisor.py",
    "examples/room-reproduction/README.md", "examples/room-reproduction/reproduce.py",
    "examples/room-reproduction/task.py", "examples/room-reproduction/verify.py",
    "examples/documentary/README.md", "examples/documentary/findings.json",
    "examples/documentary/SHA256SUMS", "examples/documentary/run.py",
    "examples/documentary/implementations.json",
    "scripts/build_release.py", "scripts/build_public_page.py",
    "data/independent-review.json", "data/px4-license-reading.json",
    "data/retired-distributions.json", "data/release-history/release-0.2.2-acceptance.json",
    "data/release-history/release-0.2.3-acceptance.json", "data/release-history/review-0.2.3.json",
    "data/retained-records.json", "data/retained-records-result.json", "data/continuation-experiment.json",
    "data/upstream-implementations.json",
    "examples/public-contact/README.md", "examples/public-contact/run.py",
    "examples/public-contact/simulate.py", "examples/public-contact/verify.py",
    "examples/public-contact/manifest.py", "examples/public-contact/requirements.txt",
    "examples/public-contact/scene.json", "examples/public-contact/experiment.json",
    "examples/public-contact/lineage.json", "examples/public-contact/SOURCE-MANIFEST.json",
    "examples/public-contact/engine/physics_v33.py",
)


def canonical_member(name):
    relative = PurePosixPath(name)
    if not isinstance(name, str) or relative.is_absolute() or ".." in relative.parts or "\\" in name or relative.as_posix() != name:
        raise ValueError("Release member must be a canonical relative path")
    path = (ROOT / name).resolve(strict=True)
    if not path.is_relative_to(ROOT):
        raise ValueError("Release member escapes source root")
    return path


def manifested_files(directory, manifest_name):
    """Read only manifest-declared case/evidence files, checking exact identity."""
    manifest_path = directory / manifest_name
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    declared = manifest["files"]
    rows = ([dict(pin, path=name) for name, pin in declared.items()]
            if isinstance(declared, dict) else declared)
    names = []
    for row in rows:
        relative = Path(row["path"])
        path = (directory / relative).resolve(strict=True)
        if relative.is_absolute() or not path.is_relative_to(directory.resolve()):
            raise ValueError("Manifest path escapes its directory")
        data = path.read_bytes()
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Manifested file differs: " + row["path"])
        name = path.relative_to(ROOT.resolve()).as_posix()
        canonical_member(name)
        VERIFIED_PINS[name] = (row["bytes"], row["sha256"])
        names.append(name)
    names.append(manifest_path.relative_to(ROOT).as_posix())
    return tuple(names)


def main():
    version = json.loads((ROOT / "app/schism.json").read_text(encoding="utf-8"))["version"]
    prefix = f"research-studio-{version}"
    public = json.loads((ROOT / "data/public-experiment.json").read_text(encoding="utf-8"))
    result_path = ROOT / "examples/public-contact/evidence/linux/results.json"
    recorded = json.loads(result_path.read_text(encoding="utf-8"))
    if public["results_sha256"] != hashlib.sha256(result_path.read_bytes()).hexdigest():
        raise ValueError("Public replay identifies a different experiment result")
    if public["source_manifest_sha256"] != recorded["source_manifest_sha256"]:
        raise ValueError("Public replay identifies a different experiment source")
    if len(public["cases"]) != len(recorded["cases"]):
        raise ValueError("Public replay case count differs")
    for shown, retained in zip(public["cases"], recorded["cases"]):
        for key in ("id", "world_variant", "timestep_s", "frames", "fps", "frame_times_s"):
            if shown[key] != retained[key]:
                raise ValueError("Public replay case metadata differs: " + key)
        expected_balls = [{key: value for key, value in ball.items() if key != "velocity"}
                          for ball in retained["balls"]]
        if shown["balls"] != expected_balls:
            raise ValueError("Public replay coordinates differ from the recorded result")
    names = FILES + tuple("examples/documentary/records/" + vendor["id"] + ".json" for vendor in
                         json.loads((ROOT / "examples/documentary/findings.json").read_text(encoding="utf-8"))["vendors"])
    implementation_index = json.loads((ROOT / "examples/documentary/implementations.json").read_text(encoding="utf-8"))
    for row in implementation_index["records"]:
        name = "examples/documentary/" + row["execution_file"]
        path = canonical_member(name)
        if not path.is_relative_to((ROOT / "examples/documentary").resolve()):
            raise ValueError("Documentary execution source escapes its fixture")
        names += (name,)
    for line in (ROOT / "examples/documentary/SHA256SUMS").read_text(encoding="ascii").splitlines():
        if not line.strip():
            continue
        digest, relative = line.split()
        name = "examples/documentary/" + relative
        path = canonical_member(name)
        if not path.is_relative_to((ROOT / "examples/documentary").resolve()):
            raise ValueError("Documentary pin escapes its fixture")
        VERIFIED_PINS[name] = (path.stat().st_size, digest)
    evidence_root = ROOT / "examples/public-contact/evidence"
    evidence_manifest = json.loads((evidence_root / "MANIFEST.json").read_text(encoding="utf-8"))
    evidence_names = tuple("examples/public-contact/evidence/" + row["path"] for row in evidence_manifest["files"])
    for row in evidence_manifest["files"]:
        file_path = (evidence_root / row["path"]).resolve(strict=True)
        if not file_path.is_relative_to(evidence_root.resolve()):
            raise ValueError("Evidence path escapes its directory")
        data = file_path.read_bytes()
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Retained public evidence differs: " + row["path"])
        VERIFIED_PINS["examples/public-contact/evidence/" + row["path"]] = (row["bytes"], row["sha256"])
    names += ("examples/public-contact/evidence/MANIFEST.json",) + evidence_names
    px4 = ROOT / "examples/px4-passive"
    names += manifested_files(px4, "SOURCE-MANIFEST.json")
    names += manifested_files(px4 / "evidence", "MANIFEST.json")
    for example in ("retained-records", "continuation"):
        names += manifested_files(ROOT / "examples" / example, "SOURCE-MANIFEST.json")
    names += manifested_files(ROOT / "examples/continuation/evidence", "MANIFEST.json")
    if len(names) != len(set(names)):
        raise ValueError("Duplicate release member")
    files = {}
    for name in names:
        data = canonical_member(name).read_bytes()
        if name in VERIFIED_PINS:
            size, digest = VERIFIED_PINS[name]
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Source changed before archive capture: " + name)
        files[name] = data
    if any(name not in files for name in VERIFIED_PINS):
        raise ValueError("A pinned source is missing from the archive")
    manifest = {"schema": "research-studio-source@1", "version": version,
                "scope": "Research reader, complete retained-data replay, native inert-physics checkpoint and continuation, documentary ledger and terms, upstream passive execution, in-house reproduction reports and scoped execution evidence",
                "files": [{"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                          for name, data in sorted(files.items())]}
    files["SOURCE-MANIFEST.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(prefix + "/" + name, date_time=(2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    destination = ROOT / "downloads"
    destination.mkdir(exist_ok=True)
    archive_path = destination / f"{prefix}-source.zip"
    payload = buffer.getvalue()
    archive_path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    sums_path = destination / "SHA256SUMS"
    # Active distribution has one immutable edition. Earlier identities remain in
    # data/retired-distributions.json; rebuilding never restores retired links.
    sums_path.write_text(digest + "  " + archive_path.name + "\n", encoding="ascii")
    print(json.dumps({"archive": str(archive_path), "bytes": len(payload), "sha256": digest,
                      "source_files": len(names)}, indent=2))


if __name__ == "__main__":
    main()
