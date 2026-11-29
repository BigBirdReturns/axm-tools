#!/usr/bin/env python3
"""Independent failure controls for the bounded civilian catalogue transfer.

Root's run_case.py owns the accepted database and orchestration. These controls
construct private test variants, exercise the actual import/receiving APIs and
PostgreSQL permissions, and compare complete receiving state independently.
Temporary import schemas have unique names; SQL privilege/constraint probes
always roll back. No original source file or accepted record is edited.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

import transfer


def _canonical(value):
    # Independent JSON comparison: true, 1, 1.0, null, absence and array order
    # remain distinct. Do not use the transfer implementation's equality helper.
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      allow_nan=False, separators=(",", ":"))


def _bytes(value):
    return (_canonical(value) + "\n").encode("utf-8")


def _hash(value):
    return hashlib.sha256(value).hexdigest()


def _save(path, value):
    path.write_bytes(_bytes(value))


def _identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError("invalid qualification SQL identifier")
    return '"' + value + '"'


def _literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def _schema(pg):
    return pg.get("schema", "schism_transfer")


def _sql(pg, statement, *, check=True):
    env = dict(os.environ)
    for name in ("PGHOST", "PGHOSTADDR", "PGPORT", "PGDATABASE", "PGUSER",
                 "PGPASSWORD", "PGPASSFILE", "PGSERVICE", "PGSERVICEFILE",
                 "PGOPTIONS", "PGAPPNAME"):
        env.pop(name, None)
    env.update(PGPASSWORD=pg["password"], PGCONNECT_TIMEOUT="5",
               PGCLIENTENCODING="UTF8", PGAPPNAME="catalog-transfer-controls")
    args = [pg["psql"], "-X", "--no-psqlrc", "--no-password", "-q", "-A", "-t",
            "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose",
            "-h", pg["host"], "-p", str(pg["port"]),
            "-U", pg["user"], "-d", pg["dbname"]]
    result = subprocess.run(args, input="SET standard_conforming_strings=on;\n" + statement,
                            text=True, capture_output=True, env=env, timeout=60)
    if check and result.returncode:
        state = re.search(r"ERROR:\s+([0-9A-Z]{5}):", result.stderr)
        raise RuntimeError("qualification SQL failed" +
                           (" with SQLSTATE " + state.group(1) if state else ""))
    return result


def _snapshot(pg):
    """Read native rows without transfer's table list, serializer or equality."""
    schema = _schema(pg)
    inventory = _sql(pg, "SELECT COALESCE(json_agg(tablename ORDER BY tablename),"
                     "'[]'::json) FROM pg_catalog.pg_tables WHERE schemaname="
                     + _literal(schema) + " AND left(tablename,3)='ct_';")
    names = json.loads(inventory.stdout)
    if not names:
        raise ValueError("accepted catalogue schema has no transfer tables")
    parts = []
    for name in names:
        table = _identifier(schema) + "." + _identifier(name)
        parts.append("SELECT " + _literal(name) + " AS table_name,"
                     "COALESCE(json_agg(to_jsonb(r) ORDER BY to_jsonb(r)::text),"
                     "'[]'::json) AS rows FROM " + table + " AS r")
    native = _sql(pg, "SELECT json_object_agg(table_name,rows) FROM ("
                  + " UNION ALL ".join(parts) + ") AS all_tables;")
    return {
        "native_tables": json.loads(native.stdout),
        "catalogue": transfer.catalog_postgres(pg),
        "queries": transfer.query_postgres(pg),
    }


def _state_hash(state):
    return _hash(_canonical(state).encode("utf-8"))


def _exists(pg, name):
    result = _sql(pg, "SELECT EXISTS(SELECT 1 FROM pg_catalog.pg_namespace "
                  "WHERE nspname=" + _literal(name) + ");")
    return result.stdout.strip() == "t"


def _drop_probe(pg, name):
    if not name.startswith("ct_qualification_"):
        raise ValueError("refusing cleanup outside qualification schema")
    _sql(pg, "DROP SCHEMA " + _identifier(name) + " CASCADE;")


