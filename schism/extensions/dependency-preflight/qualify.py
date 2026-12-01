#!/usr/bin/env python3
"""Finite native qualification using isolated supplier state and signed packages.

This authoring/qualification command writes only its new output tree. The
preflight under test has no receipt-output option and does not deploy an app.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
from preflight import check, architecture, validate_contract
from stage_examples import stage

HERE = Path(__file__).resolve().parent


def hashed(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(root):
    return {p.relative_to(root).as_posix(): {"bytes": p.stat().st_size, "sha256": hashed(p)}
            for p in sorted(Path(root).rglob("*")) if p.is_file()}


def run(schism_root, out):
    schism_root, out = Path(schism_root).resolve(), Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    controller = schism_root / "stack"
    frozen_before = {name: inventory(schism_root / name) for name in
                     ("stack", "fieldnotes/versions/1.1.0")}
    staged = out / "staged"
    stage_receipt = stage(schism_root, staged)
    state = out / "supplier-state"
    packages = out / "packages"
    packages.mkdir()
    data = out / "application-data"
    data.mkdir()
    (data / "retained-note.json").write_text('{"revision":7,"body":"Keep this exact note"}\n')
    calls = []

    def native(*args):
        proc = subprocess.run([sys.executable, "-B", str(controller / "schism.py"), "--state", str(state), *map(str, args)],
                              capture_output=True, text=True, timeout=60)
        calls.append({"argv": list(map(str, args)), "exit_code": proc.returncode,
                      "stdout": proc.stdout, "stderr": proc.stderr})
        if proc.returncode:
            raise RuntimeError("Native command failed: " + proc.stderr)
        return json.loads(proc.stdout)

    def pack(name, source):
        package = packages / (name + ".schism")
        release = native("pack", source, "--output", package)
        return package, release

    native("init", "--name", "Isolated prerequisite qualification publisher")
    publisher = native("identity")["key_id"]
    original_csv, csv_release = pack("csv", staged / "csv-summary")
    original_fieldnotes, field_release = pack("fieldnotes", staged / "fieldnotes")
    csv_input = staged / "inputs" / "csv-input.csv"
    bad_input = staged / "inputs" / "changed.csv"
    bad_input.write_bytes(csv_input.read_bytes().replace(b"alpha,2", b"alpha,9"))
    variants = out / "variants"
    variants.mkdir()

    def variant(name, mutate, remove_sidecar=False):
        source = variants / name
        shutil.copytree(staged / "csv-summary", source)
        path = source / "dependency-support.json"
        doc = json.loads(path.read_text())
        mutate(doc)
        path.write_text(json.dumps(doc, indent=2) + "\n")
        if remove_sidecar:
            path.unlink()
        return pack(name, source)[0]

    other_arch = "aarch64" if architecture(platform.machine()) != "aarch64" else "x86_64"
    wrong_arch = variant("wrong-architecture", lambda d: d["platform"].update(architectures=[other_arch]))
    bad_contract = variant("different-application", lambda d: d["application"].update(version="9.9.9"))
    unknown_field = variant("unknown-contract-field", lambda d: d.update(installation_command=["must", "never", "execute"]))
    bad_interpreter = variant("interpreter-digest", lambda d: d["executables"][0].update(sha256="0" * 64))
    missing_sidecar = variant("missing-sidecar", lambda d: None, remove_sidecar=True)
    wrong_rights = variant("missing-rights-document", lambda d: d["rights"][0].update(path="MISSING-LICENSE"))
    tampered = packages / "tampered-sidecar.schism"
    with zipfile.ZipFile(original_csv) as src, zipfile.ZipFile(tampered, "w") as dst:
        for member in src.infolist():
            raw = src.read(member.filename)
            if member.filename == "payload/dependency-support.json":
                raw = raw.replace(b'"minimum_version"', b'"maximum_version"')
            dst.writestr(member, raw)
    sentinel = data / "APPLICATION_EXECUTED"
    command_source = variants / "command-must-never-run"
    shutil.copytree(staged / "csv-summary", command_source)
    manifest_path = command_source / "schism.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["command"] = [sys.executable, "-c", "from pathlib import Path;Path(" + repr(str(sentinel)) + ").write_text('executed')"]
    manifest_path.write_text(json.dumps(manifest) + "\n")
    no_execute = pack("command-must-never-run", command_source)[0]

    for name in ("csv-summary", "fieldnotes"):
        validate_contract(json.loads((HERE / "examples" / (name + ".json")).read_text()))
    json.loads((HERE / "schema.json").read_text())
    observed = []

    def exercise(name, package, expected, *, binding=None, input_path=csv_input,
                 key=publisher, expected_failure=None, cli=False, no_input=False):
        before = {"data": inventory(data), "inputs": inventory(staged / "inputs"),
                  "state": inventory(state), "staged": inventory(staged), "package": hashed(package)}
        bound = {"python": str(binding if binding is not None else Path(sys.executable).absolute())}
        supplied = {} if no_input else {"csv-input": str(input_path)}
        if cli:
            command = [sys.executable, "-B", str(HERE / "preflight.py"), "--controller", str(controller),
                       "--package", str(package), "--publisher-key-id", key,
                       "--bind", "python=" + bound["python"]]
            for item, path in supplied.items():
                command.extend(["--input", item + "=" + path])
            proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
            result = json.loads(proc.stdout)
            exit_ok = proc.returncode == (0 if expected else 2)
        else:
            result = check(package, controller, key, bound, supplied)
            exit_ok = True
        after = {"data": inventory(data), "inputs": inventory(staged / "inputs"),
                 "state": inventory(state), "staged": inventory(staged), "package": hashed(package)}
        expected_outcome = (result["status"] == "passed") == expected
        failure_seen = expected_failure is None or any(c["id"] == expected_failure and not c["passed"] for c in result["checks"])
        unchanged = before == after and not sentinel.exists()
        case = {"name": name, "passed": expected_outcome and failure_seen and unchanged and exit_ok,
                "expected_pass": expected, "expected_failure_seen": failure_seen,
                "data_inputs_supplier_state_source_and_package_unchanged": unchanged,
                "cli_exit_matches": exit_ok, "receipt": result}
        observed.append(case)
        print(json.dumps({"case": name, "passed": case["passed"], "observed_status": result["status"]}), flush=True)

    exercise("actual-csv-native-package-cli", original_csv, True, cli=True)
    exercise("actual-fieldnotes-native-package-library", original_fieldnotes, True, no_input=True)
    exercise("missing-interpreter-refuses-without-path-fallback", original_csv, False,
             binding=out / "absent-python", expected_failure="executable:python", cli=True)
    exercise("wrong-architecture-refuses", wrong_arch, False, expected_failure="platform-architecture")
    exercise("changed-input-digest-refuses", original_csv, False, input_path=bad_input, expected_failure="input:csv-input", cli=True)
    exercise("missing-input-binding-refuses", original_csv, False, no_input=True, expected_failure="input:csv-input")
    exercise("wrong-publisher-fingerprint-refuses", original_csv, False, key="0" * 64, expected_failure="verification-or-contract")
    exercise("tampered-signed-sidecar-refuses", tampered, False, expected_failure="verification-or-contract")
    exercise("different-application-binding-refuses", bad_contract, False, expected_failure="verification-or-contract")
    exercise("unknown-contract-command-refuses", unknown_field, False, expected_failure="verification-or-contract")
    exercise("wrong-interpreter-digest-refuses", bad_interpreter, False, expected_failure="executable:python")
    exercise("missing-sidecar-refuses", missing_sidecar, False, expected_failure="verification-or-contract")
    exercise("missing-signed-rights-document-refuses", wrong_rights, False, expected_failure="verification-or-contract")
    exercise("native-application-command-never-executed", no_execute, True)

    frozen_after = {name: inventory(schism_root / name) for name in frozen_before}
    source_check = subprocess.run([sys.executable, "-B", str(controller / "scripts" / "verify_source.py"), str(controller)],
                                  capture_output=True, text=True, timeout=30)
    source_unchanged = frozen_before == frozen_after and source_check.returncode == 0
    receipt = {"schema": "schism.dependency-preflight-qualification/v1", "status": "passed" if
               all(c["passed"] for c in observed) and source_unchanged else "failed",
               "cases": observed, "case_count": len(observed), "passed": sum(c["passed"] for c in observed),
               "native_commands": calls, "stage": stage_receipt,
               "qualified_sources": inventory(HERE), "controller_and_original_apps_unchanged": source_unchanged,
               "original_controller_source_verification": {"exit_code": source_check.returncode,
                                                            "stdout": source_check.stdout, "stderr": source_check.stderr},
               "applications_executed": 0, "gpu_jobs": 0, "support_commitment_created": False,
               "publisher_key_id": publisher, "packages": {"csv": str(original_csv), "fieldnotes": str(original_fieldnotes)},
               "native_release_ids": {"csv": csv_release["release_id"], "fieldnotes": field_release["release_id"]},
               "environment": {"system": platform.system(), "machine": platform.machine(),
                               "python": platform.python_version(), "interpreter": sys.executable},
               "scope": "CPU prerequisite and signed-sidecar mechanics using new isolated native supplier state; no app lifecycle or clean-host/external-operator acceptance"}
    (out / "QUALIFICATION.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"status": receipt["status"], "passed": receipt["passed"], "cases": len(observed),
                      "source_unchanged": source_unchanged, "receipt": str(out / "QUALIFICATION.json")}), flush=True)
    return 0 if receipt["status"] == "passed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schism-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.schism_root, args.out))
