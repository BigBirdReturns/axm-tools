#!/usr/bin/env python3
"""Bind a signed SCHISM Python task to an observed runtime and input snapshot.

Stack owns publisher trust, installation, run authorization and process custody.
This opt-in payload launcher checks the retained signed package again, requires
an exact operator-selected runtime digest, snapshots every declared input, then
executes the signed Python command. It creates receipts only in SCHISM_WORK.
The local account remains the security boundary; this is not a sandbox or a
claim of complete interpreter/library/driver closure.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.dont_write_bytecode = True
from preflight import (ContractError, check, digest, file_identity, keys, need,
                       native_verifier, read_json, relative, sha_value, text,
                       validate_contract)

DISPATCH = "dependency-dispatch.json"
TOKEN = re.compile(r"\{([^{}]+)\}")


def _absolute(value, label):
    text(value, label, 4096)
    path = Path(value)
    need(path.is_absolute(), label + " must be absolute")
    return path


def _write_receipt(work, receipt):
    target = work / "dependency-dispatch-receipt.json"
    raw = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    # Work is a unique native Stack run directory. Never replace an old receipt.
    with target.open("xb") as stream:
        stream.write(raw)


def validate_dispatch(doc, application, prerequisites):
    keys(doc, {"schema", "application", "command", "input_destinations"}, "dispatch")
    need(doc["schema"] == "schism.dependency-dispatch/v1", "Unsupported dispatch schema")
    need(doc["application"] == prerequisites["application"], "Dispatch application differs from prerequisites")
    need(all(application.get(k) == v for k, v in doc["application"].items()), "Dispatch application differs from signed manifest")
    command = doc["command"]
    need(isinstance(command, list) and 2 <= len(command) <= 64 and command[0] == "{python}", "Dispatch requires one explicit Python command")
    for arg in command:
        text(arg, "Command argument", 4096)
        tokens = TOKEN.findall(arg)
        for token in tokens:
            need(token in {"python", "release", "data", "work"} or token.startswith("input:"), "Unknown command token")
        residue = TOKEN.sub("", arg)
        need("{" not in residue and "}" not in residue, "Malformed command token")
    need(command[1].startswith("{release}/") and command[1].endswith(".py"), "The command must run a signed payload Python script")
    relative(command[1][len("{release}/"):])
    need(all("{python}" not in arg for arg in command[1:]), "Interpreter may appear only as the command executable")
    need(isinstance(doc["input_destinations"], dict), "Input destinations must be an object")
    inputs = {row["id"] for row in prerequisites["inputs"]}
    need(set(doc["input_destinations"]) == inputs, "Every prerequisite input must have exactly one snapshot destination")
    destinations = []
    for destination in doc["input_destinations"].values():
        relative(destination)
        destinations.append(destination.casefold())
    need(len(set(destinations)) == len(destinations), "Snapshot destinations collide")
    for a in destinations:
        need(not any(b.startswith(a + "/") for b in destinations if a != b), "Snapshot destination is also a directory")
    used = {token[6:] for arg in command for token in TOKEN.findall(arg) if token.startswith("input:")}
    need(used <= inputs, "Command refers to an undeclared input")
    need([r["id"] for r in prerequisites["executables"]] == ["python"], "Bound task v1 supports exactly the declared Python runtime")
    return doc


def prepare(environ, receipt):
    payload = _absolute(environ.get("SCHISM_RELEASE"), "SCHISM_RELEASE").resolve(strict=True)
    data = _absolute(environ.get("SCHISM_DATA"), "SCHISM_DATA").resolve(strict=True)
    work = _absolute(environ.get("SCHISM_WORK"), "SCHISM_WORK").resolve(strict=True)
    need(payload.name == "payload" and work.is_dir() and data.is_dir(), "Expected native Stack release/data/work directories")
    release_dir = payload.parent
    state = release_dir.parent.parent
    need(release_dir.parent.name == "releases", "Release does not use the native Stack layout")
    need(data == state / "data" / environ.get("SCHISM_APP_ID", ""), "Data directory differs from the native application")
    need(work.parent == state / "work" / environ.get("SCHISM_APP_ID", ""), "Work directory differs from the native application")
    config_path = _absolute(environ.get("AXM_DISPATCH_BINDINGS"), "AXM_DISPATCH_BINDINGS")
    config_raw = config_path.read_bytes()
    config = read_json(config_raw)
    keys(config, {"schema", "controller", "publisher_key_id", "release_id", "python", "inputs"}, "operator binding")
    need(config["schema"] == "schism.operator-dispatch-binding/v1", "Unsupported operator binding")
    keys(config["python"], {"path", "sha256"}, "operator Python binding")
    sha_value(config["python"]["sha256"])
    sha_value(config["publisher_key_id"])
    sha_value(config["release_id"])
    need(config["release_id"] == release_dir.name, "Operator selected a different release")
    need(isinstance(config["inputs"], dict), "Operator input bindings must be an object")
    runtime = _absolute(config["python"]["path"], "Python binding")
    controller = _absolute(config["controller"], "Controller source")
    verifier, _base = native_verifier(controller)
    metadata = verifier.verify_directory(release_dir)
    need(metadata["release_id"] == config["release_id"], "Directory release identity differs")
    need(metadata["application"]["id"] == environ.get("SCHISM_APP_ID"), "Application identity differs")
    package = state / "packages" / (config["release_id"] + ".schism")
    result = check(package, controller, config["publisher_key_id"],
                   {"python": str(runtime)}, config["inputs"])
    receipt["preflight"] = result
    need(result["status"] == "passed", "Prerequisite preflight refused dispatch")
    need(result["package"]["release_id"] == metadata["release_id"], "Retained package differs from activated release")
    observed_runtime = next(c["detail"]["identity"] for c in result["checks"] if c["id"] == "executable:python")
    need(observed_runtime["sha256"] == config["python"]["sha256"], "Runtime changed from the operator's observation")
    prerequisites = validate_contract(read_json((payload / "dependency-support.json").read_bytes()))
    dispatch_raw = (payload / DISPATCH).read_bytes()
    dispatch = validate_dispatch(read_json(dispatch_raw), metadata["application"], prerequisites)
    need(set(config["inputs"]) == {row["id"] for row in prerequisites["inputs"]}, "Operator bindings must cover exactly the declared inputs")
    snapshots = work / "bound-inputs"
    snapshots.mkdir(exist_ok=False)
    snapshot_paths, snapshot_rows = {}, []
    for row in prerequisites["inputs"]:
        source = _absolute(config["inputs"][row["id"]], "Input binding")
        destination = snapshots / dispatch["input_destinations"][row["id"]]
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Open once and validate the copied bytes, so later source changes cannot
        # replace the data actually consumed by the task.
        h, count = hashlib.sha256(), 0
        with source.open("rb") as src, destination.open("xb") as dst:
            while chunk := src.read(1024 * 1024):
                count += len(chunk)
                need(count <= row["bytes"], "Input grew while snapshotting")
                h.update(chunk)
                dst.write(chunk)
        need(count == row["bytes"] and h.hexdigest() == row["sha256"], "Input changed before its dispatch snapshot")
        destination.chmod(0o400)
        snapshot_paths[row["id"]] = destination
        snapshot_rows.append({"id": row["id"], "source": str(source), "snapshot": file_identity(destination)})
    need(file_identity(runtime) == observed_runtime, "Interpreter changed before dispatch")
    need(config_path.read_bytes() == config_raw, "Operator bindings changed during preparation")
    need(verifier.verify_directory(release_dir) == metadata, "Signed release changed before dispatch")
    tokens = {"python": str(runtime), "release": str(payload), "data": str(data), "work": str(work),
              **{"input:" + key: str(value) for key, value in snapshot_paths.items()}}
    command = [TOKEN.sub(lambda m: tokens[m.group(1)], arg) for arg in dispatch["command"]]
    script = Path(command[1]).resolve(strict=True)
    need(script.is_relative_to(payload) and script.is_file(), "Task script escaped its signed payload")
    # Preserve sibling-module imports while rejecting user-site and PYTHON*
    # environment configuration. Stack's runtime owns the launcher dependencies.
    command[1:1] = ["-s", "-E", "-B"]
    child_env = {k: v for k, v in environ.items() if k not in {"AXM_DISPATCH_BINDINGS"} and not k.startswith("PYTHON")}
    child_env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1"})
    receipt.update({"operator_binding_sha256": digest(config_raw), "dispatch_sha256": digest(dispatch_raw),
                    "release_id": metadata["release_id"], "publisher_key_id": config["publisher_key_id"],
                    "runtime": observed_runtime, "snapshots": snapshot_rows, "command": command,
                    "authority": "Existing native Stack publisher trust and explicit run operation"})
    return work, command, child_env, snapshot_rows, observed_runtime


def execute(environ=None):
    environ = dict(os.environ if environ is None else environ)
    receipt = {"schema": "schism.bound-task-receipt/v1", "started_at": datetime.now(timezone.utc).isoformat(),
               "status": "refused", "application_command_attempted": False, "application_command_executed": False,
               "scope": "Signed Python script, exact selected executable and input snapshots; runtime libraries and same-account hostile mutation are outside this boundary"}
    work = None
    try:
        work = _absolute(environ.get("SCHISM_WORK"), "SCHISM_WORK").resolve(strict=True)
        need(work.is_dir(), "Native run work directory is absent")
        work, command, child_env, snapshots, runtime = prepare(environ, receipt)
        # Recheck the selected file at the last user-space dispatch boundary.
        need(file_identity(command[0]) == runtime, "Interpreter changed at dispatch")
        receipt["application_command_attempted"] = True
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL, env=child_env,
                                 cwd=environ["SCHISM_RELEASE"])
        receipt["application_command_executed"] = True
        receipt["exit_code"] = child.wait()
        need(file_identity(command[0]) == runtime, "Interpreter changed during execution")
        for row in snapshots:
            need(file_identity(row["snapshot"]["path"]) == row["snapshot"], "Task changed a bound input snapshot")
        need(child.returncode == 0, "Bound task exited unsuccessfully")
        receipt["status"] = "passed"
    except Exception as exc:
        receipt["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if receipt["application_command_executed"]:
            receipt["status"] = "failed"
    receipt["finished_at"] = datetime.now(timezone.utc).isoformat()
    if work is not None:
        try:
            _write_receipt(work, receipt)
        except Exception as exc:
            receipt["status"] = "failed"
            receipt["receipt_error"] = str(exc)
    print(json.dumps(receipt, sort_keys=True, indent=2), flush=True)
    return 0 if receipt["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(execute())
