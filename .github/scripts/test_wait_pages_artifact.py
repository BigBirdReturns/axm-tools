import base64
import copy
import json
import unittest
from wait_pages_artifact import VisibilityError, RetryableError, backend_scope, wait_visible

NAME = "github-pages-attempt-2"
IDENTITY = 12345
RUN = 6789
INTERNAL = {"artifacts": [{"name": NAME, "databaseId": str(IDENTITY)}]}
PUBLIC = {"name": NAME, "id": IDENTITY, "expired": False, "workflow_run": {"id": RUN}}


class Clock:
    def __init__(self):
        self.now = 0.0
    def read(self):
        return self.now
    def sleep(self, duration):
        self.now += duration


class VisibilityTests(unittest.TestCase):
    def wait(self, internal=None, public=None, *, expected=IDENTITY, scope=None):
        clock = Clock()
        return wait_visible(internal or (lambda remaining: copy.deepcopy(INTERNAL)),
                            public or (lambda identity, remaining: copy.deepcopy(PUBLIC)),
                            NAME, expected, RUN, timeout=5, interval=1,
                            clock=clock.read, sleep=clock.sleep, scope=scope)

    def test_delayed_internal_visibility(self):
        responses = iter([{}, {"artifacts": [{"name": "other", "databaseId": "1"}]}, INTERNAL])
        result = self.wait(lambda remaining: copy.deepcopy(next(responses)))
        self.assertEqual(result["attempts"], 3)
        self.assertEqual(result["elapsed_seconds"], 2)
        self.assertEqual(result["artifact_id"], IDENTITY)

    def test_public_index_can_lag_internal(self):
        calls = []
        def public(identity, remaining):
            calls.append(identity)
            if len(calls) == 1:
                raise RetryableError("not indexed yet")
            return copy.deepcopy(PUBLIC)
        self.assertEqual(self.wait(public=public)["attempts"], 2)
        self.assertEqual(calls, [IDENTITY, IDENTITY])

    def test_missing_or_wrong_name_reaches_deadline(self):
        for response in ({}, {"artifacts": [{"name": NAME + "-wrong", "databaseId": str(IDENTITY)}]}):
            with self.subTest(response=response), self.assertRaisesRegex(VisibilityError, "deadline"):
                self.wait(lambda remaining: copy.deepcopy(response))

    def test_duplicate_exact_names_are_terminal(self):
        response = {"artifacts": INTERNAL["artifacts"] * 2}
        with self.assertRaisesRegex(VisibilityError, "Duplicate"):
            self.wait(lambda remaining: response)

    def test_expired_exact_artifact_is_terminal(self):
        with self.assertRaisesRegex(VisibilityError, "expired"):
            self.wait(public=lambda identity, remaining: dict(PUBLIC, expired=True))

    def test_upload_identity_is_enforced(self):
        with self.assertRaisesRegex(VisibilityError, "upload-returned"):
            self.wait(expected=IDENTITY + 1)

    def test_public_identity_name_and_run_are_enforced(self):
        variants = [dict(PUBLIC, id=IDENTITY + 1), dict(PUBLIC, name="wrong"),
                    dict(PUBLIC, workflow_run={"id": RUN + 1})]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(VisibilityError):
                self.wait(public=lambda identity, remaining: variant)

    def test_proto_snake_case_is_supported(self):
        response = {"artifacts": [{"name": NAME, "database_id": str(IDENTITY)}]}
        result = self.wait(lambda remaining: response)
        self.assertTrue(result["expected_id_checked"])
        self.assertEqual(result["artifact_id"], IDENTITY)

    def test_missing_upload_identity_is_refused(self):
        for missing in (None, "", 0):
            with self.subTest(missing=missing), self.assertRaisesRegex(VisibilityError, "positive integer"):
                self.wait(expected=missing)

    def test_conflicting_proto_aliases_are_refused(self):
        response = {"artifacts": [{"name": NAME, "databaseId": str(IDENTITY),
                                   "database_id": str(IDENTITY + 1)}]}
        with self.assertRaisesRegex(VisibilityError, "Conflicting"):
            self.wait(lambda remaining: response)

    def test_response_scope_is_enforced_when_supplied(self):
        response = copy.deepcopy(INTERNAL)
        response["artifacts"][0]["workflowRunBackendId"] = "wrong-run"
        with self.assertRaisesRegex(VisibilityError, "scope"):
            self.wait(lambda remaining: response, scope={"workflowRunBackendId": "correct-run"})

    def test_transient_internal_errors_are_bounded(self):
        def unavailable(remaining):
            raise RetryableError("temporary")
        with self.assertRaisesRegex(VisibilityError, "deadline"):
            self.wait(unavailable)

    def test_runtime_scope_extraction_and_safe_error(self):
        payload = base64.urlsafe_b64encode(json.dumps(
            {"scp": "Actions.Other Actions.Results:run-backend:job-backend"}).encode()).decode().rstrip("=")
        self.assertEqual(backend_scope("header." + payload + ".signature"),
                         {"workflowRunBackendId": "run-backend", "workflowJobRunBackendId": "job-backend"})
        marker = "do-not-print-this-runtime-token"
        with self.assertRaises(VisibilityError) as caught:
            backend_scope(marker)
        self.assertNotIn(marker, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
