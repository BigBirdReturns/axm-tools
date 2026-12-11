#!/usr/bin/env python3
"""Pinned release gate for the complete Carbon continuation experience.

Native consequences have a separate independent verifier. This gate binds the
published spatial experience, actual portable download and external audience to
their retained release evidence. An owner-only deployment remains incomplete.
"""
import hashlib
import json
from pathlib import Path
import re
import sys


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    supplied = [Path(p) for p in sys.argv[1:]]
    reports = []
    for p in supplied:
        if p.suffix.lower() != ".json":
            continue
        try:
            value = json.loads(p.read_text(encoding="utf-8-sig"))
            if value.get("schema") == "axm.carbon-complete-delivery/1":
                reports.append((p, value))
        except (ValueError, OSError):
            continue
    assert len(reports) == 1, "The exact Carbon delivery record is required"
    owner, report = reports[0]
    assert report.get("source_checkpoint_sha256") == "7dc9b547ef7a64aa0b3d51276b6b436e0667a068f5c40fb0336046df749cd2ab", "Wrong source checkpoint"
    files = {}
    for item in report["artifacts"]:
        p = Path(item["path"])
        if not p.is_absolute():
            p = owner.parent / p
        assert p.is_file() and digest(p) == item["sha256"], "Missing or changed release artifact: " + item["role"]
        assert item["role"] not in files, "Duplicate artifact role"
        files[item["role"]] = p
    for role in ("carbon_receipt", "native_qualification", "browser_review", "portable_html", "portable_review", "publication", "external_access"):
        assert role in files, "Missing release evidence: " + role
    receipt = json.loads(files["carbon_receipt"].read_text(encoding="utf-8-sig"))
    assert receipt["summary"]["nativeContinuationComplete"] is True, "Native continuation remains open"
    browser = json.loads(files["browser_review"].read_text(encoding="utf-8-sig"))
    assert browser.get("passed") is True and {320, 390}.issubset(set(browser["mobile_widths"])), "Actual desktop and narrow browser review is required"
    assert browser.get("desktop_reviewed") is True and browser.get("carbon_stage_controls_executed") is True, "The connected Carbon experience has not been exercised"
    portable = json.loads(files["portable_review"].read_text(encoding="utf-8-sig"))
    assert portable.get("passed") is True and portable.get("actual_browser_download") is True, "The actual portable download is unqualified"
    assert portable["artifact_sha256"] == digest(files["portable_html"]), "Portable qualification refers to different bytes"
    text = files["portable_html"].read_text(encoding="utf-8")
    match = re.search(r'<script id="continuity-package" type="application/json">(.*?)</script>', text, re.S)
    assert match, "Portable document lacks its retained operation"
    packet = json.loads(match.group(1))
    assert packet.get("carbonExecution") == receipt, "Portable record dropped or changed the Carbon consequence"
    assert packet.get("branch") and packet.get("sources", {}).get("engine"), "Portable continuation is incomplete"
    publication = json.loads(files["publication"].read_text(encoding="utf-8-sig"))
    assert publication.get("status") == "succeeded" and publication.get("commit_sha") == report["site_commit"], "The verified Site revision is not published"
    assert publication.get("project_id") == "appgprj_6b1afcad03ac8191a7500959f3f1ac15", "Wrong Site publication"
    access = json.loads(files["external_access"].read_text(encoding="utf-8-sig"))
    assert access.get("authorized_audience") in ("public", "named_external_viewer"), "External audience authorization remains open"
    assert access.get("non_owner_access_verified") is True, "Brad's independent access remains unverified"
    assert access.get("site_commit") == report["site_commit"], "External review refers to another revision"
    print(json.dumps({"passed": True, "scope": "Complete spatial experience, actual portable download, published revision and verified external audience", "site_commit": report["site_commit"], "artifacts": len(files)}))


if __name__ == "__main__":
    try:
        main()
    except (AssertionError, KeyError, TypeError, ValueError, OSError) as error:
        print(json.dumps({"passed": False, "reason": str(error)}))
        sys.exit(1)
