#!/usr/bin/env python3
"""Render the public page deterministically from its reviewed records."""
from __future__ import annotations

import argparse
from datetime import date
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://github.com/BigBirdReturns/axm-tools/tree/main/schism/research-studio"
EVIDENCE_LABELS = {
    "reported_component_substitution": "Component substitution reported",
    "reported_integration": "Integration reported",
    "no_substitution_result_retrieved": "No substitution result retrieved",
}


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def as_list(value):
    return value if isinstance(value, list) else [value] if value is not None else []


def words(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value if value is not None else "")


def primary_link(url, label, css=""):
    parsed = urlparse(str(url))
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        raise ValueError(f"Expected an absolute HTTP(S) source URL: {url!r}")
    attr = f' class="{esc(css)}"' if css else ""
    return f'<a{attr} href="{esc(url)}" rel="noreferrer">{esc(label)}</a>'


def terms_for(vendor):
    value = vendor.get("terms", [])
    if isinstance(value, dict) and "records" in value:
        value = value["records"]
    return as_list(value)


def render_citations(vendor):
    labels = {"claim": "Claim source", "published_demonstration": "Published evidence",
              "terms": "Terms document", "terms_version_corroboration": "Alternate terms edition"}
    links = []
    for citation in vendor.get("public_citations", []):
        label = labels.get(citation.get("dimension"), "Source")
        if citation.get("source_level", "").startswith("primary") and citation.get("dimension") not in ("terms", "terms_version_corroboration"):
            label += " · primary account"
        links.append("<li>" + primary_link(citation["url"], label) + "</li>")
    return f'<details class="citation-list"><summary>Sources ({len(links)})</summary><ul>{"".join(links)}</ul></details>'


def render_vendor_rows(vendors):
    rows = []
    for vendor in vendors:
        terms = terms_for(vendor)
        terms_note = (f'<a class="terms-anchor" href="#terms-{esc(vendor["id"])}">Read the scoped terms ↓</a>'
                      if terms else '<span class="terms-unreviewed">Terms not reviewed in this release</span>')
        claim = "Openness or interoperability claim" if vendor["claim_class"] == "open-claim" else "Vertical-integration statement"
        evidence = EVIDENCE_LABELS.get(vendor["public_evidence_class"], vendor["public_evidence_class"])
        rows.append(f'''<tr id="{esc(vendor['id'])}"><th scope="row">{esc(vendor['name'])}{terms_note}</th>
<td><p>{esc(vendor['claim_scope'])}</p><span class="claim-type">{claim}</span></td>
<td><strong class="evidence-kind">{esc(evidence)}</strong><p>{esc(vendor['public_evidence_summary'])}</p>{render_citations(vendor)}</td></tr>''')
    return "\n".join(rows)


def render_terms(vendors):
    cards = []
    for vendor in vendors:
        for index, record in enumerate(terms_for(vendor)):
            card_id = f'terms-{vendor["id"]}' + (f'-{index + 1}' if index else "")
            exceptions = "".join(f"<li>{esc(item)}</li>" for item in as_list(record.get("exceptions")))
            sections = ", ".join(str(s) for s in as_list(record.get("sections")))
            corroboration = []
            for other in record.get("corroborating_documents", []):
                section_text = ", ".join(str(s) for s in as_list(other.get("sections")))
                corroboration.append(f'<p>{primary_link(other["source_url"], other.get("source_version", "Alternate official edition"))} · §§ {esc(section_text)}. {esc(other.get("note", ""))}</p>')
            cards.append(f'''<article class="term-card" id="{esc(card_id)}"><div class="term-top"><span class="tag">TERMS READ · {esc(record.get('reviewed_on', '2026-11-28'))}</span><a href="#{esc(vendor['id'])}">{esc(vendor['name'])} ↗</a></div>
<h3>{esc(record['controls'])}</h3><p class="term-summary">{esc(record['summary'])}</p>
<dl><dt>Applies to</dt><dd>{esc(record['applies_to'])}</dd><dt>Exceptions and retained rights</dt><dd><ul>{exceptions}</ul></dd><dt>Scope of this finding</dt><dd>{esc(record['limits'])}</dd></dl>
<div class="term-source">{primary_link(record['source_url'], record['document_title'] + ' ↗')}<p>Sections {esc(sections)}. {esc(record['source_version'])}.</p>{''.join(corroboration)}</div></article>''')
    return "\n".join(cards)


def render_events(vendors):
    cards = []
    for vendor in vendors:
        event = vendor.get("reported_event")
        if not event:
            continue
        sources = [s for s in vendor.get("public_citations", []) if s.get("dimension") == "published_demonstration"]
        primary = next((s for s in reversed(sources) if s.get("source_level", "").startswith("primary")), sources[-1] if sources else None)
        source = primary_link(primary["url"], "Read the participant account ↗", "text-link") if primary else ""
        cards.append(f'''<article><span class="tag">REPORT · {esc(event.get('report_date'))}</span><h3>{esc(vendor['name'])}</h3><p>{esc(event['participants'])}</p><p>{esc(event['boundary'])}</p>{source}</article>''')
    return "\n".join(cards)