def _error_record(path, exc, configs):
    message = str(exc)
    for pg in configs:
        if pg.get("password"):
            message = message.replace(pg["password"], "[redacted]")
    path.write_text(type(exc).__name__ + ": " + message + "\n", encoding="utf-8")
    return {"exception": type(exc).__name__, "refusal_sha256": _hash(message.encode("utf-8"))}


def _record(results, output, name, passed, detail):
    results.append({"name": name, "passed": bool(passed), "detail": detail})
    _save(output / "CONTROLS.json", {
        "schema": "schism.catalog-transfer-controls/1",
        "test_data": True,
        "checks": results,
        "passed": all(row["passed"] for row in results),
    })
    return bool(passed)


def _new_output(output_dir):
    output = Path(output_dir).resolve()
    source_root = Path(__file__).resolve().parent
    if output == source_root or source_root in output.parents:
        raise ValueError("qualification output must remain outside the source kit")
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    return output


def _reseal(manifest, snapshot):
    payload = _bytes(snapshot)
    manifest["snapshot"]["sha256"] = _hash(payload)
    manifest["snapshot"]["bytes"] = len(payload)
    tables = snapshot["tables"]
    manifest["table_counts"] = {name: len(rows) for name, rows in tables.items()}
    manifest["source_identities"] = [
        {"id": row[0], "sha256": row[3], "bytes": row[4]}
        for row in sorted(tables["ct_sources"], key=lambda row: row[0])]
    return payload


def _document(tables, kind=None):
    return next(row for row in tables["ct_documents"]
                if kind is None or row[1] == kind)


def _mutate(kind, snapshot):
    """Forge one explicit defect without using normalization/validation helpers."""
    tables = snapshot["tables"]
    if kind == "missing-raw-bytes":
        tables["ct_sources"][0][6] = ""
    elif kind == "changed-raw-bytes":
        row = tables["ct_sources"][0]
        # Whitespace keeps JSON meaning unchanged, while changing byte identity.
        row[6] = base64.b64encode(base64.b64decode(row[6]) + b"\n").decode("ascii")
    elif kind == "duplicate-source":
        tables["ct_sources"].append(copy.deepcopy(tables["ct_sources"][0]))
    elif kind == "duplicate-entity":
        row = next(row for row in tables["ct_entities"] if row[0] != "sources")
        tables["ct_entities"].append(copy.deepcopy(row))
    elif kind == "dangling-reference":
        row = next(row for row in tables["ct_entities"] if row[0] != "sources")
        record = json.loads(row[3])
        missing = "qualification-absent-source"
        if missing in {source[0] for source in tables["ct_sources"]}:
            raise ValueError("negative-control source identity already exists")
        record.setdefault("source_refs", []).append(missing)
        row[3] = _canonical(record)
        ordinal = 1 + max((ref[2] for ref in tables["ct_references"]
                           if ref[0] == row[0] and ref[1] == row[1]), default=-1)
        tables["ct_references"].append([row[0], row[1], ordinal, "source_refs", missing])
    elif kind == "altered-source-projection":
        row = tables["ct_claims"][0]
        record = json.loads(row[7])
        record["name"] = row[2] + " [negative-control projection]"
        row[2], row[7] = record["name"], _canonical(record)
    elif kind == "boolean-for-integer-one":
        row = next(row for row in tables["ct_sources"] if type(row[1]) is int and row[1] == 1)
        row[1] = True
    elif kind == "absent-to-null":
        row = _document(tables)
        document = json.loads(row[3])
        field = "__qualification_absent_key__"
        if field in document:
            raise ValueError("negative-control absent key already exists")
        document[field] = None
        row[3] = _canonical(document)
    elif kind == "array-order":
        row = _document(tables, "continuation_replay")
        document = json.loads(row[3])
        times = document["frame_times_s"]
        if len(times) < 2 or _canonical(times[0]) == _canonical(times[1]):
            raise ValueError("retained replay has no distinct adjacent sample times")
        times[0], times[1] = times[1], times[0]
        row[3] = _canonical(document)
    elif kind == "changed-unit":
        row = tables["ct_experiments"][0]
        if row[5] != "m":
            raise ValueError("retained position unit is not metres")
        row[5] = "cm"
    else:
        raise ValueError("unknown negative control")


