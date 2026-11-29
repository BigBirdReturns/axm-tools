#!/usr/bin/env python3
"""Bounded, source-bound research data transfer between SQLite and PostgreSQL.

This optional local operator tool uses Python's standard library and PostgreSQL's
installed command-line programs.  It never contacts a vendor or starts a server.
Original source bytes, individually typed records, relationships and native
measurement rows travel together.  A hash establishes received identity; source
truth, source completeness and institutional acceptance remain separate.
"""
from __future__ import annotations

import argparse
import base64
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
from datetime import datetime, timezone
from urllib.parse import urlsplit

FIXTURE_SCHEMA = "schism.catalog-transfer-fixture/1"
TRANSFER_SCHEMA = "schism.catalog-transfer/1"
SNAPSHOT_SCHEMA = "schism.catalog-transfer-tables/1"
SECTIONS = ("sources", "components", "campaigns", "lineage", "gaps",
            "vendors", "findings", "implementations")
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,150}\Z")
MAX_INPUT_BYTES = 64 * 1024 * 1024
PG_BIN = "/usr/lib/postgresql/18/bin"


class TransferError(ValueError):
    """The declared research contract could not be retained."""


def canonical(value):
    """Preserve JSON value types, including 1 versus 1.0 and true versus 1."""
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def typed_equal(left, right):
    return canonical(left) == canonical(right)


def parse_json(payload):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise TransferError("duplicate JSON object key")
            result[key] = value
        return result
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8-sig")
    try:
        result = json.loads(payload, object_pairs_hook=pairs,
                            parse_constant=lambda _: (_ for _ in ()).throw(
                                TransferError("nonfinite JSON number")))
        canonical(result)
        return result
    except (UnicodeError, json.JSONDecodeError, OverflowError) as exc:
        raise TransferError("invalid bounded UTF-8 JSON") from exc


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def read_bytes(path):
    with Path(path).open("rb") as stream:
        payload = stream.read(MAX_INPUT_BYTES + 1)
    if len(payload) > MAX_INPUT_BYTES:
        raise TransferError("input exceeds bounded research transfer size")
    return payload


def read_json(path):
    return parse_json(read_bytes(path))


