#!/usr/bin/env python3
"""Compare retained contact-bench runs using only Python's standard library."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    data = path.read_bytes()
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def compare(evidence, source):
    manifest_id = identity(source / "SOURCE-MANIFEST.json")["sha256"]
    manifest = read(source / "SOURCE-MANIFEST.json")
    for name, expected in manifest["files"].items():
        if identity(source / name) != expected:
            raise ValueError("Source identity mismatch: " + name)
    plan = read(source / "experiment.json")
    runs = {}
    raw = {}
    for platform in ("linux", "windows"):
        directory = evidence / platform
        result = read(directory / "results.json")
        attempt = read(directory / "attempt.json")
        verification = read(directory / "verification.json")
        negative = read(directory / "negative-control.json")
        summary = read(directory / "run-summary.json")
        records = [result, attempt, verification, summary]
        if any(record["source_manifest_sha256"] != manifest_id for record in records):
            raise ValueError("Source manifest mismatch: " + platform)
        if not (verification["passed"] and summary["passed"] and negative["passed"]):
            raise ValueError("Run qualification failed: " + platform)
        if any(not check["passed"] for check in verification["checks"]):
            raise ValueError("Positive verification failed: " + platform)
        if negative["exit_code"] != 1 or not negative["output_digest_rebound"]:
            raise ValueError("Negative control was not independently rejected: " + platform)
        for name, expected in attempt["outputs"].items():
            if identity(directory / name) != expected:
                raise ValueError("Output identity mismatch: " + platform + "/" + name)
        for name, key in (("results.json", "results_sha256"),
                          ("verification.json", "verification_sha256"),
                          ("negative-control.json", "negative_control_sha256")):
            if identity(directory / name)["sha256"] != summary[key]:
                raise ValueError("Summary receipt mismatch: " + platform + "/" + name)
        if identity(directory / "attempt.json")["sha256"] != verification["attempt_sha256"]:
            raise ValueError("Attempt receipt mismatch: " + platform)
        runs[platform] = {
            "runtime": attempt["runtime"],
            "simulation_elapsed_s": attempt["elapsed_s"],
            "simulation_elapsed_scope": "Simulator process including imports, case construction, integration and output serialization; not dependency installation",
            "case_timings": attempt["case_timings"],
            "checks_passed": sum(check["passed"] for check in verification["checks"]),
            "checks_total": len(verification["checks"]),
            "negative_control_rejected": negative["passed"],
            "negative_control_failed_checks": negative["failed_checks"],
            "metrics": verification["metrics"],
            "artifacts": {p.name: identity(p) for p in sorted(directory.iterdir()) if p.suffix in (".json", ".xml")},
        }
        raw[platform] = result
    left, right = raw["linux"], raw["windows"]
    if left.keys() != right.keys() or len(left["cases"]) != len(right["cases"]):
        raise ValueError("Results have different shapes")
    position_count = velocity_count = 0
    position_max = velocity_max = 0.0
    for lc, rc in zip(left["cases"], right["cases"], strict=True):
        for key in ("id", "world_variant", "timestep_s", "steps", "duration_s", "frames", "fps", "frame_times_s"):
            if lc[key] != rc[key]:
                raise ValueError("Case metadata mismatch: " + key)
        for lb, rb in zip(lc["balls"], rc["balls"], strict=True):
            for key in ("id", "r", "start"):
                if lb[key] != rb[key]:
                    raise ValueError("Sphere metadata mismatch: " + key)
            for key in ("traj", "velocity"):
                for ls, rs in zip(lb[key], rb[key], strict=True):
                    for lv, rv in zip(ls, rs, strict=True):
                        if not (math.isfinite(lv) and math.isfinite(rv)):
                            raise ValueError("Non-finite numerical output")
                        delta = abs(lv - rv)
                        if key == "traj":
                            position_count += 1
                            position_max = max(position_max, delta)
                        else:
                            velocity_count += 1
                            velocity_max = max(velocity_max, delta)
    scientific_files = sorted(name for name in runs["linux"]["artifacts"] if name == "results.json" or name.startswith(("model-", "replay-")))
    return {
        "schema": "schism.contact-bench-cross-host/1",
        "experiment_id": plan["id"],
        "passed": True,
        "source_manifest_sha256": manifest_id,
        "comparison_script_sha256": identity(Path(__file__))["sha256"],
        "comparison_method": "Verify source and retained artifact identities, match case/sphere/time-grid metadata, and independently subtract every recorded position and velocity scalar using the Python standard library.",
        "scope": plan["scope"],
        "counting_per_host": plan["counting"],
        "declared_acceptance_per_run": plan["acceptance"],
        "cross_host_tolerance": None,
        "cross_host_interpretation": "The comparison reports observed differences. Each host passed the experiment's previously declared scientific bounds independently. Exact equality in these two environments does not claim universal bitwise reproducibility.",
        "comparison": {
            "position_values_compared": position_count,
            "velocity_values_compared": velocity_count,
            "max_abs_position_delta_m": position_max,
            "max_abs_velocity_delta_m_s": velocity_max,
            "results_byte_identical": identity(evidence / "linux/results.json") == identity(evidence / "windows/results.json"),
            "scientific_artifact_byte_identity": {name: runs["linux"]["artifacts"][name] == runs["windows"]["artifacts"][name] for name in scientific_files},
            "model_text_equal_after_newline_normalization": {
                name: (evidence / "linux" / name).read_bytes().replace(b"\r\n", b"\n") == (evidence / "windows" / name).read_bytes().replace(b"\r\n", b"\n")
                for name in scientific_files if name.startswith("model-")
            },
            "model_serialization_note": "Retained Windows XML uses CRLF; retained Linux XML uses LF. Original artifact bytes and their distinct digests remain preserved.",
        },
        "runs": runs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = compare(args.evidence, args.source)
    text = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
