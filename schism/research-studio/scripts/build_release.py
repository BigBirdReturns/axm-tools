#!/usr/bin/env python3
"""Build the deterministic Research Studio source and runnable public-experiment ZIP."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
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
    "scripts/build_release.py", "scripts/build_public_page.py",
    "examples/public-contact/README.md", "examples/public-contact/run.py",
    "examples/public-contact/simulate.py", "examples/public-contact/verify.py",
    "examples/public-contact/manifest.py", "examples/public-contact/requirements.txt",
    "examples/public-contact/scene.json", "examples/public-contact/experiment.json",
    "examples/public-contact/lineage.json", "examples/public-contact/SOURCE-MANIFEST.json",
    "examples/public-contact/engine/physics_v33.py",
)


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
    names += ("examples/public-contact/evidence/MANIFEST.json",) + evidence_names
    files = {name: (ROOT / name).read_bytes() for name in names}
    manifest = {"schema": "research-studio-source@1", "version": version,
                "scope": "Research reader source, focused tests, documentary ledger, scoped terms and authored public contact experiment with retained evidence",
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
    sums = {"research-studio-0.2.1-source.zip": "7d07d947d7f8cabe2808970f01be1026f15aa864c539211c9eeab3fbb97833de"}
    if sums_path.exists():
        sums.update({name: sha for sha, name in (line.split() for line in sums_path.read_text(encoding="ascii").splitlines() if line.strip())})
    sums[archive_path.name] = digest
    sums_path.write_text("".join(sha + "  " + name + "\n" for name, sha in sorted(sums.items())), encoding="ascii")
    print(json.dumps({"archive": str(archive_path), "bytes": len(payload), "sha256": digest,
                      "source_files": len(names)}, indent=2))


if __name__ == "__main__":
    main()