def pointer(document, address):
    if address == "":
        return document
    if not isinstance(address, str) or not address.startswith("/"):
        raise TransferError("invalid JSON pointer")
    result = document
    for item in address[1:].split("/"):
        item = item.replace("~1", "/").replace("~0", "~")
        if isinstance(result, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", item):
                raise TransferError("invalid array pointer")
            result = result[int(item)]
        else:
            result = result[item]
    return result


def _number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TransferError("invalid finite numeric " + label)
    return value


def _safe_id(value, label="identity"):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise TransferError("invalid " + label)
    return value


def _safe_relative(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise TransferError("invalid portable source path")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise TransferError("source path leaves transfer root")
    target = (root / path).resolve()
    if not target.is_relative_to(root.resolve()):
        raise TransferError("source path leaves transfer root")
    return target


# TEXT stores canonical typed JSON without relying on engine JSON coercions.
# Native query columns below carry the source-linked relational interpretation.
TABLES = {
    "ct_meta": [("key", "TEXT"), ("value_json", "TEXT")],
    "ct_sources": [("id", "TEXT"), ("ordinal", "BIGINT"), ("path", "TEXT"),
                   ("sha256", "TEXT"), ("byte_count", "BIGINT"),
                   ("metadata_json", "TEXT"), ("payload_base64", "TEXT")],
    "ct_documents": [("source_id", "TEXT"), ("kind", "TEXT"),
                     ("record_id", "TEXT"), ("document_json", "TEXT"),
                     ("descriptor_json", "TEXT")],
    "ct_entities": [("section", "TEXT"), ("entity_id", "TEXT"),
                    ("ordinal", "BIGINT"), ("record_json", "TEXT")],
    "ct_references": [("section", "TEXT"), ("entity_id", "TEXT"),
                      ("ordinal", "BIGINT"), ("kind", "TEXT"), ("source_id", "TEXT")],
    "ct_bindings": [("section", "TEXT"), ("entity_id", "TEXT"), ("field", "TEXT"),
                    ("source_id", "TEXT"), ("extracted_field", "TEXT"),
                    ("json_pointer", "TEXT"), ("value_json", "TEXT")],
    "ct_claims": [("vendor_id", "TEXT"), ("source_id", "TEXT"), ("name", "TEXT"),
                  ("claim_class", "TEXT"), ("claim_scope", "TEXT"),
                  ("evidence_class", "TEXT"), ("execution_status", "TEXT"),
                  ("record_json", "TEXT")],
    "ct_citations": [("vendor_id", "TEXT"), ("ordinal", "BIGINT"),
                     ("source_id", "TEXT"), ("dimension", "TEXT"),
                     ("url", "TEXT"), ("record_json", "TEXT")],
    "ct_terms": [("term_id", "TEXT"), ("vendor_id", "TEXT"),
                 ("source_id", "TEXT"), ("ordinal", "BIGINT"),
                 ("applies_to", "TEXT"), ("controls", "TEXT"), ("record_json", "TEXT")],
    "ct_experiments": [("experiment_id", "TEXT"), ("source_id", "TEXT"),
                       ("scene_source_id", "TEXT"), ("replay_source_id", "TEXT"),
                       ("floor_z_m", "DOUBLE PRECISION"),
                       ("position_unit", "TEXT"), ("time_unit", "TEXT"),
                       ("record_json", "TEXT")],
    "ct_scene_objects": [("experiment_id", "TEXT"), ("object_id", "TEXT"),
                         ("ordinal", "BIGINT"), ("radius_m", "DOUBLE PRECISION"),
                         ("start_x_m", "DOUBLE PRECISION"), ("start_y_m", "DOUBLE PRECISION"),
                         ("start_z_m", "DOUBLE PRECISION"), ("record_json", "TEXT")],
    "ct_supports": [("experiment_id", "TEXT"), ("support_id", "TEXT"),
                    ("ordinal", "BIGINT"), ("x_min_m", "DOUBLE PRECISION"),
                    ("y_min_m", "DOUBLE PRECISION"), ("z_min_m", "DOUBLE PRECISION"),
                    ("x_max_m", "DOUBLE PRECISION"), ("y_max_m", "DOUBLE PRECISION"),
                    ("z_max_m", "DOUBLE PRECISION"), ("record_json", "TEXT")],
    "ct_samples": [("experiment_id", "TEXT"), ("object_id", "TEXT"),
                   ("frame_index", "BIGINT"), ("time_s", "DOUBLE PRECISION"),
                   ("x_m", "DOUBLE PRECISION"), ("y_m", "DOUBLE PRECISION"),
                   ("z_m", "DOUBLE PRECISION"), ("values_json", "TEXT")],
    "ct_rescoring": [("id", "TEXT"), ("created_at", "TEXT"), ("actor", "TEXT"),
                     ("record_json", "TEXT"), ("sha256", "TEXT")],
    "ct_rescoring_sources": [("rescoring_id", "TEXT"), ("source_id", "TEXT")],
}
CONSTRAINTS = {
    "ct_meta": ["PRIMARY KEY(key)"],
    "ct_sources": ["PRIMARY KEY(id)", "UNIQUE(ordinal)", "UNIQUE(path)", "CHECK(byte_count >= 0)"],
    "ct_documents": ["PRIMARY KEY(source_id)", "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_entities": ["PRIMARY KEY(section,entity_id)", "UNIQUE(section,ordinal)"],
    "ct_references": ["PRIMARY KEY(section,entity_id,ordinal)",
                      "FOREIGN KEY(section,entity_id) REFERENCES ct_entities(section,entity_id)",
                      "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_bindings": ["PRIMARY KEY(section,entity_id,field)",
                    "FOREIGN KEY(section,entity_id) REFERENCES ct_entities(section,entity_id)",
                    "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_claims": ["PRIMARY KEY(vendor_id)", "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_citations": ["PRIMARY KEY(vendor_id,ordinal)",
                     "FOREIGN KEY(vendor_id) REFERENCES ct_claims(vendor_id)",
                     "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_terms": ["PRIMARY KEY(term_id)", "UNIQUE(vendor_id,ordinal)",
                 "FOREIGN KEY(vendor_id) REFERENCES ct_claims(vendor_id)",
                 "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
    "ct_experiments": ["PRIMARY KEY(experiment_id)",
                       "FOREIGN KEY(source_id) REFERENCES ct_sources(id)",
                       "FOREIGN KEY(scene_source_id) REFERENCES ct_sources(id)",
                       "FOREIGN KEY(replay_source_id) REFERENCES ct_sources(id)"],
    "ct_scene_objects": ["PRIMARY KEY(experiment_id,object_id)", "UNIQUE(experiment_id,ordinal)",
                         "FOREIGN KEY(experiment_id) REFERENCES ct_experiments(experiment_id)",
                         "CHECK(radius_m > 0)"],
    "ct_supports": ["PRIMARY KEY(experiment_id,support_id)", "UNIQUE(experiment_id,ordinal)",
                    "FOREIGN KEY(experiment_id) REFERENCES ct_experiments(experiment_id)",
                    "CHECK(x_min_m <= x_max_m AND y_min_m <= y_max_m AND z_min_m <= z_max_m)"],
    "ct_samples": ["PRIMARY KEY(experiment_id,object_id,frame_index)", "CHECK(frame_index >= 0)",
                   "FOREIGN KEY(experiment_id,object_id) REFERENCES ct_scene_objects(experiment_id,object_id)"],
    "ct_rescoring": ["PRIMARY KEY(id)"],
    "ct_rescoring_sources": ["PRIMARY KEY(rescoring_id,source_id)",
                             "FOREIGN KEY(rescoring_id) REFERENCES ct_rescoring(id)",
                             "FOREIGN KEY(source_id) REFERENCES ct_sources(id)"],
}
BASE_TABLES = tuple(t for t in TABLES if not t.startswith("ct_rescoring"))


def _ddl(engine):
    statements = []
    for table, columns in TABLES.items():
        defs = [name + " " + ("INTEGER" if engine == "sqlite" and kind == "BIGINT" else
                             "REAL" if engine == "sqlite" and kind == "DOUBLE PRECISION" else kind)
                + " NOT NULL" for name, kind in columns]
        statements.append("CREATE TABLE " + table + " (" + ",".join(defs + CONSTRAINTS[table]) + ");")
    return "\n".join(statements)


def _catalog_parts(catalog, documents, tables):
    if not isinstance(catalog, dict) or catalog.get("schema") != "research-index@1":
        raise TransferError("unsupported research catalog")
    source_rows = {s["id"]: s for s in catalog.get("sources", [])}
    if len(source_rows) != len(catalog.get("sources", [])):
        raise TransferError("duplicate catalog source identity")
    if set(source_rows) != set(documents):
        raise TransferError("catalog and transferred source sets differ")
    for sid, source in source_rows.items():
        raw = documents[sid]["raw"]
        if source.get("status") == "verified":
            if source.get("sha256") != digest(raw) or type(source.get("bytes")) is not int or source["bytes"] != len(raw):
                raise TransferError("catalog source byte identity differs")
        extracted = source.get("extracted", {})
        bindings = source.get("extract_bindings", {})
        if set(extracted) != set(bindings):
            raise TransferError("extraction binding set differs")
        for name, address in bindings.items():
            if not typed_equal(pointer(documents[sid]["document"], address), extracted[name]):
                raise TransferError("source extraction differs in value or type")
    for section in SECTIONS:
        rows = catalog.get(section, [])
        if not isinstance(rows, list):
            raise TransferError("catalog section is not an ordered list")
        seen = set()
        for order, record in enumerate(rows):
            if not isinstance(record, dict):
                raise TransferError("catalog entity is not an object")
            key = record.get("id", "row-" + str(order))
            _safe_id(key)
            if key in seen:
                raise TransferError("duplicate catalog entity identity")
            seen.add(key)
            tables["ct_entities"].append([section, key, order, canonical(record)])
            if section == "sources":
                continue
            refs = []
            for field in ("source_refs", "evidence_refs"):
                values = record.get(field, [])
                if not isinstance(values, list):
                    raise TransferError("source references require an ordered list")
                refs.extend((field, ref) for ref in values)
            for field in ("source_ref", "execution_source_ref"):
                if record.get(field):
                    refs.append((field, record[field]))
            for key2 in ("replay", "replay_context"):
                value = record.get(key2)
                if isinstance(value, dict):
                    refs.extend((key2, ref) for ref in value.get("source_refs", []))
            for table in record.get("tables") or []:
                refs.extend(("table", ref) for ref in table.get("source_refs", []))
            for field, binding in sorted(record.get("derived_from", {}).items()):
                sid, name = binding.get("source_ref"), binding.get("field")
                if sid not in source_rows:
                    raise TransferError("unresolved source-derived binding")
                source = source_rows[sid]
                if source.get("status") == "verified":
                    if name not in source.get("extracted", {}) or not typed_equal(record.get(field), source["extracted"][name]):
                        raise TransferError("derived value differs in value or type")
                elif record.get(field) is not None:
                    raise TransferError("unverified source supplied derived data")
                tables["ct_bindings"].append([section, key, field, sid, name,
                                               source.get("extract_bindings", {}).get(name, ""),
                                               canonical(record.get(field))])
                refs.append(("derived:" + field, sid))
            replay = record.get("replay")
            if isinstance(replay, dict) and isinstance(replay.get("units"), dict) and "position" in replay["units"]:
                context = record.get("replay_context", {})
                unit = replay["units"]["position"]
                expected_units = {"x": unit, "y": unit, "z": unit, "t": replay["units"].get("time")}
                if not typed_equal(context.get("units"), expected_units):
                    raise TransferError("replay display units differ from recorded source units")
                axes = context.get("display_axes", ["x", "y"])
                if not isinstance(axes, list) or len(axes) != 2 or len(set(axes)) != 2 or any(a not in ("x", "y", "z") for a in axes):
                    raise TransferError("replay display axes are invalid")
            for index, (kind, sid) in enumerate(refs):
                if not isinstance(sid, str) or sid not in source_rows:
                    raise TransferError("unresolved source relationship")
                tables["ct_references"].append([section, key, index, kind, sid])
    gaps = {g["id"]: g.get("depends_on", []) for g in catalog.get("gaps", [])}
    def visit(key, stack):
        if key in stack or key not in gaps:
            raise TransferError("cyclic or missing research dependency")
        for target in gaps[key]:
            visit(target, stack | {key})
    for key in gaps:
        visit(key, set())


def _normalize(fixture, payloads):
    if fixture.get("schema") != FIXTURE_SCHEMA:
        raise TransferError("unsupported fixture schema")
    tables = {table: [] for table in TABLES}
    envelope = {k: v for k, v in fixture.items() if k not in ("source_manifest", "catalog", "documents")}
    header = {k: v for k, v in fixture["catalog"].items() if k not in SECTIONS}
    tables["ct_meta"] = [["fixture_envelope", canonical(envelope)], ["catalog_header", canonical(header)],
                          ["catalog_sections", canonical([k for k in SECTIONS if k in fixture["catalog"]])]]
    sources = {}
    for order, source in enumerate(fixture["source_manifest"]):
        sid = _safe_id(source["id"], "source identity")
        if sid in sources or sid not in payloads:
            raise TransferError("duplicate or absent source")
        raw = payloads[sid]
        if type(source.get("bytes")) is not int or source["bytes"] != len(raw) or source.get("sha256") != digest(raw):
            raise TransferError("source byte pin differs")
        _safe_relative(Path("/transfer"), source["path"])
        sources[sid] = source
        tables["ct_sources"].append([sid, order, source["path"], source["sha256"], source["bytes"],
                                     canonical(source), base64.b64encode(raw).decode("ascii")])
    documents = {}
    for descriptor in fixture["documents"]:
        sid = descriptor["source_id"]
        if sid in documents or sid not in sources:
            raise TransferError("duplicate or unresolved document")
        document = parse_json(payloads[sid])
        if not typed_equal(document, descriptor["document"]):
            raise TransferError("parsed document differs from original source bytes")
        record_id = descriptor.get("record_id") or document.get("id") or sid
        documents[sid] = {"kind": descriptor["kind"], "document": document, "raw": payloads[sid]}
        tables["ct_documents"].append([sid, descriptor["kind"], str(record_id), canonical(document),
                                       canonical({k: v for k, v in descriptor.items() if k != "document"})])
        if descriptor["kind"] == "documentary_vendor":
            vid = _safe_id(document["id"], "vendor research identity")
            tables["ct_claims"].append([vid, sid, document["name"], document.get("claim_class", ""),
                                        document.get("claim_scope", ""), document.get("public_evidence_class", ""),
                                        document.get("local_execution_status", ""), canonical(document)])
            for n, citation in enumerate(document.get("public_citations", [])):
                tables["ct_citations"].append([vid, n, sid, citation.get("dimension", ""),
                                               citation["url"], canonical(citation)])
            for n, term in enumerate(document.get("terms", [])):
                tables["ct_terms"].append([_safe_id(term["id"]), vid, sid, n,
                                           term.get("applies_to", ""), term.get("controls", ""), canonical(term)])
    if set(documents) != set(sources):
        raise TransferError("every declared source needs one retained parsed document")
    _catalog_parts(fixture["catalog"], documents, tables)
    kinds = {}
    for sid, item in documents.items():
        kinds.setdefault(item["kind"], []).append((sid, item["document"]))
    physics = ("continuation_experiment", "continuation_scene", "continuation_replay")
    if any(kind in kinds for kind in physics):
        if any(len(kinds.get(kind, [])) != 1 for kind in physics):
            raise TransferError("bounded physics transfer requires one identified experiment, scene and replay")
        exp_sid, experiment = kinds[physics[0]][0]
        scene_sid, scene = kinds[physics[1]][0]
        replay_sid, replay = kinds[physics[2]][0]
        eid = _safe_id(experiment["id"], "experiment identity")
        for document in (scene, replay):
            if document.get("units", {}).get("position") != "m" or document.get("units", {}).get("time") != "s":
                raise TransferError("this measured query requires declared metre/second units")
        floor = _number(scene["floor_z_m"], "floor")
        tables["ct_experiments"].append([eid, exp_sid, scene_sid, replay_sid, floor, "m", "s", canonical(experiment)])
        objects = {}
        for n, obj in enumerate(scene["balls"]):
            oid = _safe_id(obj["id"], "object identity")
            if oid in objects or len(obj["start_m"]) != 3:
                raise TransferError("duplicate or malformed scene object")
            radius = _number(obj["r_m"], "radius")
            if radius <= 0:
                raise TransferError("nonpositive sphere radius")
            xyz = [_number(v, "scene position") for v in obj["start_m"]]
            objects[oid] = obj
            tables["ct_scene_objects"].append([eid, oid, n, radius, *xyz, canonical(obj)])
        for n, support in enumerate(scene["platforms"]):
            if len(support["min_m"]) != 3 or len(support["max_m"]) != 3:
                raise TransferError("malformed support bounds")
            low = [_number(v, "support minimum") for v in support["min_m"]]
            high = [_number(v, "support maximum") for v in support["max_m"]]
            if any(a > b for a, b in zip(low, high)):
                raise TransferError("reversed support bounds")
            tables["ct_supports"].append([eid, _safe_id(support["id"]), n, *low, *high, canonical(support)])
        frames = replay["frames"]
        times = replay["frame_times_s"]
        if type(frames) is not int or frames < 1 or len(times) != frames:
            raise TransferError("recorded frame count differs")
        if any(_number(a, "sample time") >= _number(b, "sample time") for a, b in zip(times, times[1:])):
            raise TransferError("sample times do not increase")
        seen = set()
        for ball in replay["balls"]:
            oid = ball["id"]
            if oid not in objects or oid in seen or len(ball["traj"]) != frames:
                raise TransferError("replay object identity or sample count differs")
            if not typed_equal(ball["r"], objects[oid]["r_m"]):
                raise TransferError("replay radius differs from executed scene")
            seen.add(oid)
            for n, position in enumerate(ball["traj"]):
                if not isinstance(position, list) or len(position) != 3:
                    raise TransferError("malformed measured position")
                values = [_number(times[n], "sample time"), *[_number(v, "measured position") for v in position]]
                tables["ct_samples"].append([eid, oid, n, *values, canonical(values)])
        if seen != set(objects):
            raise TransferError("scene/replay object sets differ")
    return _sort_tables(tables)


def _sort_tables(tables):
    # Full rows sort deterministically without relying on database collation.
    return {name: sorted(rows, key=canonical) for name, rows in tables.items()}


def load_fixture(path):
    path = Path(path)
    fixture = read_json(path)
    payloads = {s["id"]: read_bytes(_safe_relative(path.parent, s["path"]))
                for s in fixture["source_manifest"]}
    return _normalize(fixture, payloads)


def _reconstruct(tables):
    meta = {key: parse_json(value) for key, value in tables["ct_meta"]}
    fixture = dict(meta["fixture_envelope"])
    catalog = dict(meta["catalog_header"])
    for section in meta["catalog_sections"]:
        catalog[section] = [parse_json(row[3]) for row in sorted(tables["ct_entities"], key=lambda r: r[2])
                            if row[0] == section]
    fixture["catalog"] = catalog
    fixture["source_manifest"] = []
    payloads = {}
    for row in sorted(tables["ct_sources"], key=lambda r: r[1]):
        fixture["source_manifest"].append(parse_json(row[5]))
        try:
            raw = base64.b64decode(row[6], validate=True)
        except (ValueError, TypeError) as exc:
            raise TransferError("invalid retained source bytes") from exc
        if len(raw) != row[4] or digest(raw) != row[3]:
            raise TransferError("retained source byte identity differs")
        payloads[row[0]] = raw
    fixture["documents"] = []
    for row in tables["ct_documents"]:
        descriptor = parse_json(row[4])
        descriptor["document"] = parse_json(row[3])
        fixture["documents"].append(descriptor)
    return fixture, payloads


def validate_tables(tables, *, allow_rescoring=True):
    if not isinstance(tables, dict) or set(tables) != set(TABLES):
        raise TransferError("transfer table set differs")
    for name, columns in TABLES.items():
        if not isinstance(tables[name], list):
            raise TransferError("table is not an ordered record set")
        for row in tables[name]:
            if not isinstance(row, list) or len(row) != len(columns):
                raise TransferError("table column set differs")
            for value, (_, kind) in zip(row, columns):
                if kind == "TEXT" and not isinstance(value, str):
                    raise TransferError("text column type differs")
                if kind == "BIGINT" and type(value) is not int:
                    raise TransferError("integer column type differs")
                if kind == "DOUBLE PRECISION":
                    _number(value, "database measurement")
        column_names = [c for c, _ in columns]
        for constraint in CONSTRAINTS[name]:
            match = re.fullmatch(r"(?:PRIMARY KEY|UNIQUE)\(([^)]+)\)", constraint)
            if match:
                positions = [column_names.index(c) for c in match.group(1).split(",")]
                keys = [tuple(row[i] for i in positions) for row in tables[name]]
                if len(keys) != len(set(keys)):
                    raise TransferError("duplicate database identity in " + name)
    fixture, payloads = _reconstruct(tables)
    expected = _normalize(fixture, payloads)
    for name in BASE_TABLES:
        if not typed_equal(sorted(tables[name], key=canonical), expected[name]):
            # Stored SQL REAL values naturally represent an integer measurement as
            # floating point; values_json and the original JSON retain its type.
            if any(kind == "DOUBLE PRECISION" for _, kind in TABLES[name]):
                def native_rows(rows):
                    return sorted([[float(v) if kind == "DOUBLE PRECISION" else v
                                    for v, (_, kind) in zip(row, TABLES[name])] for row in rows], key=canonical)
                if typed_equal(native_rows(tables[name]), native_rows(expected[name])):
                    continue
            raise TransferError("normalized " + name + " differs from pinned source semantics")
    if not allow_rescoring and (tables["ct_rescoring"] or tables["ct_rescoring_sources"]):
        raise TransferError("initial handoff cannot invent receiving-side work")
    _validate_rescoring(tables)
    return fixture


def _sqlite(path, *, readonly=False):
    path = Path(path).resolve()
    connection = sqlite3.connect(path.as_uri() + ("?mode=ro" if readonly else ""), uri=True)
    connection.execute("PRAGMA foreign_keys=ON")
    connection.row_factory = sqlite3.Row
    return connection


def _sqlite_tables(connection):
    return _sort_tables({name: [list(row) for row in connection.execute(
        "SELECT " + ",".join(c for c, _ in columns) + " FROM " + name)]
        for name, columns in TABLES.items()})


def build_sqlite(fixture_path, db_path):
    tables = load_fixture(fixture_path)
    validate_tables(tables, allow_rescoring=False)
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _sqlite(path) as db:
        if db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone():
            raise TransferError("source database must be empty")
        db.executescript("BEGIN IMMEDIATE;\n" + _ddl("sqlite"))
        try:
            for name, columns in TABLES.items():
                db.executemany("INSERT INTO " + name + " VALUES (" + ",".join("?" for _ in columns) + ")", tables[name])
            if db.execute("PRAGMA foreign_key_check").fetchall():
                raise TransferError("source database foreign-key failure")
            validate_tables(_sqlite_tables(db))
            db.commit()
        except BaseException:
            db.rollback()
            raise
    return {"engine": "SQLite", "sqlite_version": sqlite3.sqlite_version,
            "fixture_id": _reconstruct(tables)[0]["fixture_id"],
            "table_counts": {key: len(value) for key, value in tables.items()},
            "source_bytes_checked": len(tables["ct_sources"]), "passed": True}


def export_sqlite(db_path, bundle_dir):
    with _sqlite(db_path, readonly=True) as db:
        db.execute("BEGIN")
        tables = _sqlite_tables(db)
        fixture = validate_tables(tables, allow_rescoring=False)
    target = Path(bundle_dir)
    if target.exists() and any(target.iterdir()):
        raise TransferError("export destination must be empty")
    target.mkdir(parents=True, exist_ok=True)
    snapshot = (canonical({"schema": SNAPSHOT_SCHEMA, "tables": tables}) + "\n").encode()
    (target / "tables.json").write_bytes(snapshot)
    manifest = {"schema": TRANSFER_SCHEMA, "fixture_id": fixture["fixture_id"],
                "snapshot": {"path": "tables.json", "sha256": digest(snapshot), "bytes": len(snapshot)},
                "table_counts": {key: len(value) for key, value in tables.items()},
                "source_identities": [{"id": row[0], "sha256": row[3], "bytes": row[4]}
                                      for row in sorted(tables["ct_sources"], key=lambda r: r[0])],
                "scope": "Declared research source set; typed records and native relational projections. Historical observations retain their original scope."}
    manifest_path = target / "manifest.json"
    manifest_path.write_text(canonical(manifest) + "\n", encoding="utf-8")
    return manifest_path


def read_bundle(manifest_path, expected_manifest_sha256=None):
    path = Path(manifest_path)
    raw = read_bytes(path)
    if expected_manifest_sha256 is not None and digest(raw) != expected_manifest_sha256:
        raise TransferError("manifest differs from separately retained source identity")
    manifest = parse_json(raw)
    if manifest.get("schema") != TRANSFER_SCHEMA:
        raise TransferError("unsupported transfer contract")
    descriptor = manifest["snapshot"]
    snapshot = read_bytes(_safe_relative(path.parent, descriptor["path"]))
    if digest(snapshot) != descriptor["sha256"] or len(snapshot) != descriptor["bytes"]:
        raise TransferError("transfer snapshot identity differs")
    document = parse_json(snapshot)
    if document.get("schema") != SNAPSHOT_SCHEMA:
        raise TransferError("unsupported record-table contract")
    tables = document["tables"]
    fixture = validate_tables(tables, allow_rescoring=False)
    if fixture["fixture_id"] != manifest["fixture_id"]:
        raise TransferError("fixture identity differs")
    if not typed_equal(manifest["table_counts"], {key: len(value) for key, value in tables.items()}):
        raise TransferError("declared transfer row count differs")
    sources = [{"id": r[0], "sha256": r[3], "bytes": r[4]} for r in sorted(tables["ct_sources"], key=lambda r: r[0])]
    if not typed_equal(sources, manifest["source_identities"]):
        raise TransferError("declared transfer source set differs")
    return tables, manifest


def _schema(pg):
    value = pg.get("schema", "schism_transfer")
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise TransferError("invalid isolated database schema")
    return value


def _pg_command(pg, program="psql"):
    executable = pg.get(program) or str(Path(pg.get("pg_bin", PG_BIN)) / program)
    arguments = [executable, "--host", str(pg["host"]), "--port", str(pg["port"]),
                 "--username", pg["user"], "--dbname", pg["dbname"]]
    environment = os.environ.copy()
    for key in ("PGPASSWORD", "PGPASSFILE", "PGSERVICE", "PGSERVICEFILE", "PGOPTIONS"):
        environment.pop(key, None)
    if pg.get("password") is not None:
        environment["PGPASSWORD"] = pg["password"]
    environment.update(PGCLIENTENCODING="UTF8", PGCONNECT_TIMEOUT="5", PGAPPNAME="schism-catalog-transfer")
    return arguments, environment


def pg_sql(pg, sql):
    """Execute explicit operator SQL; credentials travel only in child environment."""
    command, environment = _pg_command(pg)
    command += ["-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-f", "-"]
    prefix = 'SET standard_conforming_strings=on; SET search_path TO "' + _schema(pg) + '",pg_catalog;\n'
    result = subprocess.run(command, input=prefix + sql, text=True, encoding="utf-8",
                            capture_output=True, env=environment, timeout=120)
    if result.returncode:
        detail = result.stderr.strip()
        if pg.get("password"):
            detail = detail.replace(pg["password"], "[redacted]")
        raise TransferError("PostgreSQL refused the operation: " + detail[-2400:])
    return result.stdout


def _pg_rows(pg, sql):
    wrapped = "SELECT encode(convert_to(row_to_json(ct_result)::text,'UTF8'),'hex') FROM (" + sql.rstrip(";\n ") + ") ct_result;"
    output = pg_sql(pg, wrapped)
    return [parse_json(bytes.fromhex(line)) for line in output.splitlines() if line.strip()]


def _literal(value):
    if isinstance(value, str):
        # Hex encoding avoids SQL quote, backslash, client-encoding and NUL confusion.
        return "convert_from(decode('" + value.encode("utf-8").hex() + "','hex'),'UTF8')"
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise TransferError("invalid SQL parameter type")
    return repr(value)


def _insert_sql(name, rows):
    if not rows:
        return ""
    return "INSERT INTO " + name + " VALUES\n" + ",\n".join(
        "(" + ",".join(_literal(value) for value in row) + ")" for row in rows) + ";\n"


def _postgres_tables(pg):
    # One connection/statement gives a consistent snapshot across every table.
    parts = []
    for name, columns in TABLES.items():
        fields = ",".join(c for c, _ in columns)
        parts.append("SELECT '" + name + "' AS table_name, row_to_json(r)::text AS row_json FROM (SELECT " + fields + " FROM " + name + ") r")
    rows = _pg_rows(pg, " UNION ALL ".join(parts))
    tables = {name: [] for name in TABLES}
    for record in rows:
        name = record["table_name"]
        row = parse_json(record["row_json"])
        tables[name].append([row[c] for c, _ in TABLES[name]])
    return _sort_tables(tables)


def import_postgres(manifest_path, pg, expected_manifest_sha256=None):
    tables, manifest = read_bundle(manifest_path, expected_manifest_sha256)
    schema = _schema(pg)
    # CREATE without IF NOT EXISTS deliberately refuses replacement or duplicate import.
    sql = 'BEGIN; CREATE SCHEMA "' + schema + '"; SET search_path TO "' + schema + '",pg_catalog;\n'
    sql += _ddl("postgres") + "\n"
    for name in TABLES:
        sql += _insert_sql(name, tables[name])
    sql += "COMMIT;\n"
    pg_sql(pg, sql)
    validate_tables(_postgres_tables(pg), allow_rescoring=False)
    return {"engine": "PostgreSQL", "fixture_id": manifest["fixture_id"],
            "table_counts": manifest["table_counts"], "source_bytes_checked": len(tables["ct_sources"]),
            "manifest_pin_checked": expected_manifest_sha256 is not None, "passed": True}


def grant_roles(pg, reader="catalog_reader", writer="catalog_writer"):
    for role in (reader, writer):
        if not IDENTIFIER.fullmatch(role):
            raise TransferError("invalid database role")
    schema = '"' + _schema(pg) + '"'
    sql = "BEGIN; REVOKE ALL ON SCHEMA " + schema + " FROM PUBLIC;\n"
    sql += "REVOKE ALL ON ALL TABLES IN SCHEMA " + schema + " FROM PUBLIC;\n"
    for role in (reader, writer):
        sql += 'GRANT USAGE ON SCHEMA ' + schema + ' TO "' + role + '";\n'
        sql += 'REVOKE ALL ON ALL TABLES IN SCHEMA ' + schema + ' FROM "' + role + '";\n'
        sql += 'GRANT SELECT ON ALL TABLES IN SCHEMA ' + schema + ' TO "' + role + '";\n'
    sql += 'GRANT INSERT ON ct_rescoring,ct_rescoring_sources TO "' + writer + '"; COMMIT;'
    pg_sql(pg, sql)
    return {"reader": reader, "writer": writer, "history_mutation_granted": False,
            "scope": "Database login roles; owner and operating-system administrators remain trusted."}


TRAJECTORY_SQL = """
WITH last_frames AS (
 SELECT experiment_id,object_id,MAX(frame_index) AS final_index FROM ct_samples GROUP BY experiment_id,object_id
), summary AS (
 SELECT experiment_id,object_id,COUNT(*) AS sample_count,MIN(time_s) AS first_time_s,
        MAX(time_s) AS last_time_s,MIN(z_m) AS min_height_m,MAX(z_m) AS max_height_m
 FROM ct_samples GROUP BY experiment_id,object_id
), geometry AS (
 SELECT a.object_id,a.sample_count,a.first_time_s,a.last_time_s,a.min_height_m,a.max_height_m,
        last.z_m AS final_height_m,o.radius_m,
        COALESCE((SELECT MAX(p.z_max_m) FROM ct_supports p WHERE p.experiment_id=a.experiment_id
                  AND last.x_m >= p.x_min_m AND last.x_m <= p.x_max_m
                  AND last.y_m >= p.y_min_m AND last.y_m <= p.y_max_m
                  AND p.z_max_m >= e.floor_z_m),e.floor_z_m) AS support_height_m
 FROM summary a JOIN last_frames f USING(experiment_id,object_id)
 JOIN ct_samples last ON last.experiment_id=f.experiment_id AND last.object_id=f.object_id AND last.frame_index=f.final_index
 JOIN ct_scene_objects o ON o.experiment_id=a.experiment_id AND o.object_id=a.object_id
 JOIN ct_experiments e ON e.experiment_id=a.experiment_id
)
SELECT object_id,sample_count,first_time_s,last_time_s,min_height_m,max_height_m,final_height_m,
       radius_m,support_height_m,final_height_m-(support_height_m+radius_m) AS final_residual_m
FROM geometry ORDER BY object_id
"""


QUERY_SQL = {
    "sources": "SELECT id,sha256,byte_count FROM ct_sources ORDER BY id",
    "source_claims": """SELECT s.id AS source_id,s.sha256,c.vendor_id,c.name,c.claim_class,c.claim_scope,
        c.evidence_class,c.execution_status,COUNT(k.ordinal) AS citation_count
        FROM ct_sources s JOIN ct_claims c ON c.source_id=s.id
        LEFT JOIN ct_citations k ON k.vendor_id=c.vendor_id
        GROUP BY s.id,s.sha256,c.vendor_id,c.name,c.claim_class,c.claim_scope,c.evidence_class,c.execution_status
        ORDER BY c.vendor_id""",
    "citations": """SELECT c.vendor_id,c.ordinal,c.source_id,c.dimension,c.url,c.record_json
        FROM ct_citations c JOIN ct_claims v ON v.vendor_id=c.vendor_id JOIN ct_sources s ON s.id=c.source_id
        ORDER BY c.vendor_id,c.ordinal""",
    "terms": """SELECT t.term_id,t.vendor_id,t.source_id,t.applies_to,t.controls,t.record_json
        FROM ct_terms t JOIN ct_claims v ON v.vendor_id=t.vendor_id JOIN ct_sources s ON s.id=t.source_id
        ORDER BY t.term_id""",
    "trajectory_summary": TRAJECTORY_SQL,
    "rescoring": "SELECT id,created_at,actor,record_json,sha256 FROM ct_rescoring ORDER BY id",
}


def _query(fetch):
    answer = {}
    for key, sql in QUERY_SQL.items():
        answer[key] = fetch(sql)
        if key == "trajectory_summary":
            answer[key] = _measurement_rows(answer[key])
        for row in answer[key]:
            if "record_json" in row:
                row["record"] = parse_json(row.pop("record_json"))
    counts = fetch(" UNION ALL ".join("SELECT '" + name + "' AS table_name,COUNT(*) AS row_count FROM " + name for name in TABLES))
    answer["counts"] = {row["table_name"]: row["row_count"] for row in counts}
    return answer


def query_sqlite(db_path):
    with _sqlite(db_path, readonly=True) as db:
        db.execute("BEGIN")
        validate_tables(_sqlite_tables(db))
        return _query(lambda sql: [dict(row) for row in db.execute(sql)])


def query_postgres(pg):
    validate_tables(_postgres_tables(pg))
    return _query(lambda sql: _pg_rows(pg, sql))


def _measurement_rows(rows):
    return [{key: float(value) if key not in ("object_id", "sample_count") else value
             for key, value in row.items()} for row in rows]


def _trajectory_oracle(tables):
    """Independent scalar replay of the small archived-data query for admission."""
    experiments = {row[0]: row for row in tables["ct_experiments"]}
    result = []
    for obj in tables["ct_scene_objects"]:
        eid, oid, _, radius = obj[:4]
        samples = sorted((r for r in tables["ct_samples"] if r[0] == eid and r[1] == oid), key=lambda r: r[2])
        if not samples:
            raise TransferError("scene object has no recorded samples")
        final = samples[-1]
        support = max([experiments[eid][4]] + [p[8] for p in tables["ct_supports"]
                      if p[0] == eid and p[3] <= final[4] <= p[6] and p[4] <= final[5] <= p[7]])
        result.append({"object_id": oid, "sample_count": len(samples), "first_time_s": samples[0][3],
                       "last_time_s": final[3], "min_height_m": min(r[6] for r in samples),
                       "max_height_m": max(r[6] for r in samples), "final_height_m": final[6],
                       "radius_m": radius, "support_height_m": support,
                       "final_residual_m": final[6] - (support + radius)})
    return _measurement_rows(sorted(result, key=lambda r: r["object_id"]))


def _same_measurements(actual, expected):
    if not isinstance(actual, list) or len(actual) != len(expected):
        return False
    for row, wanted in zip(actual, expected):
        if not isinstance(row, dict) or set(row) != set(wanted):
            return False
        for key, value in wanted.items():
            other = row[key]
            if key in ("object_id", "sample_count"):
                if type(other) is not type(value) or other != value:
                    return False
            elif isinstance(other, bool) or not isinstance(other, (int, float)) or not math.isclose(other, value, rel_tol=0, abs_tol=1e-12):
                return False
    return True


def _validate_rescoring(tables):
    sources = {row[0]: row[3] for row in tables["ct_sources"]}
    predecessor_campaigns = {row[1] for row in tables["ct_entities"] if row[0] == "campaigns"}
    ids = set()
    expected_links = []
    for rid, created_at, actor, record_json, sha in tables["ct_rescoring"]:
        _safe_id(rid, "receiving analysis identity")
        _safe_id("source-" + rid, "receiving source identity")
        if rid in predecessor_campaigns or "source-" + rid in sources:
            raise TransferError("receiving analysis identity collides with predecessor history")
        if rid in ids:
            raise TransferError("duplicate receiving analysis identity")
        ids.add(rid)
        record = parse_json(record_json)
        if sha != digest(record_json.encode()) or record.get("id") != rid or record.get("created_at") != created_at or record.get("actor") != actor:
            raise TransferError("receiving analysis identity differs")
        if record.get("schema") != "schism.archived-trajectory-rescoring/1" or type(record.get("new_dynamics_steps")) is not int or record["new_dynamics_steps"] != 0:
            raise TransferError("receiving analysis changes evidence class")
        expected_ids = {row[i] for row in tables["ct_experiments"] for i in (1, 2, 3)}
        if {item["source_id"] for item in record["inputs"]} != expected_ids:
            raise TransferError("receiving analysis input source set differs")
        if record.get("query_sha256") != digest(TRAJECTORY_SQL.encode()) or not _same_measurements(record.get("results"), _trajectory_oracle(tables)):
            raise TransferError("receiving analysis differs from recorded data calculation")
        if record.get("position_unit") != "m" or record.get("time_unit") != "s" or record.get("origin_observation", {}).get("observation") != "connection_refused":
            raise TransferError("receiving analysis meaning or withdrawal observation differs")
        for item in record["inputs"]:
            if sources.get(item["source_id"]) != item["sha256"]:
                raise TransferError("receiving analysis source link differs")
            expected_links.append([rid, item["source_id"]])
    if not typed_equal(sorted(expected_links), sorted(tables["ct_rescoring_sources"])):
        raise TransferError("receiving analysis source relationships differ")


def _origin_unavailable(origin_url):
    parsed = urlsplit(origin_url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost") or parsed.username or parsed.password or parsed.port is None:
        raise TransferError("origin check requires an explicit local loopback service")
    try:
        connection = socket.create_connection(("127.0.0.1", parsed.port), timeout=2)
    except OSError as exc:
        if exc.errno != errno.ECONNREFUSED:
            raise TransferError("origin unavailability was not established by connection refusal") from exc
        return {"host": "loopback", "port": parsed.port, "observation": "connection_refused",
                "observed_at": datetime.now(timezone.utc).isoformat()}
    else:
        connection.close()
        raise TransferError("original provider is still reachable")


def rescore_postgres(pg, origin_url, analysis_id="receiver-trajectory-rescoring-1"):
    _safe_id(analysis_id, "receiving analysis identity")
    _safe_id("source-" + analysis_id, "receiving source identity")
    tables = _postgres_tables(pg)
    validate_tables(tables)
    if any(row[0] == analysis_id for row in tables["ct_rescoring"]):
        raise TransferError("duplicate receiving analysis identity")
    if any(row[0] == "campaigns" and row[1] == analysis_id for row in tables["ct_entities"]) or any(row[0] == "source-" + analysis_id for row in tables["ct_sources"]):
        raise TransferError("receiving analysis identity collides with predecessor history")
    origin = _origin_unavailable(origin_url)
    results = _measurement_rows(_pg_rows(pg, TRAJECTORY_SQL))
    if not results:
        raise TransferError("no declared recorded trajectories to analyse")
    actor = _pg_rows(pg, "SELECT current_user AS actor")[0]["actor"]
    source_ids = {row[1] for row in tables["ct_experiments"]} | {row[2] for row in tables["ct_experiments"]} | {row[3] for row in tables["ct_experiments"]}
    identities = {row[0]: row[3] for row in tables["ct_sources"]}
    inputs = [{"source_id": sid, "sha256": identities[sid]} for sid in sorted(source_ids)]
    now = datetime.now(timezone.utc).isoformat()
    scope = "Native PostgreSQL analysis of archived inert-sphere samples and executed scene geometry; no new dynamics, physical calibration or vendor execution."
    record = {"schema": "schism.archived-trajectory-rescoring/1", "id": analysis_id,
              "created_at": now, "actor": actor, "scope": scope, "origin_observation": origin,
              "inputs": inputs, "new_dynamics_steps": 0, "position_unit": "m", "time_unit": "s",
              "method": "Per-object SQL count/min/max/final sample, joined to the exact scene radius and maximum support containing final X/Y; floor fallback.",
              "query_sha256": digest(TRAJECTORY_SQL.encode()), "results": results}
    raw = canonical(record)
    sql = "BEGIN;\n" + _insert_sql("ct_rescoring", [[analysis_id, now, actor, raw, digest(raw.encode())]])
    sql += _insert_sql("ct_rescoring_sources", [[analysis_id, sid] for sid in sorted(source_ids)])
    sql += "COMMIT;"
    pg_sql(pg, sql)
    validate_tables(_postgres_tables(pg))
    return record


def _with_rescoring(catalog, tables):
    for rid, created_at, actor, record_json, sha in sorted(tables["ct_rescoring"]):
        record = parse_json(record_json)
        sid = "source-" + rid
        title = "PostgreSQL analysis of archived inert-sphere samples"
        columns = [{"key": key, "label": label} for key, label in (
            ("object_id", "Object"), ("sample_count", "Samples"), ("first_time_s", "First time (s)"),
            ("last_time_s", "Last time (s)"), ("min_height_m", "Minimum height (m)"),
            ("max_height_m", "Maximum height (m)"), ("final_height_m", "Final height (m)"),
            ("radius_m", "Radius (m)"), ("support_height_m", "Support height (m)"),
            ("final_residual_m", "Final residual (m)"))]
        refs = [sid] + [item["source_id"] for item in record["inputs"]]
        projected = {"title": title, "scope": record["scope"],
                     "notes": ["Original provider connection was refused before this receiving-side calculation.",
                               "The database authenticated the recorded writer role; administrators remain trusted.",
                               "Earlier experimental verification retains its original historical scope."],
                     "tables": [{"id": "archived-trajectory-analysis", "title": title,
                                 "scope": record["scope"], "source_refs": refs,
                                 "columns": columns, "rows": record["results"]}]}
        # A retained receiving projection is itself a source object.  Its data
        # derives exclusively from the immutable analysis record checked above.
        source_document = {"analysis": record, **projected}
        payload = canonical(source_document).encode()
        catalog["sources"].append({"id": sid, "title": title, "project": "Research data continuity",
            "kind": "archived_data_analysis", "host": "receiving-database", "path": "receiver/" + rid + ".json",
            "status": "verified", "sha256": digest(payload), "bytes": len(payload),
            "source_date": created_at, "observed_at": created_at,
            "notes": ["This identity checks the retained receiving-side analysis object, not the historical scientific run."],
            "extract_bindings": {key: "/" + key for key in projected}, "extracted": projected})
        catalog["campaigns"].append({"id": rid, "title": title, "project": "Research data continuity",
            "status": "recorded-analysis", "record_class": "rescoring", "attempted": None,
            "completed": None, "failed": None, "source_ref": sid, "source_refs": refs,
            "derived_from": {key: {"source_ref": sid, "field": key} for key in projected}, **projected})
    if tables["ct_rescoring"]:
        collection = catalog.setdefault("collection", {})
        collection["verified"] = sum(s.get("status") == "verified" for s in catalog["sources"])
        collection["unverified"] = len(catalog["sources"]) - collection["verified"]
        catalog["generated_at"] = max(row[1] for row in tables["ct_rescoring"])
        catalog.setdefault("scope", {})["receiving_analysis"] = {
            "class": "archived_data_rescoring", "records": len(tables["ct_rescoring"]),
            "new_dynamics_steps": 0, "authority": "Authenticated local PostgreSQL writer role; owner and OS administrator trusted."}
    return catalog


def catalog_sqlite(db_path):
    with _sqlite(db_path, readonly=True) as db:
        db.execute("BEGIN")
        tables = _sqlite_tables(db)
        fixture = validate_tables(tables)
    return _with_rescoring(fixture["catalog"], tables)


def catalog_postgres(pg):
    tables = _postgres_tables(pg)
    fixture = validate_tables(tables)
    return _with_rescoring(fixture["catalog"], tables)


def backup_postgres(pg, path):
    target = Path(path)
    if target.exists():
        raise TransferError("backup output already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    validate_tables(_postgres_tables(pg))
    command, environment = _pg_command(pg, "pg_dump")
    command += ["--format=custom", "--no-owner", "--no-privileges", "--schema", _schema(pg), "--file", str(target)]
    result = subprocess.run(command, capture_output=True, text=True, env=environment, timeout=120)
    if result.returncode:
        raise TransferError("PostgreSQL backup failed: " + result.stderr[-2000:])
    payload = read_bytes(target)
    return {"sha256": digest(payload), "bytes": len(payload),
            "scope": "Receiving database contents including appended analyses; destination roles must be deliberately granted again."}


def restore_postgres(pg, path, expected_sha256=None):
    payload = read_bytes(path)
    if expected_sha256 is not None and digest(payload) != expected_sha256:
        raise TransferError("backup differs from retained identity")
    # No --clean: an existing destination fails rather than losing current work.
    command, environment = _pg_command(pg, "pg_restore")
    command += ["--exit-on-error", "--single-transaction", "--no-owner", "--no-privileges", str(path)]
    result = subprocess.run(command, capture_output=True, text=True, env=environment, timeout=120)
    if result.returncode:
        raise TransferError("PostgreSQL restore failed: " + result.stderr[-2000:])
    tables = _postgres_tables(pg)
    validate_tables(tables)
    return {"passed": True, "backup_sha256": digest(payload),
            "table_counts": {name: len(rows) for name, rows in tables.items()},
            "role_grants_restored": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build-sqlite")
    build.add_argument("fixture"); build.add_argument("database")
    export = commands.add_parser("export-sqlite")
    export.add_argument("database"); export.add_argument("directory")
    query = commands.add_parser("query-sqlite")
    query.add_argument("database")
    args = parser.parse_args()
    if args.command == "build-sqlite":
        result = build_sqlite(args.fixture, args.database)
    elif args.command == "export-sqlite":
        result = {"manifest": str(export_sqlite(args.database, args.directory))}
    else:
        result = query_sqlite(args.database)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