def format_value(value):
    return format(value, ".7g") if isinstance(value, float) else words(value)


def render_experiment(record, version):
    if record is None:
        return '''<section id="experiment" class="section"><div class="eyebrow">DEVELOPMENT RECORD</div><h2>Public experiment awaiting its recorded output.</h2><p>The release build requires the actual experiment record and saved trajectory.</p></section>'''
    metrics = []
    for result in record.get("results", []):
        metrics.append(f'<div><strong>{esc(format_value(result["value"]))}<small>{esc(result.get("unit", ""))}</small></strong><span>{esc(result["label"])}</span><p>{esc(result.get("scope", ""))}</p></div>')
    commands = "\n".join(words(command) for command in as_list(record.get("setup_commands")))
    if commands:
        commands += "\n"
    commands += words(record["run_command"])
    linux_commands = "\n".join(words(command) for command in record.get("linux_commands", []))
    linux_block = (f'<details class="input-details"><summary>Linux commands</summary><pre><code>{esc(linux_commands)}</code></pre></details>'
                   if linux_commands else "")
    verification = record.get("verification", {})
    if isinstance(verification, dict):
        verification_text = verification.get("summary", verification.get("description", "See the included verification record for checks and tolerances."))
    else:
        verification_text = words(verification)
    inputs = "".join(f'<dt>{esc(key.replace("_", " "))}</dt><dd>{esc(words(value))}</dd>' for key, value in record.get("inputs", {}).items())
    sources = " · ".join(primary_link(source["url"], source["label"] + " ↗") for source in record.get("citations", []))
    return f'''<section id="experiment" class="section experiment-section" aria-labelledby="experiment-title">
<div class="section-heading"><div><div class="eyebrow">PUBLIC PHYSICS EXPERIMENT</div><h2 id="experiment-title">{esc(record['title'])}</h2></div><p>{esc(record['scope'])}</p></div>
<div class="experiment-grid"><div class="replay-panel"><div class="replay-heading"><span class="tag">SAVED TRAJECTORY · X/Z VIEW</span><label for="experiment-case">Case</label><select id="experiment-case" disabled><option>Loading recorded cases…</option></select></div>
<canvas id="experiment-canvas" width="900" height="440" aria-label="Recorded inert-object trajectory projected onto X and Z in metres. Use the case and playback controls to inspect saved samples.">This recorded trajectory uses canvas. Download the JSON record or run the included experiment to inspect every sample.</canvas>
<div class="replay-controls"><button id="experiment-play" type="button" disabled>Play</button><button id="experiment-reset" type="button" disabled>Reset</button><label class="sr-only" for="experiment-frame">Recorded sample</label><input id="experiment-frame" type="range" min="0" max="150" value="0" step="1" disabled><button id="experiment-next" type="button" aria-label="Next recorded sample" disabled>Next</button><output id="experiment-time">0.00 / 3.00 s</output></div>
<div class="object-inspector"><label for="experiment-object">Inspect object</label><select id="experiment-object" disabled><option>Loading…</option></select><output id="experiment-object-state">Recorded position awaiting data.</output></div>
<p id="experiment-state" class="replay-state" role="status">Loading the saved experiment record.</p><p class="replay-caption">Playback uses recorded coordinates. X is horizontal; Z is height; Y is projected out, so objects at different Y positions overlap in this view. Outlines preserve each radius. Run the included program to compute a new result.</p></div>
<div class="experiment-method"><h3>Method and provenance</h3><p>{esc(words(record['method']))}</p><h4>Source lineage</h4><p>{esc(words(record['source_lineage']))}</p><h4>Verification</h4><p>{esc(verification_text)}</p><a class="text-link" href="data/public-experiment.json">Inspect the full record + samples ↓</a></div></div>
<div class="experiment-metrics" aria-label="Recorded experiment results">{''.join(metrics)}</div>
<div class="experiment-recipe"><div><h3>Run the same declared case.</h3><p>Extract the source archive and open its <code>research-studio-{esc(version)}</code> folder. These commands install the declared runtime and compute the experiment locally.</p><details class="input-details"><summary>Declared inputs</summary><dl>{inputs}</dl></details><p class="experiment-sources">{sources}</p></div><div><pre><code>{esc(commands)}</code></pre>{linux_block}<p class="command-note">The JSON record contains the conditions, saved coordinates and measured checks for this published run.</p></div></div></section>'''


