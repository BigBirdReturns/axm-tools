#!/usr/bin/env python3
"""Independent offline verification of raw passive PX4 receipts (stdlib only)."""
import argparse
import hashlib
import json
import pathlib
import re
import struct

PIN = "935addf1d6bec6e955b155494a52e7eb4b750eb3"
REPOSITORY = "https://github.com/PX4/PX4-Autopilot.git"
LICENSE_SHA = "0e31cba0e521c572e59a350286c6d1272abff7a7b6ebecb0e7d9eee6547a2106"
BASE = "ubuntu:24.04@sha256:9a04f13b3f80ef056361e30868593b1cfd2279fe19e4081cb93a90bf56819d6a"
SCOPE = "Native source-bound PX4 startup and receive-only disarmed heartbeat observation in an isolated Linux container; no flight, controller, hardware or vendor-swap qualification."
EXPECTED_SOURCE_FILES = {"Dockerfile", "README.md", "PX4-LICENSE.txt", "record_build.py", "observe.py", "run.py", "verify.py"}
REQUIRED = {"build.json", "observation.json", "heartbeats.jsonl", "px4.log", "container.json", "invocation.json", "case-source-manifest.json", "execution.json", "PX4-LICENSE.txt"}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe_path(base, name):
    if not isinstance(name, str) or "\\" in name or "\0" in name:
        raise ValueError("Invalid manifest path")
    relative = pathlib.PurePosixPath(name)
    if str(relative) != name or relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Unsafe manifest path")
    value = base.joinpath(*relative.parts)
    if value.is_symlink() or not value.is_file():
        raise ValueError("Missing or symlinked manifest file: " + name)
    value.resolve(strict=True).relative_to(base.resolve(strict=True))
    return value

def manifest_matches(base, doc):
    if not isinstance(doc.get("files"), list) or not doc["files"]:
        return False
    seen = set()
    for row in doc["files"]:
        name = row["path"]
        if name in seen:
            return False
        seen.add(name)
        path = safe_path(base, name)
        if path.stat().st_size != row["bytes"] or digest(path) != row["sha256"]:
            return False
    return True

def decode(frame_hex):
    raw = bytes.fromhex(frame_hex)
    if raw[0] == 254:
        header = 6
        message_id = raw[5]
        source_id, component_id = raw[3], raw[4]
    elif raw[0] == 253:
        header = 10
        message_id = int.from_bytes(raw[7:10], "little")
        source_id, component_id = raw[5], raw[6]
        if raw[2] != 0:
            raise ValueError("Unsupported frame flags")
    else:
        raise ValueError("Unsupported frame marker")
    length = raw[1]
    if message_id != 0 or length != 9 or len(raw) != header + length + 2:
        raise ValueError("Not an exact unsigned heartbeat frame")
    # Deliberately use the bitwise polynomial form, independent of the
    # observer's nibble-accumulation implementation.
    crc = 65535
    for octet in raw[1:header + length] + bytes((50,)):
        crc ^= octet
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    if crc != int.from_bytes(raw[-2:], "little"):
        raise ValueError("Heartbeat CRC mismatch")
    custom, vehicle, autopilot, base, status, version = struct.unpack("<IBBBBB", raw[header:header + length])
    return {"system_id": source_id, "component_id": component_id,
            "custom_mode": custom, "vehicle_type": vehicle,
            "autopilot": autopilot, "base_mode": base,
            "system_status": status, "mavlink_version": version,
            "armed": bool(base & 128)}

def observations(observation, records, build):
    status = sorted({int(row["system_status"]) for row in records})
    return [
        "Pinned upstream PX4 v1.18.0 native executable started the built-in SIH simulator.",
        str(len(records)) + " CRC-valid PX4 heartbeat frames were retained; every observed armed flag was clear.",
        "Heartbeat system_status values observed: " + ", ".join(map(str, status)) + ".",
        "Receive-only observer window: " + str(observation["observation_window_seconds"]) + " seconds; transmitted MAVLink frames: 0.",
        "Owned PX4 process exited with code " + str(observation["shutdown"]["exit_code"]) + "; forced termination: " + str(observation["shutdown"]["forced_kill"]).lower() + ".",
        "Resolved build packages and recursive upstream submodule identities accompany the executable digest.",
    ]

