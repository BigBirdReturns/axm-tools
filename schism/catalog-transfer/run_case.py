#!/usr/bin/env python3
"""Run the isolated, civilian SQLite to PostgreSQL research-data exit case.

Requires Python 3.11+ and local PostgreSQL server/client binaries. No packages
are installed, no existing cluster is selected, and all owned services stop
when the run ends. Pass --browser for the retained Chromium user-path check.
"""
from __future__ import annotations
import argparse
import copy
import errno
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
import transfer

ROOT = Path(__file__).resolve().parent

def timestamp():
    return datetime.now(timezone.utc).isoformat()

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")

def canonical(value):
    # Explicit JSON encoding distinguishes true, 1, 1.0, null, absent and order.
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))

def digest_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def runtime_identity():
    names = ["transfer.py", "run_case.py", "qualify_controls.py", "reader_server.py",
             "check_browser.cjs", "build_fixture.py"]
    paths = [ROOT / name for name in names]
    paths += [p for p in (ROOT / "reader").rglob("*") if p.is_file()
              and "__pycache__" not in p.parts and p.suffix != ".pyc"]
    return [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
             "sha256": digest_file(p)} for p in sorted(paths)]

def command(args, *, env=None, cwd=None, timeout=60, check=True, input_text=None):
    result = subprocess.run([str(a) for a in args], cwd=cwd, env=env, input=input_text,
                            text=True, capture_output=True, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"{Path(args[0]).name} exited {result.returncode}: {result.stderr[-3000:]}")
    return result

def pg_environment(pg):
    env = dict(os.environ)
    for key in ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD", "PGSERVICE", "PGSERVICEFILE"):
        env.pop(key, None)
    env.update(PGPASSWORD=pg["password"], PGCONNECT_TIMEOUT="5", PGCLIENTENCODING="UTF8")
    return env

def pg_sql(pg, sql, *, check=True):
    argv = [pg["psql"], "-X", "--no-psqlrc", "--no-password", "-v", "ON_ERROR_STOP=1",
            "-A", "-t", "-h", pg["host"], "-p", pg["port"], "-U", pg["user"], "-d", pg["dbname"]]
    return command(argv, input_text=sql, env=pg_environment(pg), check=check)

def request(url, *, method="GET", headers=None):
    with urlopen(Request(url, method=method, headers=headers or {}), timeout=15) as response:
        return response.status, dict(response.headers), response.read()

def wait_reader(proc, ready):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Reader exited {proc.returncode}")
        if ready.exists():
            info = json.loads(ready.read_text())
            request(info["url"] + "health")
            return info
        time.sleep(0.05)
    raise RuntimeError("Reader startup deadline")

def stop_process(proc):
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)

def origin_refused(url):
    try:
        request(url + "api/catalog")
    except HTTPError:
        return False
    except URLError as exc:
        return isinstance(exc.reason, ConnectionRefusedError) or getattr(exc.reason, "errno", None) == errno.ECONNREFUSED
    except OSError as exc:
        return exc.errno == errno.ECONNREFUSED
    return False

def locate_pg_bin(value):
    if value:
        candidates = [Path(value)]
    else:
        found = shutil.which("pg_config")
        candidates = []
        if found:
            candidate = command([found, "--bindir"], check=False)
            if candidate.returncode == 0:
                candidates.append(Path(candidate.stdout.strip()))
        candidates += sorted(Path("/usr/lib/postgresql").glob("*/bin"), reverse=True)
    for candidate in candidates:
        if all((candidate / name).is_file() for name in ("initdb", "pg_ctl", "psql", "pg_dump", "pg_restore")):
            return candidate.resolve()
    raise ValueError("Pass --pg-bin pointing to local PostgreSQL server/client binaries.")

