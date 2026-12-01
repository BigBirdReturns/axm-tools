#!/usr/bin/env python3
"""Exercise real signed-task receiver dispatch and focused refusal boundaries."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

sys.dont_write_bytecode = True
from stage_bound_examples import stage, hashed, write
from bound_task import validate_dispatch


def inventory(root):
    return {p.relative_to(root).as_posix(): hashed(p) for p in sorted(Path(root).rglob("*")) if p.is_file()}


def run(schism_root, replay_source, out):
    schism_root, out = Path(schism_root).resolve(), Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    controller = schism_root / "stack"
    controller_before = inventory(controller)
    write(out / "CONTROLLER-BEFORE.json", controller_before)
    staged = stage(schism_root, replay_source, out / "staged")
    publisher_state, recipient = out / "publisher", out / "recipient"
    commands, cases = [], []
    packages = out / "packages"
    packages.mkdir()

    def native(state, *args, succeeds=True):
        proc = subprocess.run([sys.executable, "-B", str(controller / "schism.py"),
                               "--state", str(state), *map(str, args)], capture_output=True,
                              text=True, timeout=90, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        commands.append({"state": str(state), "arguments": list(map(str, args)),
                         "exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr})
        try:
            value = json.loads(proc.stdout)
        except json.JSONDecodeError:
            value = {"raw_stdout": proc.stdout, "stderr": proc.stderr}
        if succeeds and proc.returncode:
            raise RuntimeError("Native command failed: " + str(args) + " " + json.dumps(value))
        if not succeeds and proc.returncode == 0:
            raise AssertionError("Native refusal unexpectedly succeeded: " + str(args))
        return value

    def case(name, condition, **detail):
        item = {"name": name, "passed": bool(condition), **detail}
        cases.append(item)
        print(json.dumps({"case": name, "passed": item["passed"]}), flush=True)
        if not condition:
            raise AssertionError(name)

    native(publisher_state, "init", "--name", "Bound dispatch isolated qualification publisher")
    native(recipient, "init", "--name", "Bound dispatch isolated qualification receiver")
    key = native(publisher_state, "identity")["key_id"]
    releases, configs, trusted_apps = {}, {}, []
    runtime_hash = hashed(Path(sys.executable).resolve())
    for app_id, row in staged["apps"].items():
        package = packages / (app_id + ".schism")
        metadata = native(publisher_state, "pack", row["source"], "--output", package)
        releases[app_id] = metadata
        native(recipient, "import", package)
        denial = native(recipient, "deploy", metadata["release_id"], "--expect", 0, succeeds=False)
        case(app_id + ":native-trust-required", not (recipient / "data" / app_id).exists(), refusal=denial)
        trusted_apps.append(app_id)
        scopes = [value for name in trusted_apps for value in ("--app", name)]
        native(recipient, "trust", package, *scopes, "--label", "Explicit isolated test authorization")
        config = {"schema": "schism.operator-dispatch-binding/v1", "controller": str(controller),
                  "publisher_key_id": key, "release_id": metadata["release_id"],
                  "python": {"path": str(Path(sys.executable).absolute()), "sha256": runtime_hash},
                  "inputs": row["inputs"]}
        config_path = out / (app_id + "-bindings.json")
        write(config_path, config)
        env_path = out / (app_id + "-environment.json")
        write(env_path, {"AXM_DISPATCH_BINDINGS": str(config_path)})
        native(recipient, "configure", app_id, "--environment", env_path)
        native(recipient, "deploy", metadata["release_id"], "--expect", 0)
        configs[app_id] = {"value": config, "path": config_path}
        # The separately imported package now supplies every application byte.
        Path(row["source"]).rename(Path(row["source"]).with_name(app_id + "-withdrawn"))

    def execute(app_id, expected=True):
        before = inventory(recipient / "data" / app_id)
        state = native(recipient, "status")
        current = next(x for x in state["applications"] if x["id"] == app_id)
        result = native(recipient, "run", app_id, "--expect", current["generation"], succeeds=expected)
        state = native(recipient, "status")
        current = next(x for x in state["applications"] if x["id"] == app_id)
        run_id = current["run_id"]
        receipt_path = recipient / "work" / app_id / run_id / "dependency-dispatch-receipt.json"
        receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else None
        after = inventory(recipient / "data" / app_id)
        return {"result": result, "receipt": receipt, "receipt_path": str(receipt_path),
                "run_id": run_id, "data_unchanged": before == after,
                "log": str(recipient / "logs" / (run_id + ".log"))}

    csv_success = execute("csv-summary-bound")
    summary = json.loads((recipient / "data" / "csv-summary-bound" / "summary.json").read_text())
    case("actual-csv-result-from-withdrawn-source", summary["rows"] == 3 and summary["numeric"]["value"]["sum"] == 12
         and csv_success["receipt"]["status"] == "passed", run=csv_success, summary=summary)
    replay_success = execute("passive-replay-check")
    log = Path(replay_success["log"]).read_text()
    case("actual-passive-replay-677-records", replay_success["receipt"]["status"] == "passed"
         and '"entries": 677' in log and '"independent_manifest_expectation_matched": true' in log,
         run=replay_success)
    receipt = replay_success["receipt"]
    case("all-replay-inputs-consumed-as-snapshots", len(receipt["snapshots"]) == 4
         and all(Path(row["snapshot"]["path"]).is_relative_to(recipient / "work")
                 and hashed(row["snapshot"]["path"]) == row["snapshot"]["sha256"] for row in receipt["snapshots"]),
         original_manifest_digest=staged["replay_source_verification"]["manifest_sha256"])

    cfg = configs["csv-summary-bound"]
    def refusal(name, mutate, expected_text):
        changed = copy.deepcopy(cfg["value"])
        mutate(changed)
        write(cfg["path"], changed)
        outcome = execute("csv-summary-bound", False)
        write(cfg["path"], cfg["value"])
        r = outcome["receipt"]
        case(name, r is not None and r["status"] == "refused" and not r["application_command_executed"]
             and outcome["data_unchanged"] and expected_text in r["error"]["message"], run=outcome)

    refusal("changed-runtime-identity-refused", lambda x: x["python"].update(sha256="0" * 64), "Runtime changed")
    refusal("wrong-release-selection-refused", lambda x: x.update(release_id="0" * 64), "different release")
    refusal("wrong-publisher-selection-refused", lambda x: x.update(publisher_key_id="0" * 64), "preflight refused")
    refusal("missing-input-binding-refused", lambda x: x.update(inputs={}), "preflight refused")
    source = Path(cfg["value"]["inputs"]["csv-input"])
    original = source.read_bytes()
    source.write_bytes(original.replace(b"alpha,2", b"alpha,9"))
    outcome = execute("csv-summary-bound", False)
    source.write_bytes(original)
    case("changed-input-refused-before-command", outcome["receipt"]["status"] == "refused"
         and not outcome["receipt"]["application_command_executed"] and outcome["data_unchanged"], run=outcome)

    release = recipient / "releases" / releases["csv-summary-bound"]["release_id"] / "payload"
    dispatch_path = release / "dependency-dispatch.json"
    original = dispatch_path.read_bytes()
    dispatch_path.write_bytes(original + b" ")
    state = native(recipient, "status")
    current = next(x for x in state["applications"] if x["id"] == "csv-summary-bound")
    data_before = inventory(recipient / "data" / "csv-summary-bound")
    denial = native(recipient, "run", "csv-summary-bound", "--expect", current["generation"], succeeds=False)
    dispatch_path.write_bytes(original)
    case("native-signed-dispatch-tamper-refused", data_before == inventory(recipient / "data" / "csv-summary-bound"), refusal=denial)

    launcher = release / "bound_task.py"
    original_launcher = launcher.read_bytes()
    launcher.write_bytes(original_launcher + b"\n# Deliberate unsigned launcher mutation\n")
    denial = native(recipient, "run", "csv-summary-bound", "--expect", current["generation"], succeeds=False)
    launcher.write_bytes(original_launcher)
    state_after = native(recipient, "status")
    app_after = next(x for x in state_after["applications"] if x["id"] == "csv-summary-bound")
    case("native-launcher-tamper-refused-before-spawn", app_after["run_id"] == current["run_id"]
         and data_before == inventory(recipient / "data" / "csv-summary-bound"), refusal=denial)

    native(recipient, "revoke", key)
    denial = native(recipient, "run", "csv-summary-bound", "--expect", current["generation"], succeeds=False)
    case("native-revoked-publisher-refused", data_before == inventory(recipient / "data" / "csv-summary-bound"), refusal=denial)

    prerequisites = json.loads((release / "dependency-support.json").read_text())
    dispatch = json.loads(dispatch_path.read_text())
    invalid = copy.deepcopy(dispatch)
    invalid["input_destinations"]["csv-input"] = "../escape.csv"
    try:
        validate_dispatch(invalid, releases["csv-summary-bound"]["application"], prerequisites)
        rejected = False
    except ValueError:
        rejected = True
    case("snapshot-path-escape-refused", rejected)
    invalid = copy.deepcopy(dispatch)
    invalid["command"] = ["{python}", "-c", "print('unauthorized alternate code')"]
    try:
        validate_dispatch(invalid, releases["csv-summary-bound"]["application"], prerequisites)
        rejected = False
    except ValueError:
        rejected = True
    case("unsigned-command-form-refused", rejected)

    controller_after = inventory(controller)
    write(out / "CONTROLLER-AFTER.json", controller_after)
    source_check = subprocess.run([sys.executable, "-B", str(controller / "scripts" / "verify_source.py"), str(controller)],
                                  capture_output=True, text=True, timeout=30)
    case("original-controller-source-unchanged", controller_after == controller_before and source_check.returncode == 0,
         original_source_verifier={"exit_code": source_check.returncode, "stdout": source_check.stdout, "stderr": source_check.stderr})
    report = {"schema": "schism.bound-dispatch-qualification/v1", "status": "passed", "cases": cases,
              "case_count": len(cases), "passed": sum(x["passed"] for x in cases), "commands": commands,
              "staging": staged, "releases": releases, "publisher_key_id": key,
              "recipient_state": str(recipient), "python": sys.version, "platform": platform.platform(),
              "applications_executed": 2, "training_runs": 0, "networked_application_commands": 0,
              "source_withdrawal": "Staging application source directories renamed after import; receiver used its signed retained copies",
              "limitations": ["One receiving host per invocation; separate publisher/receiver identities are not separate organisations",
                              "Selected executable is bound; interpreter libraries and drivers are not a complete runtime closure",
                              "The OS account remains the boundary; hostile same-account concurrent mutation is not contained",
                              "Passive replay has no project licence; private recipient exercise only"]}
    write(out / "QUALIFICATION.json", report)
    print(json.dumps({"status": report["status"], "passed": report["passed"], "cases": len(cases),
                      "receipt": str(out / "QUALIFICATION.json")}), flush=True)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schism-root", type=Path, required=True)
    parser.add_argument("--replay-source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.schism_root, args.replay_source, args.out))
