#!/usr/bin/env python3
"""Bounded read-only visibility check for the artifact client in deploy-pages v5.0.1.

A local JavaScript action supplies the runner runtime environment. Its results
ListArtifacts RPC proves exact name/ID visibility on the deployment backend;
a public REST artifact lookup separately checks expiry and workflow identity.
Tokens stay in environment/request headers and never enter diagnostic output.
"""
from __future__ import annotations
import argparse
import base64
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

RPC_PATH = "/twirp/github.actions.results.api.v1.ArtifactService/ListArtifacts"


class VisibilityError(RuntimeError):
    pass


class RetryableError(VisibilityError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def positive_id(value):
    if isinstance(value, bool) or not str(value).isdigit() or int(value) <= 0:
        raise VisibilityError("Artifact identity is not a positive integer")
    return int(value)


def field(record, camel, snake):
    if camel in record and snake in record and record[camel] != record[snake]:
        raise VisibilityError("Conflicting artifact response fields")
    return record.get(camel, record.get(snake))


def backend_scope(token):
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError()
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
        scopes = [item.split(":") for item in claims["scp"].split()
                  if item.startswith("Actions.Results:")]
        if len(scopes) != 1 or len(scopes[0]) != 3 or not all(scopes[0][1:]):
            raise ValueError()
        return {"workflowRunBackendId": scopes[0][1], "workflowJobRunBackendId": scopes[0][2]}
    except (ValueError, TypeError, KeyError, AttributeError):
        raise VisibilityError("Runtime token has no unambiguous Actions results scope") from None


def https_origin(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.netloc or parsed.username
            or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise VisibilityError("Artifact API requires an HTTPS service origin")
    return parsed.scheme + "://" + parsed.netloc


def request_json(url, token, remaining, *, body=None, public=False):
    if remaining <= 0:
        raise VisibilityError("Artifact visibility deadline reached")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json",
               "User-Agent": "axm-pages-visibility", "Cache-Control": "no-cache"}
    if public:
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    payload = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode("utf-8")
    request = Request(url, data=payload, headers=headers,
                      method="POST" if body is not None else "GET")
    try:
        with build_opener(NoRedirect()).open(request, timeout=min(10, remaining)) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise VisibilityError("Artifact metadata exceeds the bounded response size")
        document = json.loads(raw)
        if not isinstance(document, dict):
            raise VisibilityError("Artifact metadata is not an object")
        return document
    except HTTPError as exc:
        if exc.code in (408, 429, 500, 502, 503, 504) or (public and exc.code == 404):
            raise RetryableError("Artifact metadata temporarily unavailable (HTTP " + str(exc.code) + ")") from None
        raise VisibilityError("Artifact metadata request refused (HTTP " + str(exc.code) + ")") from None
    except (URLError, TimeoutError):
        raise RetryableError("Artifact metadata transport temporarily unavailable") from None
    except (UnicodeError, json.JSONDecodeError):
        raise VisibilityError("Artifact metadata is not valid JSON") from None


def wait_visible(fetch_internal, fetch_public, name, expected_id, run_id, *,
                 timeout=120, interval=3, clock=time.monotonic, sleep=time.sleep,
                 scope=None):
    if not name or not 0 < timeout <= 300 or not 0 < interval <= 30:
        raise VisibilityError("Invalid bounded artifact wait parameters")
    expected_id = positive_id(expected_id)
    run_id = positive_id(run_id)
    started = clock()
    deadline = started + timeout
    attempts = 0
    while clock() < deadline:
        attempts += 1
        try:
            document = fetch_internal(deadline - clock())
            artifacts = document.get("artifacts", [])  # Protobuf may omit an empty list.
            if not isinstance(artifacts, list) or any(not isinstance(row, dict) for row in artifacts):
                raise VisibilityError("Malformed Actions results artifact listing")
            matches = [row for row in artifacts if row.get("name") == name]
            if len(matches) > 1:
                raise VisibilityError("Duplicate exact-name Pages artifacts")
            if matches:
                artifact = matches[0]
                artifact_id = positive_id(field(artifact, "databaseId", "database_id"))
                if artifact_id != expected_id:
                    raise VisibilityError("Visible artifact differs from the upload-returned identity")
                if scope:
                    observed_run = field(artifact, "workflowRunBackendId", "workflow_run_backend_id")
                    if observed_run and observed_run != scope["workflowRunBackendId"]:
                        raise VisibilityError("Artifact belongs to a different Actions results scope")
                public = fetch_public(artifact_id, deadline - clock())
                if positive_id(public.get("id")) != artifact_id or public.get("name") != name:
                    raise VisibilityError("Public artifact metadata differs from the exact name and identity")
                if public.get("expired") is True:
                    raise VisibilityError("The exact Pages artifact is expired")
                if public.get("expired") is not False:
                    raise VisibilityError("Artifact expiry disposition is missing")
                run = public.get("workflow_run")
                if not isinstance(run, dict) or positive_id(run.get("id")) != run_id:
                    raise VisibilityError("Artifact belongs to a different workflow run")
                if clock() >= deadline:
                    raise VisibilityError("Artifact visibility deadline reached")
                return {"artifact_name": name, "artifact_id": artifact_id, "run_id": run_id,
                        "attempts": attempts, "elapsed_seconds": round(clock() - started, 3),
                        "expected_id_checked": expected_id is not None, "expired": False,
                        "surfaces": ["Actions results ListArtifacts", "public artifact metadata"]}
        except RetryableError:
            pass
        remaining = deadline - clock()
        if remaining > 0:
            sleep(min(interval, remaining))
    raise VisibilityError("Artifact visibility deadline reached without the exact usable upload")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-name", required=True)
    parser.add_argument("--artifact-id", required=True)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--interval", type=float, default=3)
    args = parser.parse_args(argv)
    try:
        token = os.environ["ACTIONS_RUNTIME_TOKEN"]
        github_token = os.environ["GH_TOKEN"]
        scope = backend_scope(token)
        results_origin = https_origin(os.environ["ACTIONS_RESULTS_URL"])
        public_origin = https_origin(os.environ.get("GITHUB_API_URL", "https://api.github.com"))
        repo = os.environ["GITHUB_REPOSITORY"]
        if len(repo.split("/")) != 2 or any(not part or any(c not in
                "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-" for c in part)
                for part in repo.split("/")):
            raise VisibilityError("Invalid repository identity")
        result = wait_visible(
            lambda remaining: request_json(results_origin + RPC_PATH, token, remaining, body=scope),
            lambda identity, remaining: request_json(
                public_origin + "/repos/" + repo + "/actions/artifacts/" + str(identity),
                github_token, remaining, public=True),
            args.artifact_name, args.artifact_id, os.environ["GITHUB_RUN_ID"],
            timeout=args.timeout, interval=args.interval, scope=scope)
        print(json.dumps(result, sort_keys=True))
        return 0
    except KeyError:
        print("::error::Artifact visibility requires the local action runtime environment", file=sys.stderr)
    except VisibilityError as exc:
        print("::error::" + str(exc), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