def oracle(fixture):
    """Independent computation from original retained files, without transfer tables."""
    docs = {d["source_id"]: d["document"] for d in fixture["documents"]}
    replay = next(x for x in docs.values() if isinstance(x, dict) and x.get("schema") == "schism.inert-continuation-replay/1")
    scene = next(x for x in docs.values() if isinstance(x, dict) and x.get("schema") == "schism.inert-continuation-scene/1"
                 and any(p["max_m"][2] == 0.18 for p in x.get("platforms", [])))
    times = replay["frame_times_s"]
    scene_balls = {b["id"]: b for b in scene["balls"]}
    rows = []
    for ball in sorted(replay["balls"], key=lambda b: b["id"]):
        xyz = ball["traj"]
        final = xyz[-1]
        support = max([scene["floor_z_m"]] + [p["max_m"][2] for p in scene["platforms"]
                      if p["min_m"][0] <= final[0] <= p["max_m"][0]
                      and p["min_m"][1] <= final[1] <= p["max_m"][1]])
        radius = scene_balls[ball["id"]]["r_m"]
        rows.append({"object_id": ball["id"], "sample_count": len(xyz),
                     "first_time_s": times[0], "last_time_s": times[-1],
                     "min_height_m": min(p[2] for p in xyz), "max_height_m": max(p[2] for p in xyz),
                     "final_height_m": float(final[2]), "radius_m": float(radius), "support_height_m": float(support),
                     "final_residual_m": final[2] - (support + radius)})
    return rows