def implementation_link(link):
    kind = link.get("kind")
    url, label = link.get("url"), link.get("label", kind)
    if kind in {"source", "licence"}:
        return primary_link(url, label)
    parsed = urlparse(str(url))
    path = unquote(parsed.path)
    if kind != "evidence" or parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or not path.startswith("examples/") or ".." in path.split("/") or "\\" in path:
        raise ValueError("Implementation evidence links must identify relative files under examples/")
    return f'<a href="{esc(url)}">{esc(label)}</a>'


def implementation_records(document):
    if document is None:
        return []
    if not isinstance(document, dict) or document.get("schema") != "research-studio-upstream-implementations@1" or not isinstance(document.get("records"), list):
        raise ValueError("Unsupported upstream implementation document")
    seen = set()
    for record in document["records"]:
        if not isinstance(record, dict):
            raise ValueError("Upstream implementation record must be an object")
        for key in ("id", "name", "project", "implementation", "version", "source_commit", "scope"):
            if not isinstance(record.get(key), str) or not record[key].strip():
                raise ValueError(f"Upstream implementation requires {key}")
        if record["id"] in seen:
            raise ValueError("Upstream implementation IDs must be unique")
        seen.add(record["id"])
        if record.get("state") not in {"executed_passive", "source_only"}:
            raise ValueError("Upstream implementation requires an exact execution state")
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", record["source_commit"]):
            raise ValueError("Upstream implementation requires a full source revision")
        if not isinstance(record.get("observations"), list) or any(not isinstance(item, str) for item in record["observations"]):
            raise ValueError("Upstream implementation observations must be strings")
        links = record.get("links", [])
        if not isinstance(links, list) or any(not isinstance(link, dict) for link in links):
            raise ValueError("Upstream implementation links must be objects")
        for link in links:
            implementation_link(link)
        if not {"source", "licence"}.issubset({link.get("kind") for link in links}):
            raise ValueError("Upstream implementation requires primary source and licence links")
        if record["state"] == "executed_passive":
            if not isinstance(record.get("artifact_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", record["artifact_sha256"]):
                raise ValueError("Passive execution requires an artifact SHA256")
            if not isinstance(record.get("invocation_id"), str) or not record["invocation_id"].strip():
                raise ValueError("Passive execution requires an invocation identity")
            if not isinstance(record.get("verifier_disposition"), dict) or record["verifier_disposition"].get("passed") is not True:
                raise ValueError("Passive execution requires a passing verifier disposition")
            if not any(link.get("kind") == "evidence" for link in links):
                raise ValueError("Passive execution requires a relative evidence link")
        elif any(record.get(key) is not None for key in ("execution_source_ref", "verifier_disposition", "artifact_sha256", "invocation_id")):
            raise ValueError("Source-only record cannot claim an execution identity or disposition")
    return document["records"]


def render_implementations(document):
    records = implementation_records(document)
    if not records:
        return ""
    cards = []
    for record in records:
        executed = record["state"] == "executed_passive"
        label = "PASSIVE EXECUTION RECORDED" if executed else "SOURCE INSPECTION ONLY"
        observations = "".join(f'<li>{esc(item)}</li>' for item in record["observations"])
        links = " · ".join(implementation_link(link) for link in record.get("links", []))
        identity = [("Implementation", record["implementation"]), ("Version", record["version"]), ("Source revision", record["source_commit"])]
        identity.extend((label, record[key]) for label, key in (("Artifact SHA-256", "artifact_sha256"), ("Invocation", "invocation_id"), ("Build", "build"), ("Runtime", "runtime")) if record.get(key) is not None)
        details = "".join(f'<dt>{esc(label)}</dt><dd>{esc(words(value))}</dd>' for label, value in identity)
        limits = "".join(f'<li>{esc(words(item))}</li>' for item in as_list(record.get("limits")))
        disposition = record.get("verifier_disposition", {})
        counts = (disposition.get("checks_passed"), disposition.get("checks_total"))
        verdict = f'{counts[0]} / {counts[1]} verifier checks passed' if all(type(value) is int for value in counts) else "Recorded verifier passed"
        cards.append(f'''<article class="upstream-card" data-implementation-id="{esc(record['id'])}"><div class="upstream-top"><span class="tag">{label}</span><span>{esc(record['project'])}</span></div><h3>{esc(record['name'])}</h3><p class="upstream-scope">{esc(record['scope'])}</p><ul class="upstream-observations">{observations}</ul>{f'<p class="upstream-verdict">{esc(verdict)}</p>' if executed else ''}<p class="upstream-links">{links}</p><details class="upstream-details"><summary>Build, runtime and limits</summary><dl>{details}</dl>{f'<h4>Limits</h4><ul>{limits}</ul>' if limits else ''}</details></article>''')
    return f'''<section id="software-execution" class="section upstream-section" aria-labelledby="upstream-title"><div class="section-heading"><div><div class="eyebrow">IDENTIFIED UPSTREAM SOFTWARE</div><h2 id="upstream-title">Software execution</h2></div><p>Each record names its implementation, source revision and observation scope. Execution evidence belongs to that upstream software; the seventeen-vendor documentary cohort retains its own findings.</p></div><div class="upstream-grid">{''.join(cards)}</div><p class="upstream-record-link"><a href="data/upstream-implementations.json">Read the implementation records ↓</a></p></section>'''


def render_independent_review(record):
    if record is None:
        return ""
    if not isinstance(record, dict) or record.get("schema") != "schism.reproduction-review/1" or record.get("evidence_class") != "in_house_reviewer_report":
        raise ValueError("In-house review must retain its in-house reviewer-report evidence class")
    rows = []
    for run in record.get("reported_runs", []):
        checks = f'{run.get("checks_passed_reported", "Unspecified")} / {run.get("checks_total_reported", "Unspecified")}'
        match = "Reported identical" if run.get("result_matches_published_reported") is True else "Match unspecified"
        negative = run.get("negative_control", {})
        rejection = "Reported rejected" if negative.get("rejected_reported") is True else "Rejection unspecified"
        if type(negative.get("failed_checks_reported")) is int:
            rejection += f' · {negative["failed_checks_reported"]} checks'
        first_use = '<span class="review-first-use">First use for this experiment reported</span>' if run.get("first_use_for_this_experiment_reported") is True else ""
        rows.append(f'<tr><th scope="row">{esc(run.get("recipient", run.get("system", "Recipient")))}{first_use}</th><td>{esc(run.get("system", ""))} · Python {esc(run.get("python", "Unspecified"))}</td><td>{esc(checks)}</td><td>{esc(match)}</td><td>{esc(rejection)}</td></tr>')
    source, release = record.get("review_source", {}), record.get("release_under_review", {})
    baseline = record.get("published_result_reference", {})
    baseline_link = primary_link(baseline["url"], "Published result reference ↗") if baseline.get("url") else ""
    return f'''<section id="independent-review" class="section independent-review" aria-labelledby="review-title"><div class="section-heading"><div><div class="eyebrow">IN-HOUSE REVIEWER REPORT · {esc(record.get('reviewed_on', ''))}</div><h2 id="review-title">{esc(record.get('title', 'In-house repetition report'))}</h2></div><p>{esc(record.get('summary', ''))}</p></div><div class="review-table-wrap" role="region" aria-label="Reviewer-reported reproductions" tabindex="0"><table class="review-table"><thead><tr><th scope="col">Recipient</th><th scope="col">Reported runtime</th><th scope="col">Checks reported</th><th scope="col">Result reported</th><th scope="col">Altered-result control</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p class="review-boundary">{esc(source.get('source_boundary', 'See the retained review for its evidence boundary.'))}</p><details class="upstream-details"><summary>Review attribution and release identity</summary><p>{esc(source.get('reviewer_relationship', ''))}</p><dl><dt>Release reviewed</dt><dd>{esc(release.get('version', ''))}</dd><dt>Source revision</dt><dd>{esc(release.get('source_commit', ''))}</dd><dt>Archive SHA-256</dt><dd>{esc(release.get('archive_sha256', ''))}</dd><dt>Written-review SHA-256</dt><dd>{esc(source.get('sha256', ''))}</dd></dl><p>{esc(record.get('interpretation', ''))}</p></details><p class="upstream-record-link"><a href="data/independent-review.json">Read the corrected in-house report ↓</a>{' · ' + baseline_link if baseline_link else ''}</p></section>'''


def owned_path(value):
    """Accept only canonical public artifact paths in the declared local areas."""
    if not isinstance(value, str) or not value:
        raise ValueError("Owned workflow link requires a local artifact path")
    parsed = urlparse(value)
    decoded = unquote(value)
    parts = value.split("/")
    if (parsed.scheme or parsed.netloc or parsed.params or parsed.query or parsed.fragment
            or decoded != value or "\\" in value
            or any(part in ("", ".", "..") for part in parts)
            or parts[0] not in {"examples", "data"}):
        raise ValueError("Owned workflow links must be safe relative examples/ or data/ paths")
    return value


def owned_tables(tables):
    if tables is None:
        return ""
    if not isinstance(tables, list):
        raise ValueError("Owned result tables must be a list")
    rendered = []
    for table in tables:
        if not isinstance(table, dict) or not isinstance(table.get("title"), str) or not isinstance(table.get("scope"), str):
            raise ValueError("Owned result table requires title and scope")
        columns, rows = table.get("columns"), table.get("rows")
        if not isinstance(columns, list) or not columns or not isinstance(rows, list):
            raise ValueError("Owned result table requires columns and rows")
        keys = [column.get("key") for column in columns if isinstance(column, dict)]
        if len(keys) != len(columns) or len(set(keys)) != len(keys) or any(not isinstance(k, str) for k in keys):
            raise ValueError("Owned result table columns must be unique")
        if any(not isinstance(column.get("label"), str) for column in columns):
            raise ValueError("Owned result table column requires a label")
        body = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(keys):
                raise ValueError("Owned result table rows must match columns")
            if any(value is not None and not isinstance(value, (str, bool, int, float)) for value in row.values()):
                raise ValueError("Owned result table cells must be scalar")
            cells = "".join((f'<th scope="row">{esc(words(row[key]))}</th>' if index == 0
                             else f'<td>{esc(words(row[key]))}</td>')
                            for index, key in enumerate(keys))
            body.append("<tr>" + cells + "</tr>")
        headers = "".join(f'<th scope="col">{esc(column["label"])}</th>' for column in columns)
        rendered.append(f'<section class="owned-comparison"><p class="owned-table-scope">{esc(table["scope"])}</p>'
                        f'<div class="owned-table-scroll" role="region" aria-label="{esc(table["title"])}" tabindex="0">'
                        f'<table class="owned-table"><caption>{esc(table["title"])}</caption>'
                        f'<thead><tr>{headers}</tr></thead><tbody>{"".join(body)}</tbody></table></div></section>')
    return "".join(rendered)


def owned_stages(record):
    stages = record.get("stages")
    if stages is None:
        return ""
    if not isinstance(stages, list):
        raise ValueError("Owned continuation stages must be a list")
    rows = []
    for stage in stages:
        if not isinstance(stage, dict) or any(key not in stage for key in
                ("stage", "system", "start_s", "end_s", "integration_steps")):
            raise ValueError("Owned continuation stage is incomplete")
        if any(not isinstance(stage[key], (int, float)) or isinstance(stage[key], bool)
               for key in ("start_s", "end_s")):
            raise ValueError("Owned continuation stage times must be numeric")
        if not isinstance(stage["integration_steps"], int) or isinstance(stage["integration_steps"], bool) or stage["integration_steps"] < 0:
            raise ValueError("Owned continuation stage steps must be nonnegative integers")
        rows.append({"stage": stage["stage"], "system": stage["system"],
                     "start_s": stage["start_s"], "end_s": stage["end_s"],
                     "integration_steps": stage["integration_steps"]})
    return owned_tables([{"title": "Observed native execution stages",
                          "scope": "Producer, receiver and comparison reference retain separate execution roles.",
                          "columns": [{"key": key, "label": label} for key, label in (
                              ("stage", "Stage"), ("system", "System"),
                              ("start_s", "Start (s)"), ("end_s", "End (s)"),
                              ("integration_steps", "Integration steps"))], "rows": rows}])


def render_owned_record(record, section_id, eyebrow, record_path):
    if record is None:
        return ""
    if not isinstance(record, dict) or any(not isinstance(record.get(key), str) or not record[key].strip()
                                           for key in ("schema", "id", "title", "status", "scope")):
        raise ValueError("Owned result requires schema, identity, title, status and scope")
    if record["status"].lower().replace("-", "_").replace(" ", "_") in {"pending", "queued", "running", "submitted", "in_progress"}:
        raise ValueError("Owned result must describe a terminal observed outcome")
    json.dumps(record, allow_nan=False)
    metrics = record.get("metrics")
    if not isinstance(metrics, list):
        raise ValueError("Owned result requires scoped metrics")
    metric_rows = []
    for metric in metrics:
        if not isinstance(metric, dict) or any(key not in metric for key in ("label", "value", "scope")):
            raise ValueError("Owned metric requires label, value and scope")
        value = words(metric["value"]) + (" " + str(metric["unit"]) if metric.get("unit") else "")
        metric_rows.append(f'<tr><th scope="row">{esc(metric["label"])}</th><td>{esc(value)}</td><td>{esc(metric["scope"])}</td></tr>')
    metric_table = ('<div class="owned-table-scroll" role="region" aria-label="Observed result measures" tabindex="0">'
                    '<table class="owned-table owned-metrics"><thead><tr><th scope="col">Observed measure</th>'
                    '<th scope="col">Value</th><th scope="col">Scope</th></tr></thead><tbody>'
                    + "".join(metric_rows) + '</tbody></table></div>')
    commands = record.get("commands")
    if not isinstance(commands, dict) or set(commands) != {"windows", "linux"}:
        raise ValueError("Owned result requires explicit Windows and Linux commands")
    command_panels = []
    for key, label in (("windows", "Windows"), ("linux", "Linux")):
        lines = commands[key]
        if not isinstance(lines, list) or not lines or any(not isinstance(line, str) for line in lines):
            raise ValueError("Owned workflow commands must be nonempty string lists")
        command_panels.append(f'<section class="owned-command"><h3>{label}</h3><pre><code>{esc(chr(10).join(lines))}</code></pre></section>')
    links = []
    for link in record.get("links", []):
        links.append(f'<a href="{esc(owned_path(link["path"]))}">{esc(link["label"])} ↗</a>')
    artifacts = []
    for artifact in record.get("artifacts", []):
        checksum = artifact.get("sha256")
        if not isinstance(checksum, str) or not re.fullmatch(r"[a-f0-9]{64}", checksum):
            raise ValueError("Owned artifact requires an exact SHA-256")
        artifacts.append(f'<li><a href="{esc(owned_path(artifact["path"]))}">{esc(artifact["label"])} ↗</a>'
                         f'<code>{esc(checksum)}</code></li>')
    artifact_html = ('<details class="owned-artifacts"><summary>Native artifacts and exact identities</summary><ul>'
                     + "".join(artifacts) + '</ul></details>') if artifacts else ""
    notes = record.get("notes", [])
    if not isinstance(notes, list) or any(not isinstance(note, str) for note in notes):
        raise ValueError("Owned result notes must be strings")
    notes_html = '<ul class="owned-notes">' + "".join(f"<li>{esc(note)}</li>" for note in notes) + '</ul>' if notes else ""
    change_html = ""
    change = record.get("input_change")
    if change is not None:
        if not isinstance(change, dict) or any(key not in change for key in
                ("description", "before_m", "after_m", "observed_height_shift_m")):
            raise ValueError("Owned continuation input change is incomplete")
        change_html = (f'<section class="owned-input-change"><h3>Changed input, observed result</h3><p>{esc(change["description"])}</p>'
                       f'<dl><dt>Original input</dt><dd>{esc(change["before_m"])} m</dd>'
                       f'<dt>Changed input</dt><dd>{esc(change["after_m"])} m</dd>'
                       f'<dt>Observed height shift</dt><dd>{esc(change["observed_height_shift_m"])} m</dd></dl></section>')
    record_link = f'<a href="{esc(owned_path(record_path))}">Read the result record ↓</a>'
    return (f'<section id="{esc(section_id)}" class="section owned-workflow" aria-labelledby="{esc(section_id)}-title">'
            f'<div class="section-heading"><div><div class="eyebrow">{esc(eyebrow)}</div>'
            f'<h2 id="{esc(section_id)}-title">{esc(record["title"])}</h2></div><p>{esc(record["scope"])}</p></div>'
            f'<p class="owned-status"><span class="tag">{esc(record["status"])}</span></p>'
            + change_html + owned_stages(record) + metric_table + owned_tables(record.get("tables")) + notes_html
            + '<div class="owned-commands">' + "".join(command_panels) + '</div>' + artifact_html
            + '<p class="owned-links">' + " · ".join([record_link] + links) + '</p></section>')


def owned_hero(record):
    if record is None:
        return ('<aside class="research-result workflow-result" aria-label="Local experiment workflow">'
                '<div class="panel-cap">EDITABLE INPUTS · NATIVE STATE · LOCAL RECEIVER</div>'
                '<div class="result-copy"><h2>Run, checkpoint, continue.</h2>'
                '<p>Use the supplied experiment and receiver code with your own local files.</p></div></aside>')
    stages = record.get("stages", [])
    items = "".join(f'<li><strong>{esc(stage["stage"])}</strong><span>{esc(stage["system"])} · '
                    f'{esc(stage["start_s"])}–{esc(stage["end_s"])} s · '
                    f'{esc(stage["integration_steps"])} integration steps</span></li>' for stage in stages)
    return ('<aside class="research-result workflow-result" aria-label="Observed native continuation">'
            '<div class="panel-cap">OBSERVED NATIVE STATE CONTINUATION</div>'
            f'<div class="result-copy"><h2>{esc(record["title"])}</h2><ol class="workflow-stages">{items}</ol>'
            '<p class="result-qualifier">The retained record identifies each input, native state and receiving computation.</p></div></aside>')


def build(findings, experiment, version, implementations=None, independent_review=None,
          retained_records=None, continuation=None):
    vendors = findings["vendors"]
    counts = findings["counts"]
    if len({v["id"] for v in vendors}) != len(vendors):
        raise ValueError("Vendor IDs must be unique")
    expected = {
        "vendor_records": len(vendors),
        "openness_claim_records": sum(v["claim_class"] == "open-claim" for v in vendors),
        "reported_component_substitution_records": sum(v["public_evidence_class"] == "reported_component_substitution" for v in vendors),
    }
    for key, value in expected.items():
        if counts[key] != value:
            raise ValueError(f"Finding count {key} disagrees with records")
    reviewed = date.fromisoformat(findings["review_date_local"]).strftime("%d %B %Y").lstrip("0")
    n, claims, swaps = (counts[k] for k in ("vendor_records", "openness_claim_records", "reported_component_substitution_records"))
    archive = f"downloads/research-studio-{version}-source.zip"
    upstream = render_implementations(implementations)
    upstream_nav = '<a href="#software-execution">Software execution</a>' if upstream else ""
    retained_section = render_owned_record(retained_records, "retained-records", "RERUN RETAINED RECORDS", "data/retained-records.json")
    continuation_section = render_owned_record(continuation, "continuation", "RUN · CHECKPOINT · CONTINUE", "data/continuation-experiment.json")
    owned_nav = ('<a href="#continuation">Continue an experiment</a>' if continuation_section else "") + ('<a href="#retained-records">Retained records</a>' if retained_section else "")
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Research Studio: run a local experiment, retain native simulation state and continue on another machine with editable inputs, source and inspectable results."><meta name="theme-color" content="#142c35"><title>Research Studio · SCHISM</title><link rel="stylesheet" href="base.css"><link rel="stylesheet" href="public.css"><script defer src="public-experiment.js"></script></head>
<body class="research-public"><a class="skip-link" href="#main">Skip to content</a><header class="masthead"><a class="wordmark" href="../">SCHISM <span>/</span> RESEARCH STUDIO</a><nav aria-label="Main navigation">{owned_nav}<a href="#experiment">Contact bench</a>{upstream_nav}<a href="#terms">Terms</a><a href="#ledger">Vendor ledger</a><a href="{SOURCE_URL}">Source ↗</a></nav></header>
<main id="main"><section class="hero"><div class="hero-copy"><div class="eyebrow">OPEN-SOURCE RESEARCH STUDIO · {esc(version)}</div><h1>Run an experiment.<br>Carry its state forward.</h1><p class="lead">Run local physics, retain native simulation state and continue it on another machine. The complete source includes editable inputs, producers, receivers and verification. Recorded School and PX4 cases remain available alongside the underlying vendor research.</p><div class="actions"><a class="button primary" href="{archive}">Download complete source <span>↓</span></a><a class="button secondary" href="#{'continuation' if continuation_section else 'experiment'}">Run, checkpoint, continue <span>↓</span></a></div><p class="release-line">Apache-2.0 project source · Local execution · Editable inputs and retained results</p></div>{owned_hero(continuation)}</section>
{continuation_section}
{retained_section}
{render_experiment(experiment, version)}
{upstream}
{render_independent_review(independent_review)}
<section id="terms" class="section terms-section" aria-labelledby="terms-title"><div class="section-heading"><div><div class="eyebrow">FOUR PRIMARY DOCUMENT READINGS</div><h2 id="terms-title">What the terms control</h2></div><p>SDK compatibility, benchmark disclosure, commercial distribution and data retrieval carry different conditions. Read each restriction with its named object, explicit exceptions and source. Applicability depends on the actual agreement and implementation.</p></div><div class="terms-grid">{render_terms(vendors)}</div></section>
<section id="ledger" class="section"><div class="section-heading"><div><div class="eyebrow">THE FINDING AND ITS SOURCES</div><h2>Read each claim at its stated scope.</h2></div><p>Openness covers interfaces, platform independence, payload protocols, manufacturing and customer IP. The {claims} claims have these specific scopes. Local execution of vendor implementations remains unestablished by this documentary record.</p></div><div class="ledger-summary"><div class="research-counts"><div><strong>{n}</strong><span>vendor records</span></div><div><strong>{claims}</strong><span>openness claims</span></div><div><strong>{swaps}</strong><span>vendors with substitution evidence</span></div></div><h3>The reported substitutions reach mission autonomy.</h3><p>The reviewed record contains no demonstrated substitution below that layer. {counts['reported_integration_records']} vendor records carry integration reports; {counts['no_substitution_result_retrieved_records']} have no retrieved substitution result. These counts describe external vendor records and retain their documentary scope.</p></div><div class="ledger-wrap" role="region" aria-label="Seventeen-vendor documentary ledger" tabindex="0"><table class="public-ledger"><thead><tr><th scope="col">Vendor</th><th scope="col">Claim scope</th><th scope="col">Published evidence</th></tr></thead><tbody>{render_vendor_rows(vendors)}</tbody></table></div><div class="ledger-notes"><p><strong>Review:</strong> {reviewed} Pacific. The original review used at most eight searches and eight page reads per vendor. This release adds four scoped terms readings and corrected Dunedain attribution. An unretrieved result remains a finding about that bounded review.</p><p><strong>Classification:</strong> substitution means a reported component change; integration means components worked together in the reported account. Castelion and Saronic supplied vertical-integration statements, a separate property from interface access.</p><p><a href="examples/documentary/findings.json">Findings and public citations as JSON ↓</a> · <a href="examples/documentary/SHA256SUMS">Fixture checksum</a></p></div></section>
<section class="section" aria-labelledby="events-title"><div class="section-heading"><div><div class="eyebrow">REPORTED SUBSTITUTIONS</div><h2 id="events-title">Preserve the participant and the layer.</h2></div><p>These three vendor records lead with different events. Shield AI also appears in Anduril’s event. Each account supports its stated substitution and retains the reporting participant’s attribution.</p></div><div class="event-grid">{render_events(vendors)}</div></section>
<section id="run" class="section run-section"><div><div class="eyebrow">RUN THE DOCUMENTARY READER</div><h2>Take the record with you.</h2><p>From the extracted <code>research-studio-{esc(version)}</code> folder, run the command shown here. It builds a fresh catalog from the included public findings, verifies the included source bytes and opens a local reader at <code>http://127.0.0.1:8375/</code>. Select <strong>Vendor access</strong> to inspect the aggregate and each vendor.</p><p>Python 3.11 or newer supplies everything the documentary reader needs. It reads the bundled records locally; the cited websites remain the sources for the underlying claims.</p><p><a class="text-link" href="examples/documentary/README.md">Documentary sample instructions ↗</a> · <a class="text-link" href="README.md">Release instructions ↗</a></p></div><div><pre><code>python examples/documentary/run.py --port 8375</code></pre><div class="command-note"><h3>Verify the included record</h3><pre><code>python examples/documentary/run.py --check-only</code></pre><p>Use <code>--output PATH</code> to retain its catalog and receipt in a chosen directory.</p></div><p><a href="downloads/SHA256SUMS">Archive checksum</a> · <a href="LICENSE">Apache-2.0 licence</a></p></div></section>
<section class="section release-scope"><div class="eyebrow">RELEASE {esc(version)}</div><h2>A public experiment and a traceable record.</h2><div class="scope-grid"><div><h3>New public computation</h3><p>The inert-object bench publishes its authored scene, declared runtime, code, numerical checks and sampled trajectory. Its result describes that experiment.</p></div><div><h3>Vendor documentary findings</h3><p>The ledger preserves external claims and reported evidence for {n} vendors. Four terms readings carry their specific restrictions, exceptions and document boundaries.</p></div><div><h3>Retained research history</h3><p>The wider program retains separate campaigns and the earlier room reproduction. Their sources and execution records remain distinct from this new public case.</p></div></div><p><a href="QUALIFICATION.md">Qualification record</a> · <a href="{SOURCE_URL}">Browse the source</a> · <a href="../SCHISM-v1.2-offline.html">SCHISM dossier</a></p></section>
</main><footer><a class="wordmark" href="../">AXM <span>/</span> SCHISM</a><p>Independent research and software by Jonathan Sandhu. Source review and experiment scope recorded above.</p><a href="{archive}">Source + experiment ↓</a></footer></body></html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--findings", type=Path, default=ROOT / "examples/documentary/findings.json")
    parser.add_argument("--experiment", type=Path, default=ROOT / "data/public-experiment.json")
    parser.add_argument("--implementations", type=Path, default=ROOT / "data/upstream-implementations.json")
    parser.add_argument("--independent-review", type=Path, default=ROOT / "data/independent-review.json")
    parser.add_argument("--retained-records", type=Path, default=ROOT / "data/retained-records.json")
    parser.add_argument("--continuation", type=Path, default=ROOT / "data/continuation-experiment.json")
    parser.add_argument("--output", type=Path, default=ROOT / "index.html")
    parser.add_argument("--version", default=json.loads((ROOT / "app/schism.json").read_text(encoding="utf-8"))["version"])
    parser.add_argument("--require-experiment", action="store_true")
    parser.add_argument("--require-owned-workflows", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    findings = json.loads(args.findings.read_text(encoding="utf-8"))
    experiment = json.loads(args.experiment.read_text(encoding="utf-8")) if args.experiment.is_file() else None
    implementations = json.loads(args.implementations.read_text(encoding="utf-8")) if args.implementations.is_file() else None
    independent_review = json.loads(args.independent_review.read_text(encoding="utf-8")) if args.independent_review.is_file() else None
    retained_records = json.loads(args.retained_records.read_text(encoding="utf-8")) if args.retained_records.is_file() else None
    continuation = json.loads(args.continuation.read_text(encoding="utf-8")) if args.continuation.is_file() else None
    if args.require_owned_workflows and (retained_records is None or continuation is None):
        parser.error("Release requires actual retained-record and native-continuation results")
    if args.require_experiment:
        if not experiment or not experiment.get("cases") or not experiment.get("run_command"):
            parser.error("Release page requires an actual experiment record, cases and run command")
        if sum(bool(terms_for(vendor)) for vendor in findings["vendors"]) < 4:
            parser.error("Release page requires all four reviewed terms records")
    output = build(findings, experiment, args.version, implementations, independent_review, retained_records, continuation)
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != output:
            parser.error("Public page differs from its declared source records; rebuild it")
        print(f"Verified {args.output.name}: deterministic page matches its records")
    else:
        args.output.write_text(output, encoding="utf-8", newline="\n")
        print(f"Built {args.output.name}: {len(findings['vendors'])} vendors, {sum(bool(terms_for(v)) for v in findings['vendors'])} terms readings, experiment {'included' if experiment else 'awaiting record'}")


if __name__ == "__main__":
    main()
