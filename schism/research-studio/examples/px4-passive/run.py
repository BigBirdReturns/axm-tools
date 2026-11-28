#!/usr/bin/env python3
"""Build public upstream PX4 and collect a finite, receive-only container case."""
import argparse
import hashlib
import json
import os
import pathlib
import platform
import shutil
import subprocess
import tempfile
import time
import uuid
import verify

PACKAGE = pathlib.Path(__file__).resolve().parent
PIN = verify.PIN
DEFAULT_IMAGE = "research-studio-px4-passive:023"
PUBLIC_FILES = sorted(verify.REQUIRED)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path, doc):
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")

def output(argv, timeout=60):
    return subprocess.check_output(argv, text=True, timeout=timeout).strip()

def write_manifest(folder):
    names = PUBLIC_FILES + [n for n in ("verification.json", "negative-controls.json") if (folder / n).is_file()]
    write_json(folder / "MANIFEST.json", {
        "schema": "px4-passive-evidence-manifest@1",
        "files": [{"path": name, "bytes": (folder / name).stat().st_size, "sha256": sha(folder / name)} for name in names if (folder / name).is_file()],
    })

def negative_controls(evidence):
    results = []
    with tempfile.TemporaryDirectory(prefix="px4-passive-check-") as temporary:
        base = pathlib.Path(temporary)
        for name in ("source-identity-change", "raw-heartbeat-change", "disposition-change"):
            altered = base / name
            altered.mkdir()
            doc = json.loads((evidence / "MANIFEST.json").read_text())
            for row in doc["files"]:
                shutil.copy2(evidence / row["path"], altered / row["path"])
            shutil.copy2(evidence / "MANIFEST.json", altered / "MANIFEST.json")
            if name == "source-identity-change":
                changed = json.loads((altered / "execution.json").read_text())
                changed["execution_identity"]["source_commit"] = "0" + PIN[1:]
                write_json(altered / "execution.json", changed)
            elif name == "disposition-change":
                changed = json.loads((altered / "execution.json").read_text())
                changed["verifier_disposition"]["checks_passed"] += 1
                write_json(altered / "execution.json", changed)
            else:
                path = altered / "heartbeats.jsonl"
                rows = [json.loads(line) for line in path.read_text().splitlines()]
                raw = bytearray.fromhex(rows[0]["raw_hex"])
                raw[-1] ^= 1
                rows[0]["raw_hex"] = raw.hex()
                path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
            # Refresh ordinary artifact hashes so rejection must examine meaning.
            write_manifest(altered)
            verdict = verify.verify(altered, PACKAGE)
            results.append({"id": name, "rejected": not verdict["passed"],
                            "failed_checks": [c["id"] for c in verdict["checks"] if not c["passed"]]})
    result = {"schema": "px4-passive-negative-controls@1", "passed": all(x["rejected"] for x in results), "controls": results,
              "method": "Evidence digests were refreshed after each change; verifier must reject identity mismatch, invalid raw telemetry or a false verification summary."}
    write_json(evidence / "negative-controls.json", result)
    return result

