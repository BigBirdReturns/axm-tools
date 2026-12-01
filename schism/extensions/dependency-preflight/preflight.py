#!/usr/bin/env python3
"""Observe signed application prerequisites without running application code.

The native Stack verifier owns package/signature semantics. This adapter only
reads its exact reviewed sources, the selected package and caller-bound files.
It probes an explicitly selected trusted Python with fixed isolated stdlib code.
Receipts go to stdout; no state, trust grant, installation or data write occurs.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
SCHEMA = "schism.dependency-support/v1"
SIDECAR = "dependency-support.json"
MAX_FILE = 512 * 1024 * 1024
HEX = re.compile(r"[a-f0-9]{64}\Z")
IDENT = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")
PROBE = (
    "import json,platform,sys;print(json.dumps({"
    "'implementation':platform.python_implementation(),"
    "'version':list(sys.version_info[:3]),'system':platform.system(),"
    "'machine':platform.machine()}))"
)


class ContractError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise ContractError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, "Duplicate JSON key: " + key)
            result[key] = value
        return result
    need(len(raw) <= 65536, "Contract or binding exceeds 64 KiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ContractError("Non-finite JSON")))


def keys(value, expected, label):
    need(isinstance(value, dict) and set(value) == set(expected), "Unknown or missing " + label + " fields")


def text(value, label, maximum=512):
    need(isinstance(value, str) and 0 < len(value) <= maximum and "\x00" not in value, label + " must be bounded text")


def relative(value):
    text(value, "Payload path", 512)
    need(not value.startswith("/") and "\\" not in value and ":" not in value and
         all(p not in {"", ".", ".."} for p in value.split("/")), "Document path must stay inside the payload")


def sha_value(value):
    need(isinstance(value, str) and bool(HEX.fullmatch(value)), "Expected a lowercase SHA-256")


def architecture(value):
    return {"amd64": "x86_64", "x64": "x86_64", "arm64": "aarch64"}.get(value.lower(), value.lower())


def validate_contract(doc):
    """Validate the closed v1 schema without importing a schema framework."""
    keys(doc, {"schema", "application", "platform", "executables", "inputs", "rights", "support"}, "contract")
    need(doc["schema"] == SCHEMA, "Unsupported dependency/support schema")
    keys(doc["application"], {"id", "version", "data_schema"}, "application binding")
    for name, value in doc["application"].items():
        text(value, "Application " + name, 100)
    keys(doc["platform"], {"systems", "architectures"}, "platform")
    for field in ("systems", "architectures"):
        values = doc["platform"][field]
        need(isinstance(values, list) and 1 <= len(values) <= 8, "Platform lists require 1–8 entries")
        for item in values:
            text(item, field, 64)
        need(len(set(values)) == len(values), "Duplicate platform entry")
    need(set(doc["platform"]["systems"]) <= {"Linux", "Windows", "Darwin"}, "Unsupported system name")
    for value in doc["platform"]["architectures"]:
        need(value == architecture(value), "Use canonical architecture names")
    for field, maximum in (("executables", 8), ("inputs", 64), ("rights", 32)):
        need(isinstance(doc[field], list) and len(doc[field]) <= maximum, field + " list exceeds its bound")
    for field in ("executables", "inputs"):
        ids = []
        for row in doc[field]:
            need(isinstance(row, dict) and isinstance(row.get("id"), str) and bool(IDENT.fullmatch(row["id"])), "Invalid prerequisite id")
            ids.append(row["id"])
        need(len(ids) == len(set(ids)), "Duplicate prerequisite id")
    for row in doc["executables"]:
        keys(row, {"id", "kind", "implementation", "minimum_version", "sha256"}, "executable")
        need(row["kind"] == "python" and row["implementation"] == "CPython", "Only explicit CPython probes are supported in v1")
        version = row["minimum_version"]
        need(isinstance(version, list) and len(version) == 3 and all(type(n) is int and 0 <= n <= 999 for n in version), "minimum_version must be three integers")
        if row["sha256"] is not None:
            sha_value(row["sha256"])
    for row in doc["inputs"]:
        keys(row, {"id", "bytes", "sha256", "purpose"}, "input")
        need(type(row["bytes"]) is int and 0 <= row["bytes"] <= MAX_FILE, "Input size is outside the supported bound")
        sha_value(row["sha256"])
        text(row["purpose"], "Input purpose")
    components = []
    for row in doc["rights"]:
        keys(row, {"component", "status", "path", "sha256"}, "rights declaration")
        text(row["component"], "Rights component", 100)
        components.append(row["component"])
        need(row["status"] in {"license_text_supplied", "recipient_supplied", "unresolved"}, "Unknown rights status")
        if row["status"] == "license_text_supplied":
            relative(row["path"])
            sha_value(row["sha256"])
        else:
            need(row["path"] is None and row["sha256"] is None, "Undocumented rights must not imply a supplied document")
    need(len(components) == len(set(components)), "Duplicate rights component")
    support = doc["support"]
    keys(support, {"status", "provider", "terms_path", "terms_sha256"}, "support")
    need(support["status"] in {"not_committed", "document_supplied"}, "Unknown support status")
    if support["status"] == "document_supplied":
        text(support["provider"], "Declared support provider", 200)
        relative(support["terms_path"])
        sha_value(support["terms_sha256"])
    else:
        need(all(support[k] is None for k in ("provider", "terms_path", "terms_sha256")), "No support commitment may be invented")
    return doc


def file_identity(path):
    """Read one bounded regular file and detect a concurrent ordinary change."""
    path = Path(path)
    need(path.is_absolute(), "Bindings must use absolute paths")
    resolved = path.resolve(strict=True)
    before = resolved.stat()
    need(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_FILE, "Binding must be a bounded regular file")
    h = hashlib.sha256()
    with resolved.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        need((before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino), "Bound file identity changed")
        count = 0
        while chunk := stream.read(1024 * 1024):
            count += len(chunk)
            need(count <= MAX_FILE, "Bound file exceeded its allocation")
            h.update(chunk)
        after = os.fstat(stream.fileno())
    need((opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) ==
         (after.st_size, after.st_mtime_ns, after.st_ctime_ns) and count == opened.st_size,
         "Bound file changed while hashing")
    return {"path": str(path), "resolved_path": str(resolved), "bytes": count, "sha256": h.hexdigest()}


def native_verifier(controller):
    """Load unchanged reviewed Stack source in memory, without bytecode files.

    The three modules implement the native verifier. Loading bound source bytes
    avoids stale/ambient schism_stack modules and cached bytecode at the caller.
    No private identity or Store is initialized; bundle inspection only verifies.
    """
    controller = Path(controller).resolve(strict=True)
    expected = read_json((HERE / "BASE_SOURCE.json").read_bytes())
    sources = {}
    for name, wanted in expected["files"].items():
        raw = (controller / name).read_bytes()
        need(digest(raw) == wanted, "Controller source differs from the reviewed verifier: " + name)
        sources[name] = raw
    prefix = "_schism_preflight_native_" + digest(str(controller).encode())[:16]
    package = types.ModuleType(prefix)
    package.__path__ = []
    sys.modules[prefix] = package
    loaded = [prefix]
    prior_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        for short in ("common", "identity", "bundle"):
            name = prefix + "." + short
            module = types.ModuleType(name)
            module.__package__ = prefix
            module.__file__ = str(controller / "schism_stack" / (short + ".py"))
            sys.modules[name] = module
            loaded.append(name)
            setattr(package, short, module)
            exec(compile(sources["schism_stack/" + short + ".py"], module.__file__, "exec"), module.__dict__)
        return package.bundle, expected
    finally:
        sys.dont_write_bytecode = prior_bytecode
        for name in loaded:
            sys.modules.pop(name, None)


def check(package, controller, publisher_key_id, bindings=None, inputs=None):
    """Return technical observations only. This function writes no files."""
    bindings, inputs = dict(bindings or {}), dict(inputs or {})
    receipt = {"schema": "schism.dependency-preflight/v1", "observed_at": datetime.now(timezone.utc).isoformat(),
               "status": "refused", "checks": [], "execution_authorized": False,
               "application_data_mutated": False, "application_command_executed": False,
               "authority_changed": False,
               "scope": "Signed prerequisite observations; application correctness, execution authority, legal rights and support acceptance remain separate"}

    def record(name, passed, detail=None):
        receipt["checks"].append({"id": name, "passed": bool(passed), "detail": detail})
        return bool(passed)

    try:
        sha_value(publisher_key_id)
        verifier, base = native_verifier(controller)
        before = file_identity(Path(package).absolute())
        release, _envelope, payload = verifier._read_bundle(Path(package).absolute())
        after = file_identity(Path(package).absolute())
        need(before == after, "Package changed during inspection")
        need(release["publisher"]["key_id"] == publisher_key_id, "Package publisher differs from the expected fingerprint")
        receipt["package"] = {**before, "release_id": release["release_id"], "publisher_key_id": publisher_key_id}
        receipt["controller"] = base
        record("native-package-verification", True, "Native closed inventory and Ed25519 verification; caller-pinned publisher")
        need(SIDECAR in payload, "Signed payload lacks " + SIDECAR)
        raw = payload[SIDECAR][0]
        doc = validate_contract(read_json(raw))
        need(all(release["application"].get(k) == v for k, v in doc["application"].items()), "Sidecar application differs from signed manifest")
        receipt["contract"] = {"schema": SCHEMA, "sha256": digest(raw), "application": doc["application"]}
        record("contract-binding", True)
        for row in doc["rights"]:
            if row["status"] == "license_text_supplied":
                need(row["path"] in payload and digest(payload[row["path"]][0]) == row["sha256"], "Rights document is absent or differs: " + row["component"])
        support = doc["support"]
        if support["status"] == "document_supplied":
            need(support["terms_path"] in payload and digest(payload[support["terms_path"]][0]) == support["terms_sha256"], "Support document is absent or differs")
        receipt["declared_rights"] = doc["rights"]
        receipt["declared_support"] = support
        record("declared-document-bytes", True, "Document identity only; no legal or service acceptance inferred")
        need(set(bindings) <= {r["id"] for r in doc["executables"]}, "Unexpected executable binding")
        need(set(inputs) <= {r["id"] for r in doc["inputs"]}, "Unexpected input binding")
        observed = {"system": platform.system(), "architecture": architecture(platform.machine())}
        receipt["host"] = observed
        record("platform-system", observed["system"] in doc["platform"]["systems"], observed)
        record("platform-architecture", observed["architecture"] in doc["platform"]["architectures"], observed)
        for row in doc["executables"]:
            name = "executable:" + row["id"]
            try:
                need(row["id"] in bindings, "Missing explicit interpreter binding")
                identity = file_identity(bindings[row["id"]])
                if row["sha256"] is not None:
                    need(identity["sha256"] == row["sha256"], "Interpreter digest differs")
                env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "PATH", "LANG", "LC_ALL") if k in os.environ}
                proc = subprocess.run([str(bindings[row["id"]]), "-I", "-S", "-B", "-c", PROBE],
                                      stdin=subprocess.DEVNULL, capture_output=True, timeout=10, env=env,
                                      cwd=HERE, check=False)
                need(proc.returncode == 0 and len(proc.stdout) <= 8192 and len(proc.stderr) <= 8192, "Interpreter probe failed")
                actual = read_json(proc.stdout)
                keys(actual, {"implementation", "version", "system", "machine"}, "interpreter probe")
                need(actual["implementation"] == row["implementation"], "Interpreter implementation differs")
                need(isinstance(actual["version"], list) and len(actual["version"]) == 3 and
                     all(type(n) is int for n in actual["version"]) and actual["version"] >= row["minimum_version"], "Interpreter version is below its prerequisite")
                need(actual["system"] in doc["platform"]["systems"] and architecture(actual["machine"]) in doc["platform"]["architectures"], "Interpreter platform differs")
                need(file_identity(bindings[row["id"]]) == identity, "Interpreter changed during probe")
                record(name, True, {"identity": identity, "observed": actual})
            except Exception as exc:
                record(name, False, {"error": str(exc), "type": type(exc).__name__})
        for row in doc["inputs"]:
            name = "input:" + row["id"]
            try:
                need(row["id"] in inputs, "Missing explicit input binding")
                actual = file_identity(inputs[row["id"]])
                need(actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"], "Input size or digest differs")
                record(name, True, actual)
            except Exception as exc:
                record(name, False, {"error": str(exc), "type": type(exc).__name__})
    except Exception as exc:
        record("verification-or-contract", False, {"error": str(exc), "type": type(exc).__name__})
    receipt["status"] = "passed" if receipt["checks"] and all(c["passed"] for c in receipt["checks"]) else "refused"
    return receipt


def mapping(values):
    result = {}
    for value in values:
        key, sep, path = value.partition("=")
        need(sep and IDENT.fullmatch(key) and key not in result and path, "Bindings require unique ID=/absolute/path entries")
        result[key] = path
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controller", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--publisher-key-id", required=True)
    parser.add_argument("--bind", action="append", default=[])
    parser.add_argument("--input", action="append", default=[])
    args = parser.parse_args()
    try:
        receipt = check(args.package, args.controller, args.publisher_key_id, mapping(args.bind), mapping(args.input))
    except ContractError as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, sort_keys=True, indent=2))
    return 0 if receipt["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