def same_queries(actual, expected):
    if isinstance(expected, dict):
        return isinstance(actual, dict) and actual.keys() == expected.keys() and all(same_queries(actual[k], expected[k]) for k in expected)
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(same_queries(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, float):
        return isinstance(actual, (int, float)) and not isinstance(actual, bool) and math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12)
    return type(actual) is type(expected) and actual == expected

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new private local directory outside this source kit")
    parser.add_argument("--fixture", type=Path, default=ROOT / "fixture.json")
    parser.add_argument("--pg-bin", type=Path)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--external-browser", action="store_true", help="Write BROWSER-REQUEST.json and wait for its command in a separate execution group")
    parser.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium"))
    parser.add_argument("--node", default=shutil.which("node"))
    args = parser.parse_args()
    if args.external_browser and not args.browser:
        parser.error("--external-browser requires --browser")
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Keep run state outside the published source kit.")
    output.mkdir(parents=True, exist_ok=False)
    output.chmod(0o700)
    pg_bin = locate_pg_bin(args.pg_bin)
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))
    receipt = {"schema": "schism.research-data-exit-qualification/1", "started_at": timestamp(),
               "fixture_sha256": digest_file(args.fixture), "runtime_source": runtime_identity(),
               "browser_execution": "separate execution group" if args.external_browser else "same execution group",
               "evidence_tier": "in-house execution",
               "boundary": "Existing public research metadata and retained inert-object trajectory samples; SQLite to PostgreSQL on one Linux host.",
               "checks": [], "transitions": [], "limitations": [
                   "One organisation controls every role on one host.",
                   "No vendor product, military data interface, physical device or fresh dynamics is exercised.",
                   "Original source reports remain reports; local import does not verify their outside claims.",
                   "This fixture declares a bounded source inventory, not full native catalogue or experimental dependency closure.",
                   "Local database roles do not establish preserved cross-provider ACLs or protection from the database owner.",
                   "Finite data and failure cases do not establish production scale, concurrent migration or economic impact."]}
    children, logs = [], []
    cluster_started = False
    socket_dir = Path(tempfile.mkdtemp(prefix="research-exit-"))
    socket_dir.chmod(0o700)
    cluster = output / "pg-data"
    passwords = {user: secrets.token_urlsafe(30) for user in ("catalog_owner", "catalog_reader", "catalog_writer")}
    pwfile = output / "owner-password"
    pwfile.write_text(passwords["catalog_owner"] + "\n")
    pwfile.chmod(0o600)
    owner = {"host": str(socket_dir), "port": 55439, "dbname": "research_exit", "user": "catalog_owner",
             "password": passwords["catalog_owner"], "psql": str(pg_bin / "psql"), "pg_bin": str(pg_bin)}
    reader = dict(owner, user="catalog_reader", password=passwords["catalog_reader"])
    writer = dict(owner, user="catalog_writer", password=passwords["catalog_writer"])
    reader_config = output / "reader-config.json"
    write_json(reader_config, reader)
    reader_config.chmod(0o600)
    sqlite_path = output / "origin.sqlite"
    origin_proc = None

    def check(name, passed, detail=None):
        row = {"name": name, "passed": bool(passed)}
        if detail is not None:
            row["detail"] = detail
        receipt["checks"].append(row)
        write_json(output / "QUALIFICATION.json", receipt)
        if not passed:
            raise AssertionError(name)

    def transition(name, detail=None):
        receipt["transitions"].append({"state": name, "observed_at": timestamp(), "detail": detail})
        write_json(output / "QUALIFICATION.json", receipt)
        print(name, flush=True)

    def start_reader(backend, suffix, pg_config=None):
        ready = output / (suffix + "-ready.json")
        log = open(output / (suffix + "-reader.log"), "w", encoding="utf-8")
        logs.append(log)
        argv = [sys.executable, ROOT / "reader_server.py", "--backend", backend, "--ready", ready]
        argv += ["--sqlite", sqlite_path] if backend == "sqlite" else ["--pg-config", pg_config]
        proc = subprocess.Popen([str(v) for v in argv], stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
        children.append(proc)
        return proc, wait_reader(proc, ready)

    try:
        receipt["engines"] = {"sqlite": sqlite3.sqlite_version,
                              "postgresql": command([pg_bin / "postgres", "--version"]).stdout.strip(),
                              "python": sys.version.split()[0]}
        build = transfer.build_sqlite(args.fixture, sqlite_path)
        receipt["source_build"] = build
        source_catalog = transfer.catalog_sqlite(sqlite_path)
        check("SQLite reconstructs complete typed catalogue", canonical(source_catalog) == canonical(fixture["catalog"]))
        source_queries = transfer.query_sqlite(sqlite_path)
        expected = oracle(fixture)
        write_json(output / "INDEPENDENT-ORACLE.json", expected)
        check("SQLite native trajectory query agrees with independent original-file oracle",
              same_queries(source_queries["trajectory_summary"], expected), {"objects": len(expected), "samples": sum(r["sample_count"] for r in expected)})
        origin_proc, source_ready = start_reader("sqlite", "origin")
        origin_url = source_ready["url"]
        status, headers, body = request(origin_url + "api/catalog")
        check("Original reader consumes the SQLite source", status == 200 and headers.get("X-Research-Store") == "sqlite"
              and canonical(json.loads(body)) == canonical(source_catalog))
        transition("source_query_and_reader_accepted")

        bundle_dir = output / "exchange"
        manifest_path = Path(transfer.export_sqlite(sqlite_path, bundle_dir))
        receipt["exchange"] = {"manifest_sha256": digest_file(manifest_path),
                               "files": len([p for p in bundle_dir.rglob("*") if p.is_file()])}
        transition("exchange_exported")

        command([pg_bin / "initdb", "-D", cluster, "-U", owner["user"], "--pwfile", pwfile,
                 "--auth-local=scram-sha-256", "--auth-host=reject", "--encoding=UTF8", "--no-locale"])
        command([pg_bin / "pg_ctl", "-D", cluster, "-l", output / "postgres.log", "-w", "start",
                 "-o", f"-k {socket_dir} -p {owner['port']} -c listen_addresses='' -c max_connections=12 -c shared_buffers=16MB"])
        cluster_started = True
        admin = dict(owner, dbname="postgres")
        pg_sql(admin, "CREATE DATABASE research_exit;")
        pg_sql(owner, "CREATE ROLE catalog_reader LOGIN PASSWORD '" + passwords["catalog_reader"] + "';\n"
               + "CREATE ROLE catalog_writer LOGIN PASSWORD '" + passwords["catalog_writer"] + "';\n"
               + "REVOKE CREATE ON SCHEMA public FROM PUBLIC;")
        receipt["import"] = transfer.import_postgres(manifest_path, owner, expected_manifest_sha256=receipt["exchange"]["manifest_sha256"])
        transfer.grant_roles(owner, reader="catalog_reader", writer="catalog_writer")
        before = transfer.query_postgres(reader)
        check("Independent PostgreSQL native queries preserve the source results", same_queries(before, source_queries))
        check("PostgreSQL reconstructs complete typed catalogue",
              canonical(transfer.catalog_postgres(reader)) == canonical(source_catalog))
        check("PostgreSQL trajectory join agrees with independent original-file oracle",
              same_queries(before["trajectory_summary"], expected))
        check("Wrong database credential is refused",
              pg_sql(dict(reader, password="incorrect-" + secrets.token_urlsafe(8)), "SELECT 1;", check=False).returncode != 0)
        check("Reader role cannot create a persistent table in the public schema",
              pg_sql(reader, "CREATE TABLE reader_must_not_write (id integer);", check=False).returncode != 0)
        check("Reader role cannot assume owner authority",
              pg_sql(reader, "SET ROLE catalog_owner;", check=False).returncode != 0)
        transition("receiver_import_and_semantics_accepted")

        # Adversarial input variants are constructed separately from the implementation.
        manifest = json.loads(manifest_path.read_text())
        receipt["exchange_structure"] = sorted(manifest)
        # Additional import controls are in qualify_controls.py. It is independently
        # maintained and executes against the current accepted receiving database.
        from qualify_controls import run_controls
        controls = run_controls(manifest_path, owner, reader, writer, output / "controls")
        for row in controls:
            check(row["name"], row["passed"], row.get("detail"))
        transition("failure_controls_accepted")

        stop_process(origin_proc)
        origin_proc = None
        retained_origin = output / "retained-origin"
        retained_origin.mkdir()
        sqlite_path.rename(retained_origin / "origin.sqlite")
        check("Original reader endpoint refuses connection after shutdown", origin_refused(origin_url))
        check("Original SQLite working path is unavailable", not sqlite_path.exists())
        transition("source_stopped_and_working_store_withdrawn",
                   {"endpoint_refused": True, "original_database_retained": True})

        continued = transfer.rescore_postgres(writer, origin_url)
        receipt["receiving_analysis"] = continued
        from qualify_controls import run_continuation_controls
        for row in run_continuation_controls(origin_url, writer, reader, output / "continuation-controls"):
            check(row["name"], row["passed"], row.get("detail"))
        after_queries = transfer.query_postgres(reader)
        after_catalog = transfer.catalog_postgres(reader)
        check("Receiving-side analysis preserves the original trajectory answers",
              same_queries(after_queries["trajectory_summary"], expected))
        check("Receiving catalogue retains every predecessor entity",
              all(all(any(canonical(row) == canonical(r) for r in after_catalog.get(section, [])) for row in source_catalog.get(section, []))
                  for section in ("sources", "components", "campaigns", "lineage", "gaps", "vendors", "findings", "implementations")))
        new_campaigns = [r for r in after_catalog["campaigns"] if r["id"] not in {x["id"] for x in source_catalog["campaigns"]}]
        check("Receiver stores one new archived-data rescoring campaign",
              len(new_campaigns) == 1 and new_campaigns[0].get("record_class") == "rescoring")
        receipt["new_campaign_id"] = new_campaigns[0]["id"]
        receiver_proc, receiver_ready = start_reader("postgres", "receiver", reader_config)
        receiver_url = receiver_ready["url"]
        status, headers, body = request(receiver_url + "api/catalog")
        check("Fresh receiving reader serves the continued PostgreSQL catalogue",
              status == 200 and headers.get("X-Research-Store") == "postgres"
              and canonical(json.loads(body)) == canonical(after_catalog))
        check("Original endpoint remains unavailable during receiving work", origin_refused(origin_url))
        status, headers, body = request(receiver_url + "api/queries")
        check("Receiving HTTP query endpoint reads the new database state",
              status == 200 and same_queries(json.loads(body), after_queries))
        try:
            request(receiver_url + "api/catalog", method="POST")
            readonly_status = None
        except HTTPError as exc:
            readonly_status = exc.code
        check("Receiving browser surface remains read-only", readonly_status == 405)
        transition("new_analysis_stored_and_displayable_after_source_withdrawal")

        if args.browser:
            if not args.chrome or not args.node:
                raise ValueError("--browser needs local Chrome/Chromium and Node22+")
            browser_out = output / "browser"
            browser_command = [args.node, ROOT / "check_browser.cjs", "--url", receiver_url,
                               "--output", browser_out, "--chrome", args.chrome,
                               "--campaign", new_campaigns[0]["id"]]
            browser_result = browser_out / "BROWSER.json"
            if args.external_browser:
                write_json(output / "BROWSER-REQUEST.json", {
                    "schema": "schism.research-browser-request/1",
                    "argv": [str(v) for v in browser_command],
                    "scope": "Run the same browser qualification in a separate execution group; contains no database credential.",
                    "expected_receipt": str(browser_result)})
                transition("browser_handoff_ready")
                deadline = time.monotonic() + 600
                browser_receipt = None
                while time.monotonic() < deadline:
                    if browser_result.is_file():
                        try:
                            browser_receipt = json.loads(browser_result.read_text())
                            break
                        except json.JSONDecodeError:
                            pass
                    time.sleep(0.2)
                if browser_receipt is None:
                    raise RuntimeError("External browser qualification did not return before the deadline.")
                browser_exit_ok = bool(browser_receipt.get("passed"))
            else:
                process_result = command(browser_command, timeout=240, check=False)
                browser_exit_ok = process_result.returncode == 0
                browser_receipt = json.loads(browser_result.read_text()) if browser_result.is_file() else {
                    "passed": False, "error": process_result.stderr[-2000:] or process_result.stdout[-2000:]}
            receipt["browser"] = browser_receipt
            check("Existing reader user path works with the receiving store", browser_exit_ok and browser_receipt["passed"])
        else:
            receipt["browser"] = {"state": "not_requested"}

        backup = output / "receiver.backup"
        transfer.backup_postgres(owner, backup)
        backup.chmod(0o600)
        pg_sql(admin, "CREATE DATABASE research_restored;")
        restored_owner = dict(owner, dbname="research_restored")
        transfer.restore_postgres(restored_owner, backup)
        transfer.grant_roles(restored_owner, reader="catalog_reader", writer="catalog_writer")
        restored_reader = dict(reader, dbname="research_restored")
        check("Native PostgreSQL backup restores original and new typed catalogue",
              canonical(transfer.catalog_postgres(restored_reader)) == canonical(after_catalog))
        check("Native PostgreSQL backup restores queryable receiving analysis",
              same_queries(transfer.query_postgres(restored_reader), after_queries))
        receipt["backup"] = {"format": "PostgreSQL native custom-format dump", "sha256": digest_file(backup),
                             "restored_to": "fresh database in the isolated receiving cluster",
                             "authority": "Receiver deliberately regrants reader/writer roles after restoring data; original ACLs are not transplanted."}
        transition("receiving_backup_restored")

        receipt["queries"] = after_queries
        receipt["source_inventory"] = [{k: row[k] for k in ("id", "path", "sha256", "bytes", "license") if k in row}
                                       for row in fixture["source_manifest"]]
        write_json(output / "RECEIVING-CATALOG.json", after_catalog)
        write_json(output / "RECEIVING-QUERIES.json", after_queries)
        receipt["passed"] = all(row["passed"] for row in receipt["checks"])
        receipt["state"] = "completed"
    except Exception as exc:
        receipt["passed"] = False
        receipt["state"] = "failed"
        receipt["error"] = str(exc)
        print(str(exc), file=sys.stderr, flush=True)
    finally:
        for proc in children:
            stop_process(proc)
        if cluster_started:
            stopped = command([pg_bin / "pg_ctl", "-D", cluster, "-m", "fast", "-w", "stop"], check=False)
            receipt["owned_cluster_stopped"] = stopped.returncode == 0
            if stopped.returncode:
                receipt["passed"] = False
        for handle in logs:
            handle.close()
        if socket_dir.exists():
            shutil.rmtree(socket_dir)
        # Transient login material is never part of public evidence or the kit.
        for secret in (pwfile, reader_config):
            secret.unlink(missing_ok=True)
        source_unchanged = runtime_identity() == receipt["runtime_source"]
        receipt["checks"].append({"name": "Runtime source bytes remain unchanged throughout qualification",
                                  "passed": source_unchanged})
        receipt["runtime_source_unchanged"] = source_unchanged
        if not source_unchanged:
            receipt["passed"] = False
            receipt["error"] = "Runtime source changed during qualification."
        receipt["completed_at"] = timestamp()
        receipt["owned_reader_processes_stopped"] = all(p.poll() is not None for p in children)
        write_json(output / "QUALIFICATION.json", receipt)
        print(json.dumps({"passed": receipt.get("passed", False), "state": receipt.get("state"),
                          "checks": len(receipt["checks"]), "receipt": str(output / "QUALIFICATION.json")}), flush=True)
    return 0 if receipt.get("passed") else 1

if __name__ == "__main__":
    raise SystemExit(main())
