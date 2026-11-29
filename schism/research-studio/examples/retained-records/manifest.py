#!/usr/bin/env python3
"""Explicitly identify an intentionally edited copy of this source distribution."""
from pathlib import Path
import hashlib
import json
ROOT = Path(__file__).resolve().parent
rows = []
for p in sorted(ROOT.rglob("*")):
    if p.is_symlink():
        raise ValueError("Source distribution contains a symlink")
    if p.is_file() and p.name != "SOURCE-MANIFEST.json":
        rows.append({"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
                     "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
(ROOT / "SOURCE-MANIFEST.json").write_text(json.dumps({
    "schema": "retained-records-distribution-manifest@1",
    "scope": "Complete source and input inventory for this public recorded-data replay implementation.",
    "files": rows}, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"files": len(rows), "bytes": sum(r["bytes"] for r in rows)}))
