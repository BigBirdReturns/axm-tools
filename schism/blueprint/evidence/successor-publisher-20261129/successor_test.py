#!/usr/bin/env python3
"""In-house check: can a second publisher take over an application on SCHISM Stack 0.1.1
(public source archive), with the customer's data kept, the first publisher revoked,
and a recovery onto a fresh operator done without the first publisher?
One person plays every role on one machine. Writes STEPS.json."""
import json, pathlib, subprocess, sys

X = pathlib.Path(sys.argv[1])
PY = sys.argv[2]
S = X / "src/schism-stack/schism.py"
steps = []


def sch(state, *args, expect_ok=True, label=""):
    p = subprocess.run([PY, str(S), "--state", str(X / state), *map(str, args)], capture_output=True, text=True, timeout=180)
    out = p.stdout.strip()
    try:
        doc = json.loads(out)
    except Exception:
        doc = None
    ok = (p.returncode == 0)
    steps.append({"label": label, "state": state, "args": [str(a).replace(str(X), "X") for a in args], "exit": p.returncode,
                  "as_expected": ok == expect_ok, "stdout": out[:500].replace(str(X), "X"), "stderr": p.stderr.strip()[-400:].replace(str(X), "X")})
    print(("OK  " if ok == expect_ok else "UNEXPECTED ") + label, "| exit", p.returncode, "|", (p.stderr.strip().splitlines() or [""])[-1][:200] if not ok else "")
    return doc, p


def gen(state, app="ledger"):
    doc, _ = sch(state, "status", label="status")
    steps.pop()
    for a in doc.get("applications", []):
        if a["id"] == app:
            return a["generation"], a
    return 0, None


def source(folder, version, body):
    d = X / folder
    d.mkdir(parents=True)
    (d / "schism.json").write_text(json.dumps({"schema": "schism.application/v1", "id": "ledger", "name": "Ledger", "version": version,
        "kind": "task", "command": ["{python}", "ledger.py", "{data}/ledger.jsonl"], "environment": {}, "secret_env": [],
        "data_schema": "1", "task_timeout": 60, "stop_timeout": 3}, indent=1))
    (d / "ledger.py").write_text(body)
    return d


V1 = '''import json, sys, pathlib
p = pathlib.Path(sys.argv[1]); n = len(p.read_text().splitlines()) if p.exists() else 0
with p.open("a") as f: f.write(json.dumps({"entry": n + 1, "written_by": "1.0.0"}) + chr(10))
print("entries", n + 1)
'''
V11 = V1.replace('"written_by": "1.0.0"', '"written_by": "1.1.0", "earlier_entries_read": n')
V111 = V11.replace("1.1.0", "1.1.1")
V12 = V1.replace("1.0.0", "1.2.0")


def release(doc):
    return doc["release_id"]


def ledger(state):
    _, a = gen(state)
    p = pathlib.Path(a["data_path"]) / "ledger.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


# identities: A first supplier, B successor supplier, C customer, C2 the customer's replacement operator
for st, name in (("A", "First supplier"), ("B", "Successor supplier"), ("C", "Customer"), ("C2", "Customer second operator")):
    sch(st, "init", "--name", name, label="init " + st)
idA, _ = sch("A", "identity", label="identity A"); idB, _ = sch("B", "identity", label="identity B"); idC, _ = sch("C", "identity", label="identity C")

# 1. first supplier ships 1.0.0; customer refuses until it authorises, then runs twice
a1, _ = sch("A", "pack", source("srcA-1.0.0", "1.0.0", V1), "--output", X / "ledger-1.0.0-A.schism", label="A packs 1.0.0")
sch("C", "import", X / "ledger-1.0.0-A.schism", label="C imports A 1.0.0")
sch("C", "deploy", release(a1), "--expect", 0, expect_ok=False, label="C deploys A 1.0.0 before authorising A (must refuse)")
sch("C", "trust", X / "ledger-1.0.0-A.schism", "--app", "ledger", label="C authorises A for ledger")
sch("C", "deploy", release(a1), "--expect", 0, label="C deploys A 1.0.0")
for i in range(2):
    sch("C", "run", "ledger", "--expect", gen("C")[0], label="C runs 1.0.0")