def execute(args):
    if platform.system() != "Linux" or platform.machine() not in ("x86_64", "amd64"):
        raise RuntimeError("This qualified host runner requires Linux x86_64 and Docker.")
    manifest_path = PACKAGE / "SOURCE-MANIFEST.json"
    source_manifest = json.loads(manifest_path.read_text())
    if not verify.manifest_matches(PACKAGE, source_manifest):
        raise RuntimeError("Authored case inputs differ from SOURCE-MANIFEST.json")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    shutil.copy2(manifest_path, out / "case-source-manifest.json")
    if not args.reuse_image:
        build_argv = ["docker", "build", "--progress=plain", "--platform", "linux/amd64", "--tag", args.image, str(PACKAGE)]
        with (out / "docker-build.log").open("wb") as log:
            completed = subprocess.run(build_argv, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        if completed.returncode:
            raise RuntimeError("Public Dockerfile build failed; see retained docker-build.log")
    image = json.loads(output(["docker", "image", "inspect", args.image]))[0]
    image_id = image["Id"]
    labels = image["Config"].get("Labels", {}) or {}
    if labels.get("org.opencontainers.image.revision") != PIN:
        raise RuntimeError("Image revision label does not match the case source")
    invocation_id = "px4-passive-" + uuid.uuid4().hex
    write_json(out / "invocation.json", {
        "schema": "px4-passive-invocation@1", "invocation_id": invocation_id,
        "image_id": image_id, "platform": "linux/amd64",
        "base_image": verify.BASE, "source_manifest_sha256": sha(manifest_path),
        "run_contract": "One isolated container, no external networking or devices, stock none-model startup, 20-second receive-only observation.",
    })
    argv = ["docker", "create", "--name", invocation_id, "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--pids-limit", "256",
            "--cpus", "2", "--memory", "1g", "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m",
            "--user", str(os.getuid()) + ":" + str(os.getgid()),
            "--mount", "type=bind,source=" + str(out) + ",target=/result",
            image_id]
    container_id = output(argv)
    started = time.monotonic()
    try:
        output(["docker", "start", container_id])
        exit_text = output(["docker", "wait", container_id], timeout=45)
        inspected = json.loads(output(["docker", "inspect", container_id]))[0]
        host_config = inspected["HostConfig"]
        state = inspected["State"]
        record = {
            "schema": "px4-passive-container@1", "image_id": inspected["Image"],
            "platform": image["Os"] + "/" + image["Architecture"],
            "network_mode": host_config["NetworkMode"], "port_bindings": host_config.get("PortBindings") or {},
            "devices": host_config.get("Devices") or [], "privileged": host_config["Privileged"],
            "readonly_rootfs": host_config["ReadonlyRootfs"], "cap_drop": host_config.get("CapDrop") or [],
            "security_opt": host_config.get("SecurityOpt") or [], "memory_bytes": host_config["Memory"],
            "nano_cpus": host_config["NanoCpus"], "pids_limit": host_config["PidsLimit"],
            "exit_code": state["ExitCode"], "running": state["Running"], "oom_killed": state["OOMKilled"],
            "elapsed_seconds": time.monotonic() - started,
        }
        write_json(out / "container.json", record)
        (out / "container-output.log").write_text(output(["docker", "logs", container_id]) + "\n")
        if int(exit_text) != 0:
            raise RuntimeError("Passive observation process failed with exit " + exit_text)
    finally:
        inspect = json.loads(output(["docker", "inspect", container_id]))[0]
        if inspect["State"]["Running"]:
            output(["docker", "stop", "--time", "3", container_id], timeout=10)
        output(["docker", "rm", container_id])
    build = json.loads((out / "build.json").read_text())
    observation = json.loads((out / "observation.json").read_text())
    heartbeats = [json.loads(line) for line in (out / "heartbeats.jsonl").read_text().splitlines()]
    receipt = {
        "schema": "research-studio-upstream-execution@1",
        "execution_identity": {
            "implementation": "PX4-Autopilot", "version": "v1.18.0", "source_commit": PIN,
            "artifact_sha256": build["binary_sha256"], "invocation_id": invocation_id,
        },
        "scope": verify.SCOPE,
        "observations": verify.observations(observation, heartbeats, build),
        "verifier_disposition": {"passed": False, "status": "awaiting independent raw-receipt verification"},
    }
    write_json(out / "execution.json", receipt)
    write_manifest(out)
    raw_verdict = verify.verify(out, PACKAGE, check_disposition=False)
    receipt["verifier_disposition"] = {
        "passed": raw_verdict["passed"], "checks_passed": raw_verdict["checks_passed"] + 1,
        "checks_total": raw_verdict["checks_total"] + 1, "method": raw_verdict["method"],
    }
    write_json(out / "execution.json", receipt)
    write_manifest(out)
    verdict = verify.verify(out, PACKAGE)
    write_json(out / "verification.json", verdict)
    write_manifest(out)
    final_verdict = verify.verify(out, PACKAGE)
    if final_verdict != verdict:
        raise RuntimeError("Verification changed after sealing derived receipts")
    if not verdict["passed"]:
        print(json.dumps(verdict, indent=2))
        return 1
    negative = negative_controls(out)
    write_manifest(out)
    if not negative["passed"] or not verify.verify(out, PACKAGE)["passed"]:
        raise RuntimeError("Negative-control rejection or final integrity failed")
    print(json.dumps({"execution": receipt, "negative_controls": negative, "evidence_manifest_sha256": sha(out / "MANIFEST.json")}, indent=2))
    return 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=pathlib.Path, required=True, help="New directory for evidence; must not already exist")
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="Tag for this public Dockerfile build")
    parser.add_argument("--reuse-image", action="store_true", help="Use a prior build of this exact case; run identity is still checked")
    args = parser.parse_args()
    try:
        return execute(args)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        if args.out.is_dir():
            (args.out / "run-error.txt").write_text(str(exc) + "\n")
        print("FAILED: " + str(exc))
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