def _import_control(manifest_path, owner, reader, output, slug, *,
                    expect_refusal, expected_pin=None):
    before = _snapshot(reader)
    before_hash = _state_hash(before)
    schema = "ct_qualification_" + secrets.token_hex(12)
    probe = dict(owner, schema=schema)
    if _exists(owner, schema):
        raise ValueError("fresh qualification schema already exists")
    failure, imported, committed, equivalent, cleanup = None, None, False, False, True
    try:
        try:
            imported = transfer.import_postgres(manifest_path, probe,
                                                 expected_manifest_sha256=expected_pin)
        except Exception as exc:
            failure = exc
        committed = _exists(owner, schema)
        if failure is None and committed:
            equivalent = _canonical(_snapshot(probe)) == _canonical(before)
    finally:
        if _exists(owner, schema):
            try:
                _drop_probe(owner, schema)
            except Exception:
                cleanup = False
    after = _snapshot(reader)
    unchanged = _canonical(before) == _canonical(after)
    detail = {
        "test_data": True,
        "snapshot_before_sha256": before_hash,
        "snapshot_after_sha256": _state_hash(after),
        "accepted_state_unchanged": unchanged,
        "probe_schema_committed": committed,
        "probe_schema_removed": cleanup and not _exists(owner, schema),
    }
    if failure is not None:
        detail.update(_error_record(output / (slug + ".refusal.txt"), failure, (owner, reader)))
    if not unchanged:
        _save(output / (slug + ".changed-state.json"), after)
    if expect_refusal:
        passed = isinstance(failure, transfer.TransferError) and not committed
    else:
        passed = failure is None and imported is not None and imported.get("passed") is True and equivalent
        detail["independent_import_state_equal"] = equivalent
    return passed and unchanged and detail["probe_schema_removed"], detail


def _sql_control(pg, reader, output, slug, statements, expected_state=None):
    before = _snapshot(reader)
    result = _sql(pg, "BEGIN; SET LOCAL statement_timeout='10s';\n"
                  + statements + "\nROLLBACK;", check=False)
    state = re.search(r"ERROR:\s+([0-9A-Z]{5}):", result.stderr)
    observed_state = state.group(1) if state else None
    after = _snapshot(reader)
    unchanged = _canonical(before) == _canonical(after)
    refused = (result.returncode != 0 and observed_state == expected_state) if expected_state else result.returncode == 0
    if result.stderr:
        text = result.stderr.replace(pg["password"], "[redacted]")
        (output / (slug + ".sql.txt")).write_text(text, encoding="utf-8")
    detail = {
        "test_data": True, "transaction": "rolled back explicitly or on session error",
        "expected_sqlstate": expected_state, "observed_sqlstate": observed_state,
        "snapshot_before_sha256": _state_hash(before),
        "snapshot_after_sha256": _state_hash(after),
        "accepted_state_unchanged": unchanged,
    }
    if not unchanged:
        _save(output / (slug + ".changed-state.json"), after)
    return refused and unchanged, detail