# 2. successor, holding only the open source, ships 1.1.0 under its own key
b11, _ = sch("B", "pack", source("srcB-1.1.0", "1.1.0", V11), "--output", X / "ledger-1.1.0-B.schism", label="B packs 1.1.0 under its own key")
sch("C", "import", X / "ledger-1.1.0-B.schism", label="C imports B 1.1.0")
sch("C", "deploy", release(b11), "--expect", gen("C")[0], expect_ok=False, label="C deploys B 1.1.0 before authorising B (must refuse)")
sch("C", "trust", X / "ledger-1.1.0-B.schism", "--app", "ledger", label="C authorises B for ledger")
sch("C", "deploy", release(b11), "--expect", gen("C")[0], label="C deploys B 1.1.0 over A's 1.0.0")
sch("C", "run", "ledger", "--expect", gen("C")[0], label="C runs 1.1.0 on the inherited data")

# 3. customer drops the first supplier
sch("C", "revoke", idA["key_id"], label="C revokes A")
sch("C", "rollback", "ledger", "--expect", gen("C")[0], expect_ok=False, label="C rolls back to A's 1.0.0 after revoking A (must refuse)")
a12, _ = sch("A", "pack", source("srcA-1.2.0", "1.2.0", V12), "--output", X / "ledger-1.2.0-A.schism", label="A packs 1.2.0")
sch("C", "import", X / "ledger-1.2.0-A.schism", label="C imports A 1.2.0")
sch("C", "deploy", release(a12), "--expect", gen("C")[0], expect_ok=False, label="C deploys A 1.2.0 after revoking A (must refuse)")

# 4. successor maintains alone: an update and a rollback between its own releases
b111, _ = sch("B", "pack", source("srcB-1.1.1", "1.1.1", V111), "--output", X / "ledger-1.1.1-B.schism", label="B packs 1.1.1")
sch("C", "import", X / "ledger-1.1.1-B.schism", label="C imports B 1.1.1")
sch("C", "deploy", release(b111), "--expect", gen("C")[0], label="C deploys B 1.1.1")
sch("C", "run", "ledger", "--expect", gen("C")[0], label="C runs 1.1.1")
sch("C", "rollback", "ledger", "--expect", gen("C")[0], label="C rolls back to B's 1.1.0")
sch("C", "run", "ledger", "--expect", gen("C")[0], label="C runs 1.1.0 again")
before = ledger("C")

# 5. recovery without the first supplier: back up, restore under a new operator who authorises only B
sch("C", "backup", "ledger", "--output", X / "ledger-backup.zip", label="C backs up ledger")
sch("C2", "restore", X / "ledger-backup.zip", "--key-id", idC["key_id"], label="C2 restores the backup")
sch("C2", "run", "ledger", "--expect", gen("C2")[0], expect_ok=False, label="C2 runs before authorising anyone (must refuse)")
sch("C2", "trust", X / "ledger-1.1.0-B.schism", "--app", "ledger", label="C2 authorises B only")
sch("C2", "run", "ledger", "--expect", gen("C2")[0], label="C2 runs on the restored data")
after = ledger("C2")

# 6. the customer's record of all this verifies without anyone's private key
sch("C", "export-evidence", "--output", X / "evidence-C.zip", label="C exports evidence")
sch("C2", "verify-evidence", X / "evidence-C.zip", "--key-id", idC["key_id"], label="another operator verifies C's evidence")

_, appC = gen("C"); _, appC2 = gen("C2")
summary = {"all_as_expected": all(s["as_expected"] for s in steps), "steps": len(steps),
           "publishers": {"A": idA["key_id"][:12], "B": idB["key_id"][:12]},
           "customer_ledger": before, "second_operator_ledger": after,
           "customer_app": {k: appC.get(k) for k in ("version", "generation", "status")},
           "second_operator_app": {k: appC2.get(k) for k in ("version", "generation", "status")}}
(X / "STEPS.json").write_text(json.dumps({"summary": summary, "steps": steps}, indent=1))
print(json.dumps(summary, indent=1))