def verify(evidence, package=None, *, check_disposition=True):
    evidence = pathlib.Path(evidence)
    package = pathlib.Path(package or pathlib.Path(__file__).resolve().parent)
    checks = []
    def check(name, condition):
        checks.append({"id": name, "passed": bool(condition)})
    try:
        get = lambda name: json.loads((evidence / name).read_text())
        manifest = get("MANIFEST.json")
        source_manifest = json.loads((package / "SOURCE-MANIFEST.json").read_text())
        check("evidence_manifest_schema", manifest.get("schema") == "px4-passive-evidence-manifest@1")
        check("required_evidence_present", REQUIRED.issubset({row["path"] for row in manifest["files"]}))
        check("all_declared_evidence_digests", manifest_matches(evidence, manifest))
        check("authored_case_manifest_schema", source_manifest.get("schema") == "px4-passive-case-sources@1")
        check("authored_case_file_set", {row["path"] for row in source_manifest["files"]} == EXPECTED_SOURCE_FILES)
        check("authored_case_source_pin", source_manifest["upstream_repository"] == REPOSITORY and source_manifest["upstream_commit"] == PIN)
        check("authored_case_input_digests", manifest_matches(package, source_manifest))
        check("run_bound_to_case_inputs", (evidence / "case-source-manifest.json").read_bytes() == (package / "SOURCE-MANIFEST.json").read_bytes())

        build, observation, container, invocation, execution = [get(n) for n in ("build.json", "observation.json", "container.json", "invocation.json", "execution.json")]
        check("build_schema", build.get("schema") == "px4-passive-build@1")
        check("official_repository", build["upstream"]["repository"] == REPOSITORY)
        check("exact_source_commit", build["upstream"]["commit"] == PIN)
        check("clean_build_source", build["upstream"]["git_status"] == "")
        check("source_tree_recorded", re.fullmatch(r"[a-f0-9]{40}", build["upstream"]["tree"]) is not None)
        subs = build["upstream"]["submodules"]
        check("recursive_submodules_recorded", len(subs) > 10 and len({s["path"] for s in subs}) == len(subs) and all(re.fullmatch(r"[a-f0-9]{40}", s["commit"]) for s in subs))
        check("source_license_identity", build["upstream"]["license_sha256"] == LICENSE_SHA and digest(evidence / "PX4-LICENSE.txt") == LICENSE_SHA)
        check("public_pinned_base", build["base_image"] == BASE)
        check("native_linux_amd64_build", build["platform"] == "linux/amd64" and container["platform"] == "linux/amd64")
        check("build_identity_format", re.fullmatch(r"[a-f0-9]{64}", build["binary_sha256"]) is not None and build["binary_bytes"] > 1000000)
        check("version_header_source_pin", '#define PX4_GIT_VERSION_STR "' + PIN + '"' in build["git_version_header"])
        check("toolchain_and_packages_recorded", len(build["debian_packages"]) > 10 and len(build["python_packages"]) > 5 and bool(build["toolchain"]))
        check("build_recorder_identity", build["build_recorder_sha256"] == digest(package / "record_build.py"))
        check("observer_identity", observation["observer_sha256"] == digest(package / "observe.py"))
        check("stock_none_model", observation["environment"] == {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8", "PX4_SIM_MODEL": "none", "HEADLESS": "1"})
        check("startup_argv", observation["argv"] == ["/opt/px4/build/px4_sitl_default/bin/px4", "-d", "-w", "/result/state", "/opt/px4/build/px4_sitl_default/etc"])
        check("loopback_receiver", observation["socket_binding"] == "127.0.0.1:14540")
        check("receive_only_observer", observation["transmitted_frames"] == 0)
        check("external_network_absent", container["network_mode"] == "none" and not container["port_bindings"])
        check("hardware_not_mounted", not container["devices"] and not container["privileged"])
        check("readonly_runtime", container["readonly_rootfs"] and "ALL" in container["cap_drop"] and "no-new-privileges" in container["security_opt"])
        check("runtime_exit", container["exit_code"] == 0 and not container["running"] and not container["oom_killed"])
        check("finite_observation", observation["observation_window_seconds"] == 20.0 and 19.0 <= observation["elapsed_seconds"] < 30.0)
        check("owned_process_exited", observation["shutdown"] == {"signal": "SIGTERM", "forced_kill": False, "exit_code": 0, "live_group_members_after": 0})

        rows = [json.loads(line) for line in (evidence / "heartbeats.jsonl").read_text().splitlines() if line]
        decoded = [decode(row["raw_hex"]) for row in rows]
        check("multiple_raw_heartbeats", len(rows) >= 3)
        check("heartbeat_count_consistent", len(rows) == observation["heartbeat_count"] == observation["message_counts"].get("0", 0))
        check("raw_and_decoded_fields_agree", all(all(row.get(k) == value for k, value in raw.items()) for row, raw in zip(rows, decoded)))
        check("px4_heartbeat_identity", all(row["autopilot"] == 12 and row["system_id"] == 1 and row["mavlink_version"] == 3 for row in decoded))
        check("all_observed_heartbeats_disarmed", all(not row["armed"] for row in decoded))
        stamps = [row["elapsed_ns"] for row in rows]
        check("monotonic_observations", len(stamps) >= 3 and all(a < b for a, b in zip(stamps, stamps[1:])) and stamps[0] >= 0 and stamps[-1] < 21e9)
        check("no_invalid_heartbeats", not observation["receive_errors"])
        log = (evidence / "px4.log").read_text(errors="replace")
        check("startup_success_logged", "Startup script returned successfully" in log)
        check("internal_simulator_started", "SIH simulator" in log and "Simulation loop with" in log)
        check("shutdown_logged", "PX4 Exiting" in log)
        identity = execution["execution_identity"]
        check("execution_identity_matches_raw", identity == {
            "implementation": "PX4-Autopilot", "version": "v1.18.0", "source_commit": PIN,
            "artifact_sha256": build["binary_sha256"], "invocation_id": invocation["invocation_id"],
        })
        check("execution_scope", execution["scope"] == SCOPE)
        check("execution_observations_derived", execution["observations"] == observations(observation, rows, build))
        check("invocation_source_manifest_identity", invocation["source_manifest_sha256"] == digest(package / "SOURCE-MANIFEST.json"))
        check("invocation_format", re.fullmatch(r"px4-passive-[a-f0-9]{32}", invocation["invocation_id"]) is not None)
        check("exact_image_used", invocation["image_id"] == container["image_id"] and re.fullmatch(r"sha256:[a-f0-9]{64}", container["image_id"]) is not None)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        checks.append({"id": "receipt_read_or_decode", "passed": False, "detail": str(error)})
    method = "Offline source and artifact digests, independent raw MAVLink heartbeat CRC/field decoding, startup and termination evidence"
    if check_disposition:
        raw_passed = bool(checks) and all(c["passed"] for c in checks)
        expected = {"passed": raw_passed, "checks_passed": sum(c["passed"] for c in checks) + 1,
                    "checks_total": len(checks) + 1, "method": method}
        reported = execution.get("verifier_disposition") if "execution" in locals() else None
        check("reported_disposition_matches_recomputation", reported == expected)
    return {
        "schema": "px4-passive-verification@1",
        "passed": bool(checks) and all(c["passed"] for c in checks),
        "checks_passed": sum(c["passed"] for c in checks),
        "checks_total": len(checks),
        "checks": checks,
        "scope": SCOPE,
        "method": method,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=pathlib.Path)
    parser.add_argument("--package", type=pathlib.Path)
    parser.add_argument("--write", type=pathlib.Path)
    args = parser.parse_args()
    result = verify(args.evidence, args.package)
    content = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.write:
        args.write.write_text(content)
    print(content, end="")
    return 0 if result["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
