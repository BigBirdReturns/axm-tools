#!/usr/bin/env python3
"""Build the deterministic source kit and static evidence page from accepted local receipts."""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import html
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent
VERSION = "0.1.0"
ARCHIVE = f"research-data-exit-{VERSION}-source.zip"

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def esc(value):
    return html.escape(str(value))

def publish_evidence(receipt_path):
    source = json.loads(receipt_path.read_text(encoding="utf-8"))
    if not source.get("passed") or source.get("state") != "completed":
        raise ValueError("Publication requires completed passing native qualification.")
    if not source.get("runtime_source_unchanged"):
        raise ValueError("Publication requires unchanged, identified runtime sources.")
    for row in source["runtime_source"]:
        if sha((ROOT / row["path"]).read_bytes()) != row["sha256"]:
            raise ValueError("Runtime source changed after qualification: " + row["path"])
    if not source.get("owned_cluster_stopped") or not source.get("owned_reader_processes_stopped"):
        raise ValueError("Publication requires confirmed owned-process cleanup.")
    browser = source.get("browser", {})
    if not browser.get("passed"):
        raise ValueError("This published profile requires the actual browser qualification.")
    # Public evidence uses an explicit field projection. Private logs, connection
    # settings, database files, rejected-input copies and browser profiles stay out.
    keys = ["schema", "started_at", "completed_at", "fixture_sha256", "evidence_tier",
            "boundary", "limitations", "engines", "runtime_source", "runtime_source_unchanged", "browser_execution", "exchange", "source_build", "import",
            "receiving_analysis", "new_campaign_id", "backup", "source_inventory",
            "passed", "state", "owned_cluster_stopped", "owned_reader_processes_stopped"]
    public = {key: source[key] for key in keys if key in source}
    public["checks"] = source["checks"]
    public["transitions"] = [{key: row[key] for key in ("state", "observed_at")} for row in source["transitions"]]
    public["private_receipt_sha256"] = sha(receipt_path.read_bytes())
    public["projection_scope"] = "Complete check dispositions and accepted results; private runtime locations, credentials, rejected-input copies and process logs excluded."
    public_browser = {key: browser[key] for key in ("schema", "started_at", "completed_at", "browser", "node",
                      "passed", "default_browser_sandbox_preserved", "owned_browser_stopped", "pages", "screenshots") if key in browser}
    public_browser["checks"] = [{"name": row["name"], "passed": row["passed"]} for row in browser["checks"]]
    public_browser["runtime_error_count"] = len(browser.get("runtime_errors", []))
    public_browser["resource_failure_count"] = len(browser.get("resource_failures", []))
    public["browser"] = {"passed": public_browser["passed"], "browser": public_browser["browser"],
                         "checks": len(public_browser["checks"]), "receipt": "browser.json"}
    evidence = ROOT / "evidence"
    dump(evidence / "qualification.json", public)
    dump(evidence / "browser.json", public_browser)
    for original, target in [("INDEPENDENT-ORACLE.json", "independent-oracle.json"),
                             ("RECEIVING-QUERIES.json", "receiving-queries.json"),
                             ("RECEIVING-CATALOG.json", "receiving-catalog.json")]:
        value = json.loads((receipt_path.parent / original).read_text())
        dump(evidence / target, value)
    for name in ("desktop-receiver-analysis.png", "mobile-receiver-analysis.png"):
        src = receipt_path.parent / "browser" / name
        if not src.is_file():
            raise ValueError("Missing retained reader screenshot: " + name)
        shutil.copyfile(src, evidence / name)
    return public

