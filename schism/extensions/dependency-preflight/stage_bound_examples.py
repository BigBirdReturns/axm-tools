#!/usr/bin/env python3
"""Stage two explicit civilian tasks for the existing signed Stack lifecycle.

The replay example requires the retained private evidence directory explicitly.
It carries passive verification sources only; no live control code is copied.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPLAY_MANIFEST_SHA256 = "a97aac4e425d9c2edf97d73a8cdc7cf368db8df023da6e17858c87f6742eb3b6"


def hashed(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def stage(schism_root, replay_source, out):
    schism_root, replay_source = Path(schism_root).resolve(), Path(replay_source).resolve()
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    inputs = out / "inputs"
    inputs.mkdir()
    source_rows = []
    apps = {}

    def copy(src, dst):
        dst.parent.mkdir(parents=True, exist_ok=True)
        raw = src.read_bytes()
        dst.write_bytes(raw)
        source_rows.append({"source": str(src), "destination": str(dst.relative_to(out)),
                            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})

    def app(name, label, command, bindings, rights):
        target = out / name
        target.mkdir()
        application = {"id": name, "version": "0.1.0", "data_schema": "1"}
        for helper in ("bound_task.py", "preflight.py", "BASE_SOURCE.json"):
            copy(HERE / helper, target / helper)
        copy(schism_root / "stack" / "LICENSE", target / "LICENSE")
        manifest = {"schema": "schism.application/v1", **application, "name": label,
                    "kind": "task", "command": ["{python}", "bound_task.py"],
                    "environment": {}, "secret_env": ["AXM_DISPATCH_BINDINGS"],
                    "task_timeout": 60, "stop_timeout": 3}
        prerequisite = {"schema": "schism.dependency-support/v1", "application": application,
                        "platform": {"systems": ["Linux", "Windows"], "architectures": ["x86_64"]},
                        "executables": [{"id": "python", "kind": "python", "implementation": "CPython",
                                         "minimum_version": [3, 11, 0], "sha256": None}],
                        "inputs": [{"id": key, "bytes": path.stat().st_size, "sha256": hashed(path),
                                    "purpose": "Exact read-only input snapshot consumed by this signed task"}
                                   for key, (path, _name) in bindings.items()],
                        "rights": rights,
                        "support": {"status": "not_committed", "provider": None,
                                    "terms_path": None, "terms_sha256": None}}
        dispatch = {"schema": "schism.dependency-dispatch/v1", "application": application,
                    "command": command,
                    "input_destinations": {key: name for key, (_path, name) in bindings.items()}}
        write(target / "schism.json", manifest)
        write(target / "dependency-support.json", prerequisite)
        write(target / "dependency-dispatch.json", dispatch)
        apps[name] = {"source": str(target), "inputs": {key: str(path) for key, (path, _name) in bindings.items()},
                      "application": application}
        return target

    license_hash = hashed(schism_root / "stack" / "LICENSE")
    common_rights = [{"component": "dispatch-adapter-and-csv-source", "status": "license_text_supplied",
                      "path": "LICENSE", "sha256": license_hash},
                     {"component": "python-runtime", "status": "recipient_supplied", "path": None, "sha256": None}]
    csv = inputs / "input.csv"
    csv.write_bytes(b"name,value,cost\nalpha,2,1.5\nbeta,4,2.5\ngamma,6,3.5\n")
    target = app("csv-summary-bound", "CSV summary with bound inputs",
                 ["{python}", "{release}/summarize.py", "{input:csv-input}", "{data}/summary.json"],
                 {"csv-input": (csv, "input.csv")}, common_rights)
    copy(schism_root / "stack" / "examples" / "csv-summary" / "summarize.py", target / "summarize.py")

    manifest = replay_source / "replay-manifest.json"
    if hashed(manifest) != REPLAY_MANIFEST_SHA256:
        raise ValueError("Replay manifest differs from the independently retained expectation")
    verification = subprocess.run([sys.executable, "-B", str(replay_source / "source" / "verify_replay.py"),
                                   str(manifest), "--expected-manifest-sha256", REPLAY_MANIFEST_SHA256],
                                  capture_output=True, text=True, timeout=30, check=True)
    original = json.loads(manifest.read_text())
    replay_inputs = inputs / "replay"
    replay_inputs.mkdir()
    bindings = {}
    for key, name in (("manifest", "replay-manifest.json"), ("record", original["record"]["file"]),
                      ("replay", original["replay"]["file"]), ("validation", original["validation"]["file"])):
        if Path(name).name != name:
            raise ValueError("Replay source member must be a single filename")
        copy(replay_source / name, replay_inputs / name)
        bindings[key] = (replay_inputs / name, name)
    replay_rights = [dict(common_rights[0], component="dispatch-adapter"), common_rights[1],
                     {"component": "retained-private-replay-sources-and-records", "status": "unresolved",
                      "path": None, "sha256": None}]
    target = app("passive-replay-check", "Verify retained simulation replay",
                 ["{python}", "{release}/source/verify_replay.py", "{input:manifest}",
                  "--expected-manifest-sha256", REPLAY_MANIFEST_SHA256], bindings, replay_rights)
    for name in ("verify_replay.py", "record.py"):
        copy(replay_source / "source" / name, target / "source" / name)
    receipt = {"schema": "schism.bound-examples-stage/v1", "apps": apps, "source_bindings": source_rows,
               "replay_source_verification": json.loads(verification.stdout),
               "replay_distribution": "Private recipient qualification; source licensing remains unresolved",
               "controller": str(schism_root / "stack")}
    write(out / "STAGING.json", receipt)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schism-root", type=Path, required=True)
    parser.add_argument("--replay-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(stage(args.schism_root, args.replay_source, args.out), indent=2))