def run_controls(manifest_path, owner_pg, reader_pg, writer_pg, output_dir):
    """Return actual import, role and constraint checks over the accepted store."""
    output = _new_output(output_dir)
    original = Path(manifest_path).resolve()
    raw_manifest = original.read_bytes()
    pin = _hash(raw_manifest)
    manifest = json.loads(raw_manifest)
    snapshot_path = original.parent / manifest["snapshot"]["path"]
    raw_snapshot = snapshot_path.read_bytes()
    snapshot = json.loads(raw_snapshot)
    results = []
    _save(output / "ACCEPTED-STATE.json", _snapshot(reader_pg))

    passed, detail = _import_control(original, owner_pg, reader_pg, output,
                                     "valid-sibling-import", expect_refusal=False,
                                     expected_pin=pin)
    if not _record(results, output, "Unmodified pinned exchange imports into a fresh sibling schema", passed, detail):
        return results

    cases = [
        ("manifest-pin", "Changed manifest fails the separately retained identity pin"),
        ("snapshot-pin", "Changed snapshot bytes fail the declared snapshot identity"),
        ("missing-raw-bytes", "Missing retained source bytes are refused"),
        ("changed-raw-bytes", "Changed retained source bytes are refused"),
        ("duplicate-source", "Duplicate source identity is refused"),
        ("duplicate-entity", "Duplicate catalogue entity identity is refused"),
        ("dangling-reference", "Unresolved source relationship is refused"),
        ("altered-source-projection", "Altered source-derived documentary projection is refused"),
        ("boolean-for-integer-one", "Boolean true cannot replace integer ordinal one"),
        ("absent-to-null", "Null cannot replace an absent source-document key"),
        ("array-order", "Reordered retained source-document array is refused"),
        ("changed-unit", "Changed measurement unit projection is refused"),
    ]
    for slug, name in cases:
        case = output / slug
        case.mkdir(mode=0o700)
        mutated_manifest = copy.deepcopy(manifest)
        mutated_snapshot = copy.deepcopy(snapshot)
        expected_pin = None
        if slug == "manifest-pin":
            mutated_manifest["scope"] += " [negative-control mutation]"
            payload = raw_snapshot
            expected_pin = pin
        elif slug == "snapshot-pin":
            payload = raw_snapshot + b"\n"
        else:
            _mutate(slug, mutated_snapshot)
            payload = _reseal(mutated_manifest, mutated_snapshot)
        # Use the declared portable snapshot name in the isolated test copy.
        target = case / mutated_manifest["snapshot"]["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        candidate = case / "manifest.json"
        candidate.write_bytes(_bytes(mutated_manifest))
        _save(case / "TEST-DATA.json", {
            "test_data": True, "case": slug, "source_manifest_sha256": pin,
            "scope": "Intentionally forged qualification input; never source evidence.",
            "outer_snapshot_identity_resealed": slug not in ("manifest-pin", "snapshot-pin"),
        })
        passed, detail = _import_control(candidate, owner_pg, reader_pg, output, slug,
                                         expect_refusal=True, expected_pin=expected_pin)
        detail["outer_snapshot_identity_resealed"] = slug not in ("manifest-pin", "snapshot-pin")
        if not _record(results, output, name, passed, detail):
            return results

    qualified = _identifier(_schema(owner_pg)) + "."
    source_table = qualified + '"ct_sources"'
    entity_table = qualified + '"ct_entities"'
    receiving_table = qualified + '"ct_rescoring"'
    links_table = qualified + '"ct_rescoring_sources"'
    first_source = snapshot["tables"]["ct_sources"][0][0]
    marker = "qualification-" + secrets.token_hex(10)
    document = _canonical({"test_data": True, "qualification_id": marker})
    insert = ("INSERT INTO " + receiving_table
              + "(id,created_at,actor,record_json,sha256) VALUES("
              + ",".join(_literal(value) for value in
                         (marker, "2000-01-01T00:00:00Z", "qualification-test",
                          document, _hash(document.encode("utf-8")))) + ");")
    link = ("INSERT INTO " + links_table + "(rescoring_id,source_id) VALUES("
            + _literal(marker) + "," + _literal(first_source) + ");")
    source_update = ("UPDATE " + source_table + " SET metadata_json=metadata_json WHERE id="
                     + _literal(first_source) + ";")
    probes = [
        ("reader-insert", "Reader role cannot insert receiving analysis", reader_pg, insert, "42501"),
        ("reader-update", "Reader role cannot update a retained source", reader_pg, source_update, "42501"),
        ("writer-base-insert", "Writer role cannot insert retained base sources", writer_pg,
         "INSERT INTO " + source_table + " SELECT * FROM " + source_table + " LIMIT 1;", "42501"),
        ("writer-base-update", "Writer role cannot update a retained source", writer_pg, source_update, "42501"),
        ("writer-base-delete", "Writer role cannot delete a retained source", writer_pg,
         "DELETE FROM " + source_table + " WHERE id=" + _literal(first_source) + ";", "42501"),
        ("writer-append", "Writer role may append receiving SQL records and source links", writer_pg, insert + link, None),
        ("writer-analysis-update", "Writer role cannot rewrite its appended analysis", writer_pg,
         insert + "UPDATE " + receiving_table + " SET actor=actor WHERE id=" + _literal(marker) + ";", "42501"),
        ("writer-analysis-delete", "Writer role cannot delete its appended analysis", writer_pg,
         insert + "DELETE FROM " + receiving_table + " WHERE id=" + _literal(marker) + ";", "42501"),
        ("source-unique", "PostgreSQL rejects duplicate source identity", owner_pg,
         "INSERT INTO " + source_table + " SELECT id,(SELECT MAX(ordinal)+1 FROM " + source_table
         + "),path||" + _literal("." + marker) + ",sha256,byte_count,metadata_json,payload_base64 FROM "
         + source_table + " ORDER BY ordinal LIMIT 1;", "23505"),
        ("entity-unique", "PostgreSQL rejects duplicate entity identity", owner_pg,
         "INSERT INTO " + entity_table + " SELECT section,entity_id,(SELECT MAX(ordinal)+1 FROM "
         + entity_table + "),record_json FROM " + entity_table + " ORDER BY section,ordinal LIMIT 1;", "23505"),
        ("receiving-unique", "PostgreSQL rejects duplicate receiving analysis identity", writer_pg,
         insert + insert, "23505"),
        ("source-foreign-key", "PostgreSQL rejects an unresolved receiving source link", writer_pg,
         insert + "INSERT INTO " + links_table + "(rescoring_id,source_id) VALUES("
         + _literal(marker) + "," + _literal(marker + "-absent-source") + ");", "23503"),
    ]
    for slug, name, pg, statements, expected in probes:
        passed, detail = _sql_control(pg, reader_pg, output, slug, statements, expected)
        if not _record(results, output, name, passed, detail):
            return results
    return results


def run_continuation_controls(origin_url, writer_pg, reader_pg, output_dir):
    """Reject real identity collisions after one legitimate receiving append."""
    output = _new_output(output_dir)
    baseline = _snapshot(reader_pg)
    _save(output / "ACCEPTED-STATE.json", baseline)
    campaigns = baseline["catalogue"]["campaigns"]
    receiving = [row["id"] for row in campaigns if row.get("record_class") == "rescoring"]
    predecessor = [row["id"] for row in campaigns if row.get("record_class") != "rescoring"]
    if not receiving or not predecessor:
        raise ValueError("postwork controls require real receiving and predecessor campaigns")
    _sql(writer_pg, "SELECT 1;")  # Exclude a dead login from apparent API refusals.
    prior = ("public-native-continuation-030" if "public-native-continuation-030" in predecessor
             else sorted(predecessor)[0])
    cases = [
        ("existing-analysis", "Receiving analysis identity cannot be reused", sorted(receiving)[0]),
        ("predecessor-campaign", "Receiving analysis cannot reuse a predecessor campaign identity", prior),
    ]
    results = []
    for slug, name, identity in cases:
        before = _snapshot(reader_pg)
        failure = None
        try:
            transfer.rescore_postgres(writer_pg, origin_url, analysis_id=identity)
        except Exception as exc:
            failure = exc
        after = _snapshot(reader_pg)
        unchanged = _canonical(before) == _canonical(after)
        detail = {
            "test_data": True, "attempted_analysis_id": identity,
            "snapshot_before_sha256": _state_hash(before),
            "snapshot_after_sha256": _state_hash(after),
            "accepted_state_unchanged": unchanged,
        }
        if failure is not None:
            detail.update(_error_record(output / (slug + ".refusal.txt"), failure,
                                        (writer_pg, reader_pg)))
        if not unchanged:
            _save(output / (slug + ".changed-state.json"), after)
        passed = isinstance(failure, transfer.TransferError) and unchanged
        if not _record(results, output, name, passed, detail):
            return results
    return results
