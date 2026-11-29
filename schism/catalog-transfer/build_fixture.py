#!/usr/bin/env python3
"""Build the portable, source-bound research fixture from its pinned local inputs."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SOURCE_MANIFEST_SHA256 = "bb1dd71870eeaf1afd2a3fdb6fd6265f48350488643afa3f21cbc25d78e0119a"
READER_OWNER_SHA256 = "d895908f015263de2a82963d88ec5e402bb8486ee37dc5dfeb3ab2aba666f319"
FIXTURE_SCHEMA = "schism.catalog-transfer-fixture/1"


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def inside(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("Bundle paths must use nonempty relative POSIX strings")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("Bundle path escapes its declared root")
    resolved = (root / path).resolve(strict=True)
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise ValueError("Bundle source must be an existing local file")
    return resolved


def load_reader(root):
    owner_path = root / "reader" / "OWNER.json"
    owner_bytes = owner_path.read_bytes()
    if digest(owner_bytes) != READER_OWNER_SHA256:
        raise ValueError("Frozen reader owner identity changed")
    owner = json.loads(owner_bytes)
    for entry in owner["files"]:
        payload = inside(root / "reader", entry["path"]).read_bytes()
        if digest(payload) != entry["sha256"] or len(payload) != entry["bytes"]:
            raise ValueError("Frozen reader source changed: " + entry["path"])
    spec = importlib.util.spec_from_file_location("catalog_transfer_frozen_reader", root / "reader" / "studio.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, owner


def public_values(value):
    """Reject native Estate locations and personal addresses from this public fixture."""
    text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    pattern = r"(?:/mnt/|/home/|/srv/|/Users/|[A-Z]:[\\/](?:Scratch|Projects|Users)|@gmail[.]com)"
    if re.search(pattern, text):
        raise ValueError("Public fixture contains a native path or personal address")


def pointer_name(key):
    return "/" + key.replace("~", "~0").replace("/", "~1")


def build(root=HERE):
    root = Path(root)
    studio, reader_owner = load_reader(root)
    manifest_bytes = (root / "sources" / "MANIFEST.json").read_bytes()
    if digest(manifest_bytes) != SOURCE_MANIFEST_SHA256:
        raise ValueError("Source manifest differs from its pinned identity")
    manifest = studio.parse_json(manifest_bytes)
    if manifest["schema"] != "schism.catalog-transfer-sources/1":
        raise ValueError("Unsupported source manifest")
    license_record = manifest["license_file"]
    license_bytes = inside(root, license_record["path"]).read_bytes()
    if digest(license_bytes) != license_record["sha256"] or len(license_bytes) != license_record["bytes"]:
        raise ValueError("Source licence differs from its pinned identity")

    documents, source_files, by_id, kinds = [], [], {}, {}
    for entry in manifest["source_manifest"]:
        source_id = entry["id"]
        if source_id in by_id:
            raise ValueError("Duplicate source identity")
        payload = inside(root, entry["path"]).read_bytes()
        if digest(payload) != entry["sha256"] or len(payload) != entry["bytes"]:
            raise ValueError("Source bytes differ from their pinned identity: " + source_id)
        document = studio.parse_json(payload)
        if not isinstance(document, dict):
            raise ValueError("Expected a complete source JSON object")
        public_values(document)
        retained = {"source_id": source_id, "kind": entry["kind"],
                    "record_id": entry["record_id"], "document": document}
        documents.append(retained)
        by_id[source_id] = retained
        kinds.setdefault(entry["kind"], []).append(retained)
        source_files.append(copy.deepcopy(entry))

    findings = by_id["public-vendor-findings"]["document"]
    experiment = by_id["public-continuation-experiment"]["document"]
    replay = by_id["public-continuation-replay"]["document"]
    scene = by_id["public-continuation-scene"]["document"]
    verification = by_id["public-continuation-verification"]["document"]
    handover = by_id["public-continuation-handover"]["document"]
    plan = by_id["public-continuation-plan"]["document"]
    if len(kinds["documentary_vendor"]) != 17 or len(findings["vendors"]) != 17:
        raise ValueError("Original vendor cohort changed")
    source_index = {item["id"]: item for item in source_files}
    for vendor in findings["vendors"]:
        if by_id["public-vendor-" + vendor["id"]]["document"] != vendor:
            raise ValueError("Individual vendor source differs from its aggregate")
    if experiment["id"] != "public-native-continuation-030":
        raise ValueError("Unexpected retained campaign")
    if verification["passed"] is not True or handover["verification_passed"] is not True:
        raise ValueError("Retained acceptance changed")
    artifact_pins = {item["path"]: item["sha256"] for item in experiment["artifacts"]}
    required_artifacts = {
        "public-continuation-replay": "examples/continuation/evidence/receiver/replay.json",
        "public-continuation-scene": "examples/continuation/evidence/producer/scene.json",
        "public-continuation-verification": "examples/continuation/evidence/verification.json",
        "public-continuation-handover": "examples/continuation/evidence/handover.json",
    }
    for source_id, original_path in required_artifacts.items():
        if source_index[source_id]["sha256"] != artifact_pins[original_path]:
            raise ValueError("Published experiment artifact identity changed")
    if len(replay["balls"]) != len(scene["balls"]) or replay["frames"] != len(replay["frame_times_s"]):
        raise ValueError("Recorded trajectory dimensions changed")
    scene_ids = [item["id"] for item in scene["balls"]]
    if [item["id"] for item in replay["balls"]] != scene_ids:
        raise ValueError("Recorded object identities do not match the actual scene")
    if replay["scene"]["platforms"] != scene["platforms"] or replay["scene"]["floor_z_m"] != scene["floor_z_m"]:
        raise ValueError("Replay refers to a different executed scene")
    if replay["units"] != scene["units"] or replay["fps"] != plan["fps"]:
        raise ValueError("Recorded units or sampling plan changed")
    if any(len(ball["traj"]) != replay["frames"] for ball in replay["balls"]):
        raise ValueError("Incomplete recorded trajectory")
    if any(b <= a for a, b in zip(replay["frame_times_s"], replay["frame_times_s"][1:])):
        raise ValueError("Recorded timestamps must remain strictly ordered")

    sources = []
    source_map = {}
    for entry in source_files:
        sid = entry["id"]
        doc = by_id[sid]["document"]
        kind = entry["kind"]
        bindings = {key: pointer_name(key) for key in doc} if kind in {
            "documentary_vendor", "documentary_findings", "continuation_experiment"
        } else {"record": ""}
        extracted = {field: copy.deepcopy(studio.pointer(doc, address)) for field, address in bindings.items()}
        source_date = findings["review_date_local"] + " (" + findings["review_timezone"] + ")" if kind.startswith("documentary_") else "2026-11-29"
        source = {
            "id": sid, "title": doc.get("name") or doc.get("title") or kind.replace("_", " "),
            "kind": "documentary_review" if kind.startswith("documentary_") else "retained_scientific_record",
            "project": "Public documentary research" if kind.startswith("documentary_") else "Inert-object research",
            "host": "portable-bundle", "path": entry["path"], "path_scope": "Relative to this portable bundle; no original native location is declared available.",
            "source_date": source_date,
            "date_basis": "Original source document fields remain authoritative. The observation below verifies copied bytes and does not refresh the historical claim.",
            "observed_at": manifest["assembled_at"],
            "status": "verified", "expected_sha256": entry["sha256"], "sha256": entry["sha256"],
            "expected_bytes": entry["bytes"], "bytes": entry["bytes"],
            "extract_bindings": bindings, "extracted": extracted,
            "public_origin": entry["original_url"],
        }
        sources.append(source)
        source_map[sid] = source

    def derived(source_id, fields):
        return {field: {"source_ref": source_id, "field": source_field}
                for field, source_field in fields.items()}

    vendors = []
    for retained in kinds["documentary_vendor"]:
        document = retained["document"]
        row = copy.deepcopy(document)
        row.update(state="documentation_only", project="Public documentary research",
                   source_ref=retained["source_id"], source_refs=[retained["source_id"], "public-vendor-findings"],
                   derived_from=derived(retained["source_id"], {key: key for key in document}))
        vendors.append(row)

    metric_fields = ("title", "status", "scope", "metrics", "notes")
    campaign = {"id": experiment["id"], "project": "Inert-object research", "record_class": "recorded_report",
                "source_ref": "public-continuation-experiment",
                "source_refs": [entry["id"] for entry in source_files if entry["kind"].startswith("continuation_")],
                "attempted": None, "completed": None, "failed": None,
                **{key: copy.deepcopy(experiment[key]) for key in metric_fields},
                "replay": copy.deepcopy(replay),
                "replay_context": {
                    "caption": "Actual retained receiving samples from the existing 0.3.0 inert-sphere experiment; exact simulator timestamps remain in frame_times_s.",
                    "scope": replay["scope"], "display_axes": ["x", "z"],
                    "units": {"x": replay["units"]["position"], "y": replay["units"]["position"],
                              "z": replay["units"]["position"], "t": replay["units"]["time"]},
                    "source_refs": ["public-continuation-replay", "public-continuation-scene"],
                    "unit_mapping": "Position units apply to ordered X/Y/Z coordinates; time units apply to frame_times_s.",
                },
                "derived_from": {**derived("public-continuation-experiment", {key: key for key in metric_fields}),
                                 **derived("public-continuation-replay", {"replay": "record"})}}
    catalog = {
        "schema": "research-index@1", "title": "Research catalogue data transfer",
        "summary": [
            "Seventeen existing authored documentary records and one existing inert-object campaign, retained with their original source bytes.",
            "This collection verifies metadata and source relationships. It executes no simulation, vendor implementation or device action.",
            "The copied source files use bundle-relative identities. Original private locations are neither included nor claimed available.",
        ],
        "generated_at": manifest["assembled_at"], "sources": sources,
        "components": [
            {"id": "public-documentary-research", "title": "Existing documentary research",
             "project": "Public documentary research", "role": "Source-bound review",
             "status": "retained", "summary": "Original claims, citations, terms, exceptions and attribution history remain structured and queryable.",
             "evidence_refs": ["public-vendor-findings"], "limitations": ["The source documents record historical research; the fixture does not refetch cited websites."]},
            {"id": "recorded-inert-continuation", "title": "Existing inert-sphere experiment",
             "project": "Inert-object research", "role": "Retained scientific evidence", "status": "retained",
             "summary": "Actual published receiving coordinates, executed scene, plan, verification and handover metadata.",
             "evidence_refs": ["public-continuation-experiment", "public-continuation-replay"],
             "limitations": ["This transfer carries recorded data and source relationships; it computes no new dynamics."]},
        ],
        "campaigns": [campaign],
        "lineage": [
            {"id": "documentary-review", "date": findings["review_date_local"], "date_basis": findings["source_date_basis"],
             "title": "Retained documentary review", "description": "The original review history, source qualifications and scoped terms remain inside the unchanged findings and individual vendor sources.",
             "source_refs": ["public-vendor-findings"]},
            {"id": "inert-experiment", "date": verification["verified_utc"], "title": "Retained numerical continuation",
             "description": "Actual executed scene and receiving samples remain distinct from the original default scene and earlier baseline.",
             "source_refs": ["public-continuation-experiment", "public-continuation-scene", "public-continuation-verification", "public-continuation-lineage"]},
        ],
        "gaps": [], "vendors": vendors,
        "findings": [
            {"id": "public-vendor-summary", "kind": "vendor-summary", "title": findings["title"],
             "summary": findings["aggregate_conclusion"], "notes": copy.deepcopy(findings["qualifications"]),
             "metrics": copy.deepcopy(findings["metrics"]), "status": "retained",
             "source_ref": "public-vendor-findings", "source_refs": ["public-vendor-findings"],
             "derived_from": derived("public-vendor-findings", {"title": "title", "summary": "aggregate_conclusion", "notes": "qualifications", "metrics": "metrics"})}
        ],
        "collection": {"verified": len(sources), "unverified": 0, "new_simulations": 0,
                       "aggregate_episode_count": None, "scope": "Public source-byte verification and metadata projection only."},
    }
    studio.validate_catalog(catalog)
    for source in sources:
        document = by_id[source["id"]]["document"]
        for field, address in source["extract_bindings"].items():
            if source["extracted"][field] != studio.pointer(document, address):
                raise ValueError("Source projection mismatch")
    fixture = {
        "schema": FIXTURE_SCHEMA, "fixture_id": manifest["fixture_id"],
        "provenance": {
            "source_repository": manifest["source_repository"], "source_commit": manifest["source_commit"],
            "source_release": manifest["source_release"], "assembled_at": manifest["assembled_at"],
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256, "reader_owner_sha256": READER_OWNER_SHA256,
            "scope": manifest["scope"], "date_policy": manifest["date_policy"],
            "licence_policy": manifest["licence_policy"],
            "closure": "All 25 selected source documents are present byte-for-byte. References inside those historical documents may identify other evidence from the complete 0.3.0 release; this fixture does not relabel itself as the complete scientific runtime.",
            "reader": reader_owner,
            "catalog_mapping": "Complete documentary fields remain in vendor rows and raw documents. The existing reader uses a display projection. Replay position units map to X/Y/Z, time units to frame_times_s, and display axes are X/Z.",
        },
        "source_manifest": source_files, "documents": documents, "catalog": catalog,
    }
    public_values(fixture)
    return fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the generated fixture with the retained bytes without writing")
    args = parser.parse_args()
    fixture = build()
    payload = encode(fixture)
    destination = HERE / "fixture.json"
    if args.check:
        if destination.read_bytes() != payload:
            raise ValueError("Retained fixture differs from its pinned source-derived rebuild")
    else:
        temporary = destination.with_suffix(".json.tmp")
        temporary.write_bytes(payload)
        temporary.replace(destination)
    replay = next(row["document"] for row in fixture["documents"] if row["kind"] == "continuation_replay")
    citations = [citation for row in fixture["documents"] if row["kind"] == "documentary_vendor"
                 for citation in row["document"].get("public_citations", [])]
    print(json.dumps({
        "passed": True, "check_only": args.check, "fixture_id": fixture["fixture_id"],
        "fixture_bytes": len(payload), "fixture_sha256": digest(payload),
        "source_documents": len(fixture["documents"]), "source_bytes": sum(row["bytes"] for row in fixture["source_manifest"]),
        "vendor_records": len(fixture["catalog"]["vendors"]), "campaigns": len(fixture["catalog"]["campaigns"]),
        "citation_records": len(citations), "distinct_citation_urls": len({row["url"] for row in citations}),
        "terms_readings": sum(len(row.get("terms", [])) for row in fixture["catalog"]["vendors"]),
        "trajectory_objects": len(replay["balls"]), "trajectory_frames": replay["frames"],
        "object_time_samples": len(replay["balls"]) * replay["frames"],
        "new_simulations": 0, "native_source_paths": 0,
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        print(json.dumps({"passed": False, "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1)
