#!/usr/bin/env python3
"""Verify and reuse the packaged recorded data. Python 3.11+, standard library."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import shutil
import sys

sys.dont_write_bytecode = True
import school_codec
import telemetry

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")

def relative_input(path):
    target = (ROOT / path).resolve()
    if not target.is_relative_to(ROOT / "inputs"):
        raise ValueError("Recorded input leaves the packaged input tree")
    return target

def verify_distribution():
    manifest = read(ROOT / "SOURCE-MANIFEST.json")
    expected = set()
    for item in manifest["files"]:
        target = (ROOT / item["path"]).resolve()
        if not target.is_relative_to(ROOT) or target.is_symlink():
            raise ValueError("Invalid distribution path")
        expected.add(item["path"])
        if not target.is_file() or target.stat().st_size != item["bytes"] or sha(target) != item["sha256"]:
            raise ValueError("Distribution bytes differ: " + item["path"])
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()
              and p.name != "SOURCE-MANIFEST.json"}
    if actual != expected:
        raise ValueError("Distribution inventory differs")
    return {"status": "PASS", "files": len(expected), "manifest_sha256": sha(ROOT / "SOURCE-MANIFEST.json")}

def near(actual, expected):
    if isinstance(expected, bool) or expected is None or isinstance(expected, str):
        return type(actual) is type(expected) and actual == expected
    if isinstance(expected, (float, int)):
        return isinstance(actual, (float, int)) and not isinstance(actual, bool) and math.isfinite(actual) and abs(actual - expected) <= 1e-9 * max(1.0, abs(actual), abs(expected))
    if isinstance(expected, dict):
        return isinstance(actual, dict) and set(actual) == set(expected) and all(near(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(near(a, b) for a, b in zip(actual, expected))
    return actual == expected

def canonical_numbers(value):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite analytical output")
        return round(value, 12)
    if isinstance(value, list):
        return [canonical_numbers(x) for x in value]
    if isinstance(value, dict):
        return {k: canonical_numbers(v) for k, v in value.items()}
    return value

def school_branch(output):
    source = ROOT / "inputs" / "school"
    provenance = read(source / "provenance.json")
    for name, digest in provenance["input_sha256"].items():
        if sha(source / name) != digest:
            raise ValueError("Original School input differs: " + name)
    rows = [json.loads(x) for x in (source / "timeline.jsonl").read_text(encoding="utf-8").splitlines() if x]
    header = rows[0]
    run_id = header["run_id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Invalid original episode identity")
    scenario = school_codec.scenario_from_dict(read(source / "scenario.json"))
    if scenario.fingerprint != provenance["scenario_fingerprint"] or run_id != provenance["source_run_id"]:
        raise ValueError("Original scenario or episode identity differs")
    for key in ("agent_count", "ticks", "dt_ns", "world_size", "max_speed", "seed", "faults"):
        observed = len(header["agents"]) if key == "agent_count" else header[key]
        if scenario.as_dict()[key] != observed:
            raise ValueError("Scenario/header mismatch: " + key)
    copied = output / "runs" / run_id
    copied.mkdir(parents=True)
    for name in ("timeline.jsonl", "summary.json"):
        shutil.copyfile(source / name, copied / name)
    verification = school_codec.verify_run(copied)
    historical = read(source / "historical-curriculum.json")
    arguments = {"curriculum_dir": output / "curriculum", "source_run_id": run_id,
                 "reason": historical["reason"]}
    path = school_codec.promote_scenario(scenario, **arguments)
    first = path.read_bytes()
    loaded = school_codec.load_curriculum(output / "curriculum")
    school_codec.promote_scenario(scenario, **arguments)
    if path.read_bytes() != first or len(loaded) != 1 or read(path) != historical:
        raise ValueError("Public record codec differs from the historical candidate record")
    ticks = [row for row in rows if row["kind"] == "tick"]
    def points(states):
        return [{"id": name, "x": states[name]["x"], "y": states[name]["y"]}
                for name in sorted(states)]
    frames = [{"t": 0.0, "points": points(ticks[0]["pre_state"])}]
    frames.extend({"t": (row["virtual_time_ns"] + header["dt_ns"]) / 1e9,
                   "points": points(row["post_state"])} for row in ticks)
    recording = {
        "frames": frames,
        "replay_context": {
            "units": "model-coordinate units",
            "time_units": "virtual seconds",
            "display_axes": ["x", "y"],
            "coordinate_frame": "Two-dimensional model square, 0 to " + str(header["world_size"]) + " on each axis; physical metres are undeclared.",
            "clock": "Stored virtual nanoseconds divided by one billion.",
            "scope": "Original stored positions; no controller execution or new episode.",
        },
    }
    write(output / "recording.json", recording)
    changed = json.loads(json.dumps(rows))
    tick = next(r for r in changed if r["kind"] == "tick")
    tick["post_state"][sorted(tick["post_state"])[0]]["x"] += 0.25
    negative = output / "negative-control"
    negative.mkdir()
    (negative / "timeline.jsonl").write_text("".join(
        json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in changed),
        encoding="utf-8", newline="\n")
    try:
        school_codec.verify_run(negative)
    except ValueError as exc:
        rejection = str(exc)
    else:
        raise ValueError("Public verifier accepted altered recorded positions")
    result = {
        "status": "PASS",
        "implementation": "New public read-only codec derived from the retained AXM methods.",
        "native_school_modules_executed": False,
        "historical_curriculum_record_matches": True,
        "historical_curriculum_sha256": sha(source / "historical-curriculum.json"),
        "source_run_id": run_id, "source_trace_sha256": sha(source / "timeline.jsonl"),
        "scenario_fingerprint": scenario.fingerprint,
        "record_verification": verification,
        "curriculum": {"schema": historical["schema"], "authority": historical["authority"],
                       "admission_state": historical["admission_state"], "records": len(loaded),
                       "repeat_import_same_bytes": path.read_bytes() == first},
        "original_recorded_episodes": 1, "original_agents": len(header["agents"]),
        "original_ticks": verification["ticks"], "virtual_seconds": header["dt_ns"] * verification["ticks"] / 1e9,
        "new_episodes": 0, "training_executed": False, "controller_reexecuted": False,
        "changed_trace_rejected": True, "changed_trace_error": rejection,
        "playback_file": "school/recording.json",
        "scope": "Recorded-transition verification and compatible record import. Native School admission belongs to the separately retained historical execution.",
    }
    write(output / "RESULT.json", result)
    return result

def hold_branch(output):
    plan = read(ROOT / "inputs/hold/analysis-plan.json")
    metadata = read(ROOT / "inputs/hold/flight-metadata.json")["flights"]
    machines, tables, selected = {}, {}, []
    for machine in sorted({r["machine"] for r in metadata}):
        table = []
        for entry in [r for r in metadata if r["machine"] == machine]:
            path = relative_input(entry["capture"])
            if sha(path) != entry["capture_sha256"]:
                raise ValueError("Original capture differs: " + entry["capture"])
            positions, beats = telemetry.read_hold(path)
            numbers = telemetry.hold_numbers(positions, beats)
            for key, value in numbers.items():
                if key in entry["reported_hold"] and not near(value, entry["reported_hold"][key]):
                    raise ValueError("Recorded telemetry measure differs: " + entry["capture"] + " " + key)
            completed = telemetry.complete(entry, numbers, plan["acceptance"]["flight_complete"])
            if completed != entry["original_completed"]:
                raise ValueError("Completion interpretation differs")
            table.append({"release": entry["release"], "flight": entry["flight"],
                          "completed": completed, "hold_max_drift_m": numbers.get("hold_max_drift_m") if completed else None,
                          "hold_final_drift_m": numbers.get("hold_final_drift_m") if completed else None,
                          "alt_sd_m": numbers.get("alt_sd_m") if completed else None,
                          "landed": entry["landed_reported"]})
            if entry["flight"] == "01":
                first = positions[0][0]
                selected.append({"id": machine + "/" + entry["release"] + "/01",
                                 "capture": entry["capture"], "capture_sha256": entry["capture_sha256"],
                                 "first_source_timestamp_ms": first,
                                 "positions": [[t-first, x, y, z] for t, x, y, z in positions]})
        releases, comparison = telemetry.compare(plan, plan["flights_per_release"], table)
        reference = read(ROOT / "inputs/hold" / ("reference-" + machine + ".json"))
        if not near(releases, reference["releases"]) or not near(comparison, reference["comparison"]):
            raise ValueError("Original aggregate comparison differs: " + machine)
        expected = {(r["release"], r["flight"]): r for r in reference["flights"]}
        for row in table:
            if not all(near(value, expected[(row["release"], row["flight"])].get(key)) for key, value in row.items()):
                raise ValueError("Original flight table differs")
        machines[machine] = {"releases": releases, "comparison": comparison, "description": telemetry.describe(plan, table)}
        tables[machine] = table
    lookup = {row["id"]: {p[0]: p[1:] for p in row["positions"]} for row in selected}
    shared = sorted(set.intersection(*(set(v) for v in lookup.values())))
    frames = [{"t": t / 1000.0, "points": [{"id": key, "x": series[t][0], "y": series[t][1], "z": series[t][2]}
                                         for key, series in lookup.items()]} for t in shared]
    recording = {"frames": frames, "selected_captures": selected,
                 "replay_context": {
                     "units": "metres", "time_units": "elapsed simulator seconds",
                     "display_axes": ["x", "y"], "coordinate_frame": "PX4 reported LOCAL_POSITION_NED; X north, Y east, Z down.",
                     "clock": "Each separate original capture starts at its first received hold sample.",
                     "selection": "Original flight 01 from each release and host, chosen without ranking by drift.",
                     "scope": "Four original trajectories at shared recorded timestamps. Full selected captures are retained; no interpolation or new dynamics.",
                 }}
    write(output / "recording.json", recording)
    changed = bytearray(relative_input(metadata[0]["capture"]).read_bytes())
    changed[10] ^= 1
    try:
        telemetry.split_frames(changed)
    except (ValueError, IndexError) as exc:
        rejection = str(exc)
    else:
        raise ValueError("Public decoder accepted altered telemetry")
    result = {
        "status": "PASS", "method": "Rerun of retained analytical methods in a separately identified data-only decoder.",
        "original_flights": len(metadata), "new_flights": 0, "new_experience_episodes": 0,
        "native_full_case_verifier_executed": False, "original_source_build_is_reverified": False,
        "curriculum_imported": False, "release_wide_ranking_established": False,
        "machines": canonical_numbers(machines), "flight_table": canonical_numbers(tables),
        "numerical_comparison_tolerance": {"relative_and_absolute": 1e-9},
        "presentation_decimal_places": 12, "changed_capture_rejected": True,
        "changed_capture_error": rejection, "playback_file": "hold/recording.json",
        "scope": "Original raw received telemetry is rechecked and analysed. Projected arming, takeoff and landing fields remain original reported metadata. No build, simulator or command stream is reconstructed.",
    }
    write(output / "RESULT.json", result)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new directory outside this source package")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(ROOT):
        parser.error("Choose an output directory outside this source package")
    distribution = verify_distribution()
    output.mkdir(parents=True, exist_ok=False)
    school = school_branch(output / "school")
    hold = hold_branch(output / "hold")
    alignment = read(ROOT / "inputs/alignment/alignment-table.json")
    logged = sum(row["n"] for groups in alignment.values() for row in groups.values())
    shutil.copyfile(ROOT / "inputs/alignment/alignment-table.json", output / "alignment-table.json")
    result = {
        "schema": "retained-records-public-replay@1", "status": "PASS",
        "implementation_scope": "Open-source recorded-data verification, compatible record import, telemetry analysis and portable replay.",
        "distribution": distribution,
        "school": school, "hold": hold,
        "alignment": {
            "file": "alignment-table.json", "sha256": sha(output / "alignment-table.json"),
            "scope": "Separate later in-house diagnostic report covering 92 logged flights. Its original table bytes are retained; this invocation does not recompute its ULogs.",
            "reported_logged_flights": logged, "table": alignment,
            "qualification": "GPS startup time marks correlated initialization changes. The exact triggering module remains unresolved. The 144 original hold captures have no direct alignment logs; their assignment to later groups remains an inference.",
        },
        "counts": {"original_nominal_episodes": 1, "original_hold_flights": hold["original_flights"],
                   "separate_alignment_report_flights": logged, "new_episodes": 0, "new_flights": 0},
        "historical_scope": "The earlier 649-file private native circulation and its School admission retain their own source and execution identities. This public distribution verifies its own complete source and input closure.",
        "independent_review": False,
    }
    write(output / "RESULT.json", result)
    files = [{"path": p.relative_to(output).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
             for p in sorted(output.rglob("*")) if p.is_file()]
    write(output / "OUTPUT-MANIFEST.json", {"schema": "retained-records-output-manifest@1", "files": files})
    write(output / "INVOCATION.json", {
        "executed_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "system": platform.system(), "source_manifest_sha256": sha(ROOT / "SOURCE-MANIFEST.json"),
        "output_manifest_sha256": sha(output / "OUTPUT-MANIFEST.json"),
        "new_flights": 0, "new_episodes": 0,
    })
    print(json.dumps({"status": "PASS", "result": "RESULT.json", "result_sha256": sha(output / "RESULT.json"),
                      "source_files_verified": distribution["files"], "recorded_ticks": school["original_ticks"],
                      "original_flights_analysed": hold["original_flights"], "alignment_report_flights": logged}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
