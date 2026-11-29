"""Focused proof-boundary tests; fixtures are synthetic and remain temporary."""
from __future__ import annotations

import copy
import hashlib
import http.client
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock

APP = Path(__file__).resolve().parents[1] / "app" / "studio.py"
SPEC = importlib.util.spec_from_file_location("research_studio", APP)
studio = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(studio)
PUBLIC_SPEC = importlib.util.spec_from_file_location("research_public_page", APP.parents[1] / "scripts" / "build_public_page.py")
public_page = importlib.util.module_from_spec(PUBLIC_SPEC)
PUBLIC_SPEC.loader.exec_module(public_page)


class StudioBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "record.json"
        self.source.write_text('{"attempted": 7, "completed": 5}', encoding="utf-8")
        self.pin = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.catalog_path = self.root / "catalog.json"
        self.spec_path = self.root / "spec.json"
        self.spec = {
            "read_roots": [str(self.root)],
            "sources": [{"id": "record-1", "title": "Synthetic retained record",
                         "path": str(self.source), "kind": "recorded_report",
                         "expected_sha256": self.pin,
                         "extract": {"attempted": "/attempted", "completed": "/completed"}}],
            "catalog": {"title": "Boundary-test fixture", "sources": [],
                        "components": [], "lineage": [], "gaps": [], "vendors": [],
                        "campaigns": [{"id": "run-a", "title": "Synthetic campaign",
                                       "record_class": "recorded_report", "source_ref": "record-1",
                                       "derive": {"attempted": {"source_ref": "record-1", "field": "attempted"},
                                                  "completed": {"source_ref": "record-1", "field": "completed"}}}]}}

    def collect(self):
        studio.write_json(self.spec_path, self.spec)
        result = studio.collect(self.spec_path, self.catalog_path)
        return result, studio.load_json(self.catalog_path)

    def test_source_mutation_and_pin_mismatch_do_not_promote_values(self):
        result, catalog = self.collect()
        self.assertFalse(result["findings"])
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])
        self.source.write_text('{"attempted": 9, "completed": 9}', encoding="utf-8")
        verification = studio.verify(self.catalog_path, [self.root])
        self.assertFalse(verification["passed"])
        self.assertEqual(verification["results"][0]["status"], "changed")
        result, changed = self.collect()
        self.assertEqual(result["unverified"], 1)
        self.assertEqual(changed["sources"][0]["status"], "unverified")
        self.assertIsNone(changed["campaigns"][0]["attempted"])
        self.assertIsNone(changed["campaigns"][0]["completed"])
        self.assertEqual(result["new_simulations"], 0)

    def test_extraction_uses_the_exact_hashed_bytes(self):
        studio.write_json(self.spec_path, self.spec)
        original_parse = studio.parse_json
        def mutate_after_read(payload):
            value = original_parse(payload)
            if isinstance(value, dict) and value.get("attempted") == 7:
                self.source.write_text('{"attempted": 99, "completed": 99}', encoding="utf-8")
            return value
        with mock.patch.object(studio, "parse_json", side_effect=mutate_after_read):
            studio.collect(self.spec_path, self.catalog_path)
        catalog = studio.load_json(self.catalog_path)
        self.assertEqual(catalog["sources"][0]["sha256"], self.pin)
        self.assertEqual(catalog["campaigns"][0]["attempted"], 7)
        self.assertFalse(studio.verify(self.catalog_path, [self.root])["passed"])

    def test_tampered_projection_cannot_pass_source_reverification(self):
        _, catalog = self.collect()
        catalog["sources"][0]["extracted"]["attempted"] = 99
        catalog["campaigns"][0]["attempted"] = 99
        studio.write_json(self.catalog_path, catalog)
        result = studio.verify(self.catalog_path, [self.root])
        self.assertFalse(result["passed"])
        self.assertEqual(result["results"][0]["status"], "derived-mismatch")

    def test_all_provenance_lists_are_checked(self):
        _, catalog = self.collect()
        catalog["components"] = [{"id": "component", "evidence_refs": ["record-1"],
                                  "source_refs": ["missing-source"]}]
        with self.assertRaisesRegex(ValueError, "unresolved source reference"):
            studio.validate_catalog(catalog)


    def table_fixture(self):
        document = {"attempted": 7, "completed": 5, "tables": [{
            "id": "fixture-comparison", "title": "Synthetic grouped observations",
            "scope": "Two retained fixture groups; no new execution.",
            "columns": [{"key": "group", "label": "Group"},
                        {"key": "median", "label": "Median (m)"}],
            "rows": [{"group": "A", "median": 1.25},
                     {"group": "B", "median": "Not logged"}],
            "source_refs": ["record-1"]}]}
        self.source.write_text(json.dumps(document), encoding="utf-8")
        self.spec["sources"][0].update(
            expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.spec["sources"][0]["extract"]["tables"] = "/tables"
        self.spec["catalog"]["campaigns"][0]["derive"]["tables"] = {
            "source_ref": "record-1", "field": "tables"}
        return document

    def test_comparison_tables_bind_every_displayed_field(self):
        document = self.table_fixture()
        _, catalog = self.collect()
        self.assertEqual(catalog["campaigns"][0]["tables"], document["tables"])
        for address, value in (
            (("title",), "Changed title"), (("scope",), "Changed scope"),
            (("columns", 1, "label"), "Changed unit"),
            (("rows", 0, "median"), 99.0),
            (("source_refs",), ["missing-source"])):
            changed = copy.deepcopy(catalog)
            target = changed["campaigns"][0]["tables"][0]
            for key in address[:-1]:
                target = target[key]
            target[address[-1]] = value
            with self.subTest(address=address), self.assertRaisesRegex(
                    ValueError, "derived field differs"):
                studio.validate_catalog(changed)
        changed = copy.deepcopy(catalog)
        del changed["campaigns"][0]["derived_from"]["tables"]
        with self.assertRaisesRegex(ValueError, "source-derived tables binding"):
            studio.validate_catalog(changed)

    def test_comparison_tables_withhold_changed_and_missing_sources(self):
        self.table_fixture()
        self.collect()
        self.source.write_text('{"changed": true}', encoding="utf-8")
        result, catalog = self.collect()
        self.assertEqual(result["unverified"], 1)
        self.assertIsNone(catalog["campaigns"][0]["tables"])
        self.assertEqual(catalog["campaigns"][0]["status"], "source-unverified")
        self.source.unlink()
        result, catalog = self.collect()
        self.assertEqual(result["unverified"], 1)
        self.assertIsNone(catalog["campaigns"][0]["tables"])

    def test_comparison_tables_reject_undeclared_cells_from_a_pinned_source(self):
        document = self.table_fixture()
        document["tables"][0]["rows"][0]["undeclared"] = "Hidden interpretation"
        self.source.write_text(json.dumps(document), encoding="utf-8")
        self.spec["sources"][0]["expected_sha256"] = hashlib.sha256(
            self.source.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "rows must match"):
            self.collect()

    def test_optional_findings_keep_source_bindings_and_withhold_changed_sources(self):
        _, legacy = self.collect()
        self.assertNotIn("findings", legacy)
        studio.validate_catalog(legacy)
        document = {"title": "Synthetic documentary finding", "summary": "A bounded review.",
                    "metrics": [{"label": "Reviewed records", "value": 2, "scope": "Fixture roster"}],
                    "notes": ["Published reports have their own evidence scope."]}
        self.source.write_text(json.dumps(document), encoding="utf-8")
        self.spec["sources"][0].update(
            expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
            extract={key: "/" + key for key in document})
        self.spec["catalog"]["campaigns"] = []
        self.spec["catalog"]["findings"] = [{
            "id": "vendor-summary", "kind": "vendor-summary", "source_refs": ["record-1"],
            "derive": {key: {"source_ref": "record-1", "field": key} for key in document}}]
        _, catalog = self.collect()
        self.assertEqual(catalog["findings"][0]["metrics"], document["metrics"])
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])
        altered = copy.deepcopy(catalog)
        altered["findings"][0]["metrics"][0]["value"] = 99
        with self.assertRaisesRegex(ValueError, "differs from its source"):
            studio.validate_catalog(altered)
        altered = copy.deepcopy(catalog)
        altered["findings"][0]["source_refs"].append("missing-source")
        with self.assertRaisesRegex(ValueError, "unresolved source reference"):
            studio.validate_catalog(altered)
        document["metrics"][0]["value"] = 3
        self.source.write_text(json.dumps(document), encoding="utf-8")
        _, changed = self.collect()
        self.assertEqual(changed["findings"][0]["status"], "source-unverified")
        for field in document:
            self.assertIsNone(changed["findings"][0][field])

    def test_native_replay_preserves_source_projection_and_context_provenance(self):
        native = {"balls": [{"traj": [[1, 2, 3], [4, 5, 6]]}], "frames": 2, "fps": 30}
        self.source.write_text(json.dumps(native), encoding="utf-8")
        self.spec["sources"][0].update(expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
                                        extract={"film": ""})
        campaign = self.spec["catalog"]["campaigns"][0]
        campaign["derive"] = {"replay": {"source_ref": "record-1", "field": "film"}}
        campaign["replay_context"] = {"source_refs": ["record-1"], "units": {"x": "source units", "t": "s"}}
        _, catalog = self.collect()
        self.assertEqual(catalog["campaigns"][0]["replay"], native)
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])
        catalog["campaigns"][0]["replay_context"]["source_refs"] = ["missing-film"]
        with self.assertRaisesRegex(ValueError, "unresolved source reference"):
            studio.validate_catalog(catalog)
        catalog["campaigns"][0]["replay_context"]["source_refs"] = ["record-1"]
        catalog["campaigns"][0]["replay"]["frames"] = 3
        with self.assertRaisesRegex(ValueError, "trajectory length"):
            studio.validate_catalog(catalog)

    def test_vendor_documentation_does_not_count_as_execution(self):
        _, catalog = self.collect()
        vendor = {"name": "Synthetic vendor", "state": "executed",
                  "source_ref": "record-1", "execution_source_ref": "record-1"}
        catalog["vendors"] = [vendor]
        with self.assertRaisesRegex(ValueError, "verified execution_record"):
            studio.validate_catalog(catalog)
        catalog["sources"][0]["kind"] = "execution_record"
        with self.assertRaisesRegex(ValueError, "source-derived execution identity"):
            studio.validate_catalog(catalog)
        vendor["state"] = "documentation_only"
        del vendor["execution_source_ref"]
        studio.validate_catalog(catalog)

    def test_documentary_projection_binds_vendor_and_component_fields(self):
        document = {"vendor": "Synthetic vendor", "notes": ["Documentary record"], "rows": 245,
                    "terms": [{"id": "fixture-terms", "summary": "Fixture restriction",
                               "applies_to": "Fixture software", "exceptions": ["Separate fixture licence"]}]}
        self.source.write_text(json.dumps(document), encoding="utf-8")
        self.spec["sources"][0].update(
            expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
            expected_bytes=self.source.stat().st_size,
            extract={"name": "/vendor", "notes": "/notes", "rows": "/rows", "terms": "/terms"})
        self.spec["catalog"]["campaigns"] = []
        self.spec["catalog"]["vendors"] = [{"id": "vendor", "state": "documentation_only",
            "derive": {key: {"source_ref": "record-1", "field": key} for key in ("name", "notes", "terms")}}]
        self.spec["catalog"]["components"] = [{"id": "catalog", "derive": {
            "row_count": {"source_ref": "record-1", "field": "rows"}}}]
        _, catalog = self.collect()
        self.assertEqual(catalog["vendors"][0]["name"], "Synthetic vendor")
        self.assertEqual(catalog["vendors"][0]["terms"], document["terms"])
        self.assertEqual(catalog["components"][0]["row_count"], 245)
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])
        altered = copy.deepcopy(catalog)
        altered["vendors"][0]["terms"][0]["exceptions"] = []
        with self.assertRaisesRegex(ValueError, "differs from its source projection"):
            studio.validate_catalog(altered)
        catalog["vendors"][0]["notes"] = ["Altered claim"]
        with self.assertRaisesRegex(ValueError, "differs from its source projection"):
            studio.validate_catalog(catalog)
        self.spec["sources"][0]["expected_bytes"] += 1
        result, catalog = self.collect()
        self.assertEqual(result["unverified"], 1)
        self.assertIsNone(catalog["vendors"][0]["name"])
        self.assertIsNone(catalog["vendors"][0]["terms"])
        self.assertIsNone(catalog["components"][0]["row_count"])

    def test_vendor_execution_identity_is_preserved_from_source(self):
        identity = {"vendor": "Synthetic vendor", "implementation": "fixture-only",
                    "version": "0", "artifact_sha256": "a" * 64, "invocation_id": "synthetic-run"}
        self.source.write_text(json.dumps({"execution_identity": identity}), encoding="utf-8")
        self.spec["sources"][0].update(kind="execution_record",
                                       expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
                                       extract={"execution_identity": "/execution_identity"})
        self.spec["catalog"]["campaigns"] = []
        self.spec["catalog"]["vendors"] = [{"name": "Synthetic vendor", "state": "executed",
                                             "execution_source_ref": "record-1"}]
        _, catalog = self.collect()
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])
        catalog["vendors"][0]["name"] = "Another vendor"
        with self.assertRaisesRegex(ValueError, "does not match"):
            studio.validate_catalog(catalog)

    def implementation_fixture(self):
        identity = {"implementation": "fixture-passive-process", "version": "test-1",
                    "source_commit": "b" * 40, "artifact_sha256": "c" * 64,
                    "invocation_id": "synthetic-passive-invocation"}
        receipt = {"execution_identity": identity,
                   "scope": "Synthetic passive startup fixture; no device commands.",
                   "observations": ["A fixture startup event was retained."],
                   "verifier_disposition": {"passed": True, "checks_passed": 2, "checks_total": 2}}
        self.source.write_text(json.dumps(receipt), encoding="utf-8")
        self.spec["sources"][0].update(
            kind="execution_record", expected_sha256=hashlib.sha256(self.source.read_bytes()).hexdigest(),
            extract={key: "/" + key for key in receipt})
        row = {"id": "fixture-implementation", "name": "Fixture upstream software", "project": "Fixture project",
               "state": "executed_passive", **identity, "execution_source_ref": "record-1", "source_refs": ["record-1"],
               "derive": {key: {"source_ref": "record-1", "field": key}
                          for key in ("scope", "observations", "verifier_disposition")}}
        self.spec["catalog"].update(campaigns=[], implementations=[row])
        return receipt

    def test_implementations_are_optional_and_separate_from_vendor_cohort(self):
        _, legacy = self.collect()
        self.assertNotIn("implementations", legacy)
        studio.validate_catalog(legacy)
        legacy["implementations"] = []
        studio.validate_catalog(legacy)
        legacy["implementations"] = {}
        with self.assertRaisesRegex(ValueError, "implementations must be a list"):
            studio.validate_catalog(legacy)
        self.implementation_fixture()
        _, catalog = self.collect()
        self.assertEqual(len(catalog["implementations"]), 1)
        self.assertEqual(catalog["vendors"], [])
        self.assertEqual(catalog["collection"]["new_simulations"], 0)
        self.assertTrue(studio.verify(self.catalog_path, [self.root])["passed"])

    def test_passive_execution_requires_matching_source_identity_fields(self):
        self.implementation_fixture()
        _, catalog = self.collect()
        for field in studio.EXECUTION_IDENTITY_FIELDS:
            with self.subTest(field=field):
                altered = copy.deepcopy(catalog)
                altered["implementations"][0][field] = {"source_commit": "d" * 40, "artifact_sha256": "d" * 64}.get(field, "different")
                with self.assertRaisesRegex(ValueError, "identity does not match"):
                    studio.validate_catalog(altered)
                missing = copy.deepcopy(catalog)
                del missing["sources"][0]["extracted"]["execution_identity"][field]
                with self.assertRaisesRegex(ValueError, "identity missing"):
                    studio.validate_catalog(missing)

    def test_passive_execution_rejects_reports_and_unverified_receipts(self):
        self.implementation_fixture()
        _, catalog = self.collect()
        for kind in ("recorded_report", "independent_reviewer_report", "source_only"):
            altered = copy.deepcopy(catalog)
            altered["sources"][0]["kind"] = kind
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "verified execution_record"):
                studio.validate_catalog(altered)
        altered = copy.deepcopy(catalog)
        del altered["sources"][0]["extracted"]["execution_identity"]
        del altered["sources"][0]["extract_bindings"]["execution_identity"]
        with self.assertRaisesRegex(ValueError, "source-derived execution identity"):
            studio.validate_catalog(altered)
        self.source.write_text('{"changed":true}', encoding="utf-8")
        with self.assertRaises(ValueError):
            self.collect()

    def test_passive_scope_observations_and_verifier_stay_bound_to_receipt(self):
        self.implementation_fixture()
        _, catalog = self.collect()
        for field in ("scope", "observations"):
            altered = copy.deepcopy(catalog)
            del altered["implementations"][0]["derived_from"][field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "binding to its execution source"):
                studio.validate_catalog(altered)
        altered = copy.deepcopy(catalog)
        altered["implementations"][0]["observations"].append("Invented observed outcome")
        with self.assertRaisesRegex(ValueError, "differs from its source projection"):
            studio.validate_catalog(altered)
        altered = copy.deepcopy(catalog)
        del altered["implementations"][0]["derived_from"]["verifier_disposition"]
        altered["implementations"][0]["verifier_disposition"]["checks_passed"] = 999
        with self.assertRaisesRegex(ValueError, "verifier disposition differs"):
            studio.validate_catalog(altered)
        for value in (False, "true", 1):
            altered = copy.deepcopy(catalog)
            altered["sources"][0]["extracted"]["verifier_disposition"]["passed"] = value
            altered["implementations"][0]["verifier_disposition"]["passed"] = value
            with self.subTest(passed=value), self.assertRaisesRegex(ValueError, "passing source-bound verifier"):
                studio.validate_catalog(altered)

    def test_source_only_implementation_retains_source_class_without_execution(self):
        _, catalog = self.collect()
        record = {"id": "source-record", "name": "Fixture source", "project": "Fixture project",
                  "state": "source_only", "implementation": "fixture-source", "version": "test-1",
                  "source_commit": "b" * 40, "scope": "Retained source inspection.",
                  "observations": ["Source file identity retained."], "source_refs": ["record-1"]}
        catalog["implementations"] = [record]
        studio.validate_catalog(catalog)
        record["execution_source_ref"] = "record-1"
        with self.assertRaisesRegex(ValueError, "source_only implementation cannot claim execution"):
            studio.validate_catalog(catalog)
        del record["execution_source_ref"]
        record["state"] = "executed_passive"
        with self.assertRaisesRegex(ValueError, "execution_source_ref"):
            studio.validate_catalog(catalog)

    def test_overlapping_campaigns_keep_separate_counts(self):
        second = copy.deepcopy(self.spec["catalog"]["campaigns"][0])
        second.update(id="run-a-rescored", record_class="rescoring")
        self.spec["catalog"]["campaigns"].append(second)
        result, catalog = self.collect()
        self.assertEqual([row["attempted"] for row in catalog["campaigns"]], [7, 7])
        self.assertIsNone(result["aggregate_episode_count"])
        catalog["collection"]["aggregate_episode_count"] = 14
        with self.assertRaisesRegex(ValueError, "cannot aggregate"):
            studio.validate_catalog(catalog)

    def test_pointer_rejects_noncanonical_array_indices(self):
        for path in ("/-1", "/01", "/+1", "/~2"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                studio.pointer(["first", "second"], path)

    def test_source_symlink_cannot_escape_read_roots(self):
        with tempfile.TemporaryDirectory() as external:
            outside = Path(external) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            link = self.root / "escape"
            try:
                link.symlink_to(outside)
            except OSError:
                self.skipTest("symlink creation unavailable")
            with self.assertRaisesRegex(ValueError, "outside declared read roots"):
                studio.source_path(link, [self.root])

    def test_server_is_loopback_read_only_and_revalidates_catalog(self):
        self.collect()
        before = self.catalog_path.read_bytes()
        server = studio.make_server(self.catalog_path, 0)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.assertEqual(server.server_address[0], "127.0.0.1")
        def request(method, path, host=None):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            headers = {"Host": host} if host else {}
            connection.request(method, path, headers=headers)
            response = connection.getresponse()
            result = response.status, dict(response.getheaders()), response.read()
            connection.close()
            return result
        status, headers, payload = request("GET", "/api/catalog")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload)["schema"], studio.SCHEMA)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(request("HEAD", "/api/catalog")[2], b"")
        self.assertEqual(request("GET", "/api/catalog", "external.example")[0], 403)
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(request(method, "/api/catalog")[0], 405)
        self.assertEqual(self.catalog_path.read_bytes(), before)
        self.assertEqual(request("GET", "/../studio.py")[0], 404)
        self.catalog_path.write_text('{"schema":"invalid"}', encoding="utf-8")
        self.assertEqual(request("GET", "/api/catalog")[0], 503)

    def test_fresh_service_stages_schema_before_receiving_catalog(self):
        server = studio.make_server(self.catalog_path, 0)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        def get(path):
            c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            c.request("GET", path)
            response = c.getresponse()
            result = response.status, response.read()
            c.close()
            return result
        status, body = get("/health")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(body)["catalog_present"])
        self.assertEqual(get("/api/catalog")[0], 503)
        self.assertFalse(self.catalog_path.exists())
        self.collect()
        self.assertEqual(get("/api/catalog")[0], 200)
        self.assertTrue(json.loads(get("/health")[1])["catalog_present"])


