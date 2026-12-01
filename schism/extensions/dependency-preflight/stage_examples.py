#!/usr/bin/env python3
"""Copy the exact shipped civilian examples into a new sidecar staging tree."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
LICENSE_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
SOURCES = {
    "csv-summary": {"source": "stack/examples/csv-summary", "license": "stack/LICENSE", "files": {
        "schism.json": "409a99392306a337f18c357df15188cc4d62d7c24c73bd70aef590fba3616143",
        "summarize.py": "d75e61f73f1a97e3611d73e84fc3b399060d175c5eecab393faa8fa3b86f6410"}},
    "fieldnotes": {"source": "fieldnotes/versions/1.1.0", "license": "fieldnotes/LICENSE", "files": {
        "app.js": "e532b225e9628576cdc0c3c897df356f61813bb72e994ef053f8981b8b551a16",
        "index.html": "df65768962b53e636d798ade9b438438f87b2f6775f4c29756d64bcf5a0378db",
        "schism.json": "01bcbe9272ac477ba55a3a677a1955b42629a784e5a35a06175ab3659f851b9c",
        "server.py": "fc509c0536b7b6c2aa3207bf0716cbbac545af5430ebaec7e03fa634275e1fac",
        "style.css": "2c17a1095aa6ab65af5a4199754164247c6690bbb411f60393fbe880d9ead0e9"}}
}


def stage(schism_root, out):
    schism_root, out = Path(schism_root).resolve(), Path(out).absolute()
    if out.exists():
        raise ValueError("Select a new staging directory")
    checked = {}
    for name, source in SOURCES.items():
        root = schism_root / source["source"]
        actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        if actual != set(source["files"]):
            raise ValueError("Shipped source inventory changed: " + name)
        files = {}
        for relative, expected in source["files"].items():
            path = root / relative
            raw = path.read_bytes()
            if path.is_symlink() or hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("Shipped source identity changed: " + name + "/" + relative)
            files[relative] = raw
        license_bytes = (schism_root / source["license"]).read_bytes()
        if hashlib.sha256(license_bytes).hexdigest() != LICENSE_SHA256:
            raise ValueError("Supplied license identity changed")
        files["LICENSE"] = license_bytes
        files["dependency-support.json"] = (HERE / "examples" / (name + ".json")).read_bytes()
        checked[name] = files
    out.mkdir(parents=True)
    for name, files in checked.items():
        root = out / name
        root.mkdir()
        for relative, raw in files.items():
            (root / relative).write_bytes(raw)
    (out / "inputs").mkdir()
    shutil.copyfile(HERE / "examples" / "csv-input.csv", out / "inputs" / "csv-input.csv")
    return {"schema": "schism.preflight-examples/v1", "source_apps": SOURCES,
            "out": str(out), "source_files_unchanged": True,
            "changes": ["Added signed dependency-support.json", "Included existing supplied LICENSE text"],
            "signed": False, "applications_executed": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schism-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(stage(args.schism_root, args.out), sort_keys=True, indent=2))