def source_files():
    files = []
    allowed = {".py", ".cjs", ".md", ".css", ".json", ".html", ".js", ".png", ".svg", ".txt"}
    for name in ("transfer.py", "run_case.py", "qualify_controls.py", "reader_server.py",
                 "check_browser.cjs", "build_fixture.py", "build_release.py", "fixture.json",
                 "README.md", "FIXTURE.md", "LICENSE", "style.css"):
        p = ROOT / name
        if not p.is_file():
            raise ValueError("Required source file missing: " + name)
        files.append(p)
    for directory in ("sources", "reader", "evidence"):
        for p in sorted((ROOT / directory).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and (p.suffix in allowed or p.name == "LICENSE"):
                files.append(p)
    return sorted(set(files), key=lambda p: p.relative_to(ROOT).as_posix())

def build_archive(files):
    manifest = {"schema": "schism.research-data-exit-source/1", "version": VERSION,
                "files": [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p.read_bytes())} for p in files]}
    dump(ROOT / "SOURCE-MANIFEST.json", manifest)
    target = ROOT / "downloads" / ARCHIVE
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for p in files + [ROOT / "SOURCE-MANIFEST.json"]:
            name = f"research-data-exit-{VERSION}/" + p.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(name, (2026, 11, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            archive.writestr(info, p.read_bytes())
    release = {"schema": "schism.research-data-exit-release/1", "version": VERSION, "source_files": len(files),
               "archive": {"path": "downloads/" + ARCHIVE, "bytes": target.stat().st_size, "sha256": sha(target.read_bytes())},
               "source_manifest_sha256": sha((ROOT / "SOURCE-MANIFEST.json").read_bytes()),
               "fixture_sha256": sha((ROOT / "fixture.json").read_bytes()),
               "qualification_sha256": sha((ROOT / "evidence/qualification.json").read_bytes())}
    dump(ROOT / "RELEASE.json", release)
    (ROOT / "downloads/SHA256SUMS").write_text(release["archive"]["sha256"] + "  " + ARCHIVE + "\n")
    return release

def render(receipt, release):
    fixture = json.loads((ROOT / "fixture.json").read_text())
    queries = json.loads((ROOT / "evidence/receiving-queries.json").read_text())
    rows = queries["trajectory_summary"]
    sample_count = sum(row["sample_count"] for row in rows)
    controls = "".join("<li>" + esc(row["name"]) + "</li>" for row in receipt["checks"])
    table = "".join("<tr><th scope='row'>" + esc(row["object_id"]) + "</th>" +
                    "".join("<td class='numeric'>" + value + "</td>" for value in [
                        str(row["sample_count"]), f'{row["min_height_m"]:.6f}', f'{row["max_height_m"]:.6f}',
                        f'{row["final_height_m"]:.6f}', f'{row["support_height_m"]:.3f}', f'{row["final_residual_m"]:.3e}'])
                    + "</tr>" for row in rows)
    archive = release["archive"]
    date = receipt["completed_at"]
    engine = receipt["engines"]
    body = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><meta name="description" content="An executed SQLite to PostgreSQL transfer of retained research records, followed by new analysis after source withdrawal. Complete source, typed-data controls and receiving backup evidence.">
<title>Research data exit | SCHISM</title><link rel="stylesheet" href="style.css"></head>
<body><a class="skip" href="#main">Skip to evidence</a>
<header><a href="../">SCHISM</a><span>RESEARCH DATA EXIT / {VERSION}<br>RETAINED EXECUTION · 29 NOV 2026</span></header>
<main id="main"><section aria-labelledby="title"><div class="eyebrow">SQLite → PostgreSQL · Executed application data boundary</div>
<h1 id="title">Research continued in PostgreSQL after the source stopped.</h1>
<p class="lead">Existing research records moved into a different database engine. The receiver retained their source relationships, queried the recorded measurements, saved a new analysis and displayed it in the existing reader after the source endpoint became unavailable.</p>
<p class="scope">In-house execution · One Linux host · Actual retained research data</p>
<div class="links"><a class="button" href="{esc(archive['path'])}">Download complete source kit</a><a class="button secondary" href="evidence/qualification.json">Inspect the execution record</a><a href="README.md">Run and contract</a></div>
<div class="metrics"><div class="metric"><strong>25</strong><span>original source documents preserved</span></div><div class="metric"><strong>17</strong><span>complete documentary records</span></div><div class="metric"><strong>{sample_count:,}</strong><span>actual object-time samples</span></div><div class="metric"><strong>1</strong><span>new receiving-side analysis</span></div></div></section>
<section aria-labelledby="result"><h2 id="result">A change of data implementation, followed by useful work</h2><div class="grid">
<article class="card"><h3>Preserve the research</h3><p>Original JSON bytes retain their identities. Native tables retain citations, claims, terms, source bindings, objects, supports and recorded samples. Nulls, types, array order and units remain explicit.</p></article>
<article class="card"><h3>Continue at the receiver</h3><p>PostgreSQL calculates height ranges and final support clearance from its own tables. A restricted writer saves a source-bound rescoring record after the SQLite reader stops and its working database path is withdrawn.</p></article>
<article class="card"><h3>Read and recover</h3><p>The unchanged Research Studio browser displays the receiving catalogue and recorded playback. A native PostgreSQL backup restores the original records and the new analysis into a fresh database.</p></article>
</div></section>
<section aria-labelledby="analysis"><h2 id="analysis">The receiver's new analysis</h2>
<p>The query joins 146 saved samples per sphere to the exact executed scene. It calculates new summaries of archived data. The original experiment supplied the motion; this transfer executes zero new dynamics steps.</p>
<div class="table-wrap"><table><caption>Observed heights and final clearance in metres. Display values are rounded; the <a href="evidence/receiving-queries.json">complete query result</a> retains the calculated values.</caption><thead><tr><th>Object</th><th class="numeric">Samples</th><th class="numeric">Minimum Z</th><th class="numeric">Maximum Z</th><th class="numeric">Final Z</th><th class="numeric">Support Z</th><th class="numeric">Final clearance</th></tr></thead><tbody>{table}</tbody></table></div>
<p class="small">Clearance = final centre height − support height − original radius. The support join uses final X/Y and the actual executed geometry. Actual saved timestamps, beginning at 0.10000000000000007 s, remain unchanged.</p></section>
<section aria-labelledby="reader"><h2 id="reader">The existing reader, using the receiving database</h2><p>The newly written campaign appears alongside the retained research. Source inspection, search, refresh, recorded playback and desktop/mobile layouts ran against the PostgreSQL-backed HTTP reader.</p>
<a href="evidence/desktop-receiver-analysis.png"><img src="evidence/desktop-receiver-analysis.png" alt="Research Studio displaying the new PostgreSQL archived-data analysis after the original source stopped" style="display:block;width:100%;height:auto;border:1px solid #ccd6c9;border-radius:5px" loading="lazy"></a>
<p class="small">{esc(receipt['browser']['browser'])}; {receipt['browser']['checks']} browser checks. The <a href="evidence/mobile-receiver-analysis.png">mobile capture</a> and <a href="evidence/browser.json">browser receipt</a> retain their own identities.</p></section>
<section aria-labelledby="sequence"><h2 id="sequence">The observed transition</h2><div class="table-wrap"><table><thead><tr><th>State</th><th>Required observation</th></tr></thead><tbody>
<tr><th scope="row">Source accepted</th><td>SQLite serves the existing catalogue and executes the declared SQL queries.</td></tr>
<tr><th scope="row">Transfer accepted</th><td>The receiver checks the pinned exchange, source bytes, typed values and relationships, then matches the independently computed query answers.</td></tr>
<tr><th scope="row">Source withdrawn</th><td>The original process stops, its endpoint refuses connection and its working database path becomes unavailable. The source file remains retained for audit.</td></tr>
<tr><th scope="row">Receiver continues</th><td>A fresh reader process loads PostgreSQL. The restricted writer appends one new analysis while predecessor records remain intact.</td></tr>
<tr><th scope="row">Receiver recovers</th><td>A native backup restores both original data and receiving-side work. The receiving operator deliberately reapplies its role grants.</td></tr>
</tbody></table></div></section>
<section aria-labelledby="controls"><h2 id="controls">The checks include meaningful failures</h2><p>Malformed transfers must leave no partially imported schema and preserve the accepted receiving data. Distinct database logins enforce the observed reader/writer permissions. The source-file oracle independently calculates the scientific result.</p>
<details><summary>{len(receipt['checks'])} accepted native, protocol and integration checks</summary><div><ul class="check-list">{controls}</ul></div></details></section>
<section aria-labelledby="scope"><h2 id="scope">The claim remains at this boundary</h2><div class="notes">
<p><strong>Established here:</strong> this retained research corpus remains usable through SQLite-to-PostgreSQL storage substitution, with source-bound new work and recovery after measured withdrawal of the source service.</p>
<p><strong>Still open:</strong> an independent organisation maintaining the software, a transfer from a vendor-controlled production data layer, system-level supplier substitution, production scale and concurrency, negotiated rights and buyer economics. Those questions retain their separate acceptance criteria in the <a href="../blueprint/">supplier-control blueprint</a>.</p>
<p>One organisation controlled all roles on one host. Database owners remain trusted. The receiver shares the defined application model and authored transfer code with the source; its database engine and native SQL execution are different. The selected 25-document boundary preserves references to historical artifacts outside that selection.</p></div></section>
<section aria-labelledby="run"><h2 id="run">Reproduce the case locally</h2><p>Use an ordinary Linux account with Python 3.11+, PostgreSQL 18 server/client utilities, and an unused output directory. The browser profile also uses Node 22+ and Chrome or Chromium. The runner creates an isolated local cluster and stops its owned services when finished.</p>
<pre><code>python3 -B build_fixture.py --check
python3 -B run_case.py --output ../research-data-exit-run-001 \\
  --pg-bin /usr/lib/postgresql/18/bin --browser \\
  --chrome /usr/bin/google-chrome --node /usr/bin/node</code></pre>
<p>The source kit includes the original documents, exact copied reader, transfer implementation, independent controls, execution runner and retained evidence. The static public page uses no database service.</p></section>
<section aria-labelledby="records"><h2 id="records">Inspect the evidence and source</h2><div class="source-links">
<a href="evidence/qualification.json">Qualification and terminal states</a><a href="evidence/receiving-queries.json">Native receiving SQL results</a><a href="evidence/independent-oracle.json">Independent original-file calculation</a><a href="evidence/receiving-catalog.json">Continued research catalogue</a><a href="FIXTURE.md">Data boundary and source provenance</a><a href="SOURCE-MANIFEST.json">Complete source file identities</a><a href="evidence/browser.json">Actual browser qualification</a><a href="RELEASE.json">Release and download identity</a></div>
<p class="small" style="margin-top:20px">Accepted execution completed {esc(date)}. SQLite {esc(engine['sqlite'])}; {esc(engine['postgresql'])}; Python {esc(engine['python'])}. The authored source uses <a href="LICENSE">Apache-2.0</a>; quoted and linked third-party material retains its own rights.</p>
<p class="hash">Source ZIP: {archive['bytes']:,} bytes<br>SHA-256 {esc(archive['sha256'])}<br>Fixture SHA-256 {esc(release['fixture_sha256'])}</p></section>
</main><footer><nav><a href="../">SCHISM front door</a><a href="../blueprint/">Supplier-control blueprint</a><a href="../research-studio/">Research Studio 0.3.0</a><a href="../evidence.html">Evidence boundaries</a></nav><p>Historical experimental and documentary observations retain their original dates. This transfer supplies a new application-data result with its own scope and identity.</p></footer></body></html>
"""
    (ROOT / "index.html").write_text(body, encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    if args.receipt:
        receipt = publish_evidence(args.receipt.resolve())
    else:
        receipt = json.loads((ROOT / "evidence/qualification.json").read_text())
        if not receipt.get("passed"):
            raise ValueError("Passing retained evidence required.")
    for row in receipt["runtime_source"]:
        if sha((ROOT / row["path"]).read_bytes()) != row["sha256"]:
            raise ValueError("Current runtime differs from accepted qualification: " + row["path"])
    release = build_archive(source_files())
    render(receipt, release)
    print(json.dumps(release, indent=2))

if __name__ == "__main__":
    main()