class PublicEvidencePresentationTests(unittest.TestCase):
    def upstream(self):
        return {"schema": "research-studio-upstream-implementations@1", "records": [{
            "id": "fixture-upstream", "name": "Fixture upstream software", "project": "Fixture project",
            "state": "executed_passive", "implementation": "fixture-passive", "version": "test-1",
            "source_commit": "a" * 40, "artifact_sha256": "b" * 64, "invocation_id": "fixture-invocation",
            "scope": "Synthetic passive process fixture.", "observations": ["Fixture event retained."],
            "verifier_disposition": {"passed": True, "checks_passed": 2, "checks_total": 2},
            "links": [{"kind": "source", "url": "https://example.invalid/source", "label": "Source"},
                      {"kind": "licence", "url": "https://example.invalid/license", "label": "Licence"},
                      {"kind": "evidence", "url": "examples/fixture/evidence.json", "label": "Execution receipt"}]}]}

    def test_optional_upstream_section_preserves_exact_state_and_links(self):
        self.assertEqual(public_page.render_implementations(None), "")
        self.assertEqual(public_page.render_implementations({"schema": "research-studio-upstream-implementations@1", "records": []}), "")
        document = self.upstream()
        rendered = public_page.render_implementations(document)
        self.assertIn('id="software-execution"', rendered)
        self.assertIn('data-implementation-id="fixture-upstream"', rendered)
        self.assertIn('href="examples/fixture/evidence.json"', rendered)
        self.assertIn("PASSIVE EXECUTION RECORDED", rendered)
        self.assertIn("<details", rendered)
        record = document["records"][0]
        record["state"] = "source_only"
        with self.assertRaisesRegex(ValueError, "Source-only record cannot claim"):
            public_page.render_implementations(document)
        for key in ("verifier_disposition", "artifact_sha256", "invocation_id"):
            record.pop(key)
        rendered = public_page.render_implementations(document)
        self.assertIn("SOURCE INSPECTION ONLY", rendered)
        self.assertNotIn("PASSIVE EXECUTION RECORDED", rendered)

    def test_public_execution_requires_evidence_identity_and_safe_links(self):
        for key in ("artifact_sha256", "invocation_id", "verifier_disposition"):
            document = self.upstream()
            del document["records"][0][key]
            with self.subTest(field=key), self.assertRaises(ValueError):
                public_page.render_implementations(document)
        for url in ("https://example.invalid/evidence", "//example.invalid/evidence", "examples/../private.json", "examples/%2e%2e/private.json", "javascript:alert(1)"):
            document = self.upstream()
            document["records"][0]["links"][2]["url"] = url
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "relative files under examples"):
                public_page.render_implementations(document)


    def owned_result(self):
        return {"schema": "synthetic-owned-result@1", "id": "fixture-continuation",
                "title": "Fixture <continuation>", "status": "completed",
                "scope": "Synthetic fixture with explicit native roles.",
                "metrics": [{"label": "Position error", "value": 0.0, "unit": "m",
                             "scope": "Fixture receiver versus reference."}],
                "notes": ["Retained <state>, separate reference."],
                "commands": {"windows": ["python examples/fixture/run.py --output C:/result"],
                             "linux": ["python3 examples/fixture/run.py --output /tmp/result"]},
                "links": [{"label": "Instructions", "path": "examples/fixture/README.md"}],
                "artifacts": [{"label": "Native state", "path": "examples/fixture/state.json",
                               "sha256": "a" * 64}],
                "stages": [{"stage": "Producer", "system": "Linux", "start_s": 0,
                            "end_s": 0.1, "integration_steps": 100},
                           {"stage": "Receiver", "system": "Windows", "start_s": 0.1,
                            "end_s": 3.0, "integration_steps": 2900}],
                "input_change": {"description": "Changed authored support.",
                                 "before_m": 0.12, "after_m": 0.18,
                                 "observed_height_shift_m": 0.06},
                "tables": [{"title": "Fixture groups", "scope": "Separate historical groups.",
                            "columns": [{"key": "group", "label": "Group"},
                                        {"key": "count", "label": "Count"}],
                            "rows": [{"group": "<A>", "count": 2}]}]}

    def test_owned_workflow_renders_observed_roles_and_escapes_records(self):
        record = self.owned_result()
        rendered = public_page.render_owned_record(record, "continuation", "OWNED WORKFLOW",
                                                    "data/continuation-experiment.json")
        self.assertIn("Fixture &lt;continuation&gt;", rendered)
        self.assertIn("&lt;A&gt;", rendered)
        self.assertIn("Retained &lt;state&gt;", rendered)
        self.assertIn("2900", rendered)
        self.assertIn('href="examples/fixture/state.json"', rendered)
        self.assertIn("a" * 64, rendered)
        self.assertIn('role="region"', rendered)
        self.assertIn('scope="row"', rendered)
        self.assertIn('tabindex="0"', rendered)
        self.assertEqual(public_page.render_owned_record(None, "continuation", "X", "data/x.json"), "")

    def test_owned_workflow_rejects_unsafe_public_artifact_links(self):
        for unsafe in ("https://example.invalid/state.json", "//example.invalid/state.json",
                       "examples/../private.json", "data/%2e%2e/private.json",
                       "examples/fixture\\state.json", "javascript:alert(1)",
                       "data/state.json?path=/private"):
            record = self.owned_result()
            record["artifacts"][0]["path"] = unsafe
            with self.subTest(path=unsafe), self.assertRaisesRegex(ValueError, "safe relative"):
                public_page.render_owned_record(record, "continuation", "X", "data/x.json")

    def test_owned_workflow_rejects_unobserved_or_incomplete_records(self):
        record = self.owned_result()
        record["status"] = "running"
        with self.assertRaisesRegex(ValueError, "terminal observed"):
            public_page.render_owned_record(record, "continuation", "X", "data/x.json")
        record = self.owned_result()
        record["stages"][0]["integration_steps"] = -1
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            public_page.render_owned_record(record, "continuation", "X", "data/x.json")
        record = self.owned_result()
        record["tables"][0]["rows"][0]["unshown"] = 99
        with self.assertRaisesRegex(ValueError, "match columns"):
            public_page.render_owned_record(record, "continuation", "X", "data/x.json")

    def test_in_house_review_preserves_report_class_and_missing_receipts(self):
        self.assertEqual(public_page.render_independent_review(None), "")
        review = {"schema": "schism.reproduction-review/1", "evidence_class": "in_house_reviewer_report",
                  "summary": "Synthetic reviewer report.", "review_source": {"source_boundary": "Fresh-run receipts were not retrieved."},
                  "reported_runs": [{"recipient": "Fixture recipient", "system": "Test OS", "python": "test",
                                     "checks_passed_reported": 2, "checks_total_reported": 2,
                                     "result_matches_published_reported": True,
                                     "negative_control": {"rejected_reported": True, "failed_checks_reported": 1}}]}
        rendered = public_page.render_independent_review(review)
        self.assertIn('id="independent-review"', rendered)
        self.assertIn("IN-HOUSE REVIEWER REPORT", rendered)
        self.assertNotIn("INDEPENDENT REVIEWER REPORT", rendered)
        self.assertIn("Fresh-run receipts were not retrieved.", rendered)
        self.assertIn("Reported identical", rendered)
        review["evidence_class"] = "execution_record"
        with self.assertRaisesRegex(ValueError, "reviewer-report evidence class"):
            public_page.render_independent_review(review)

    def test_experiment_extraction_folder_follows_current_release(self):
        record = {"title": "Fixture contact", "scope": "Test record", "method": "Fixture method",
                  "source_lineage": "Fixture lineage", "run_command": "python fixture.py"}
        rendered = public_page.render_experiment(record, "7.8.9")
        self.assertIn("research-studio-7.8.9", rendered)
        self.assertNotIn("research-studio-0.2.2", rendered)
        self.assertIn('id="experiment-canvas"', rendered)
        self.assertIn('id="experiment-play"', rendered)


if __name__ == "__main__":
    unittest.main()
