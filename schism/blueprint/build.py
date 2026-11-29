#!/usr/bin/env python3
"""Build the dated public supplier-control analysis from its source-bound records."""
from pathlib import Path
import argparse
import html
import json

ROOT = Path(__file__).resolve().parent
EVIDENCE = "evidence/successor-publisher-20261129/"

def esc(value):
    return html.escape(str(value), quote=True)

def paragraphs(items):
    return "".join(f"<p>{esc(item)}</p>" for item in items)

def render(data, successor):
    sources = {item["id"]: item for item in data["sources"]}
    def citations(ids):
        for source_id in ids:
            if source_id not in sources:
                raise ValueError(f"Unknown source {source_id}")
        return '<p class="citations" aria-label="Sources">' + " ".join(
            f'<a href="#source-{esc(source_id.lower())}">{esc(source_id)}</a>' for source_id in ids
        ) + "</p>"

    area_cards = []
    area_navigation = []
    for number, area in enumerate(data["six_areas"], 1):
        label = "Application evidence only" if area["evidence_status"] == "partial" else "Original scope untested"
        area_navigation.append(f'<a href="#area-{esc(area["id"])}"><span>0{number}</span>{esc(area["label"])}</a>')
        area_cards.append(f'''<article class="area" id="area-{esc(area["id"])}">
<div class="area-heading"><span class="area-number">0{number}</span><div><h3>{esc(area["label"])}</h3><p class="status">{label}</p></div></div>
<p class="question">{esc(area["ownership_question"])}</p>
<dl class="evidence-pair"><div><dt>Evidence held</dt><dd>{esc(area["current_evidence"])}</dd></div>
<div><dt>Original scope still open</dt><dd>{esc(area["missing_evidence"])}</dd></div></dl>
<details><summary>Acceptance question, vendor evidence and original headings</summary>
<div class="detail-body"><h4>Acceptance question</h4><p>{esc(area["acceptance_question"])}</p>
<h4>Vendor evidence</h4><p>{esc(area["external_vendor_evidence"])}</p>
<h4>June dossier trace</h4><p>{esc("; ".join(area["original_sections"]))}</p></div></details>{citations(area["sources"])}</article>''')

    dependency_rows = "".join(f'''<tr><th scope="row">{esc(row["label"])}</th><td>{esc(row["dependency"])}</td><td>{esc(row["customer_right"])}</td><td>{esc(row["status"])}{citations(row["sources"])}</td></tr>''' for row in data["dependency_map"]["nodes"])
    context = "".join(f'''<article class="context-row"><div><span class="overline">{esc(row["evidence_type"])}</span><h3>{esc({"common-baseline":"The shared baseline","applications":"Applications above the baseline","commercial-scale":"The October contract award","developer-control":"The developer licence","economic-inference":"The economic proposition"}.get(row["id"], row["id"]))}</h3></div><div><p>{esc(row["claim"])}</p><p class="boundary">{esc(row["boundary"])}</p>{citations(row["sources"])}</div></article>''' for row in data["anduril_context"])

    contract_cards = "".join(f'''<article class="rights-card"><h3>{esc(row["topic"])}</h3><p>{esc(row["question"])}</p><details><summary>Requested record and acceptance boundary</summary><div class="detail-body"><h4>Requested record</h4><p>{esc(row["requested_record"])}</p><h4>Boundary</h4><p>{esc(row["acceptance_boundary"])}</p></div></details>{citations(row["sources"])}</article>''' for row in data["contract_questions"])
    ledger_rows = "".join(f'''<tr><th scope="row">{esc(row["claim"])}</th><td><strong>{esc(row["status"])}</strong><p>{esc(row["scope"])}</p></td><td>{esc(row["limit"])}{citations(row["sources"])}</td></tr>''' for row in data["evidence_ledger"])
    terminal_rows = "".join(f'''<li><div><h3>{esc(row["label"])}</h3><p>{esc(row["required_evidence"])}</p></div><span class="open-state">{esc(row["status"])}</span></li>''' for row in data["terminal_conditions"])
    source_rows = "".join(f'''<li id="source-{esc(row["id"].lower())}"><span class="source-id">{esc(row["id"])}</span><div><h3><a href="{esc(row["url"])}">{esc(row["title"])} ↗</a></h3><p class="source-meta">{esc(row["publisher"])} · {esc(row["kind"])}{(" · " + esc(row["date"])) if row.get("date") else ""}</p><p>{esc(row["supports"])}</p><p class="boundary">{esc(row["boundary"])}</p></div></li>''' for row in data["sources"])
    glossary = "".join(f'<div><dt>{esc(row["term"])}</dt><dd>{esc(row["meaning"])} <span>{esc(row["boundary"])}</span></dd></div>' for row in data["glossary"])

    phases = "".join(f'<li><h3>{esc(row["title"])}</h3><p>{esc(row["result"])}</p></li>' for row in successor["observed_phases"])
    steps = "".join(f'<tr><th scope="row">{row["number"]}</th><td>{esc(row["label"])}</td><td>{esc("Expected authorization refusal" if row["expected_result"] == "authorization_refused" else "Success")}</td></tr>' for row in successor["steps"])
    if len(data["six_areas"]) != 6 or successor["counting"]["total"] != 38:
        raise ValueError("Unexpected source record counts")

    return f'''<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="SCHISM's supplier-control blueprint: the six original substitution areas, Anduril's common data layer, procurement rights, and the evidence held at each boundary.">
<meta name="theme-color" content="#142c35"><title>Supplier-control blueprint · SCHISM</title>
<link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="style.css"></head>
<body class="blueprint-page"><a class="skip-link" href="#main">Skip to content</a>
<header class="masthead"><a class="wordmark" href="../">AXM <span>/</span> SCHISM</a><nav aria-label="Main navigation"><a href="#areas">Six areas</a><a href="#anduril">Anduril</a><a href="#rights">Procurement</a><a href="#successor">Successor record</a><a href="#sources">Sources</a></nav></header>
<main id="main">
<section class="blueprint-hero" aria-labelledby="blueprint-title"><div><div class="eyebrow">SUPPLIER-CONTROL BLUEPRINT · 29 NOVEMBER 2026</div>
<h1 id="blueprint-title">Supplier control across the stack.</h1><p class="lead">{esc(data["lead"])}</p>
<p class="hero-conclusion">The current application mechanism has bounded in-house evidence. Anduril's common data layer remains outside the implemented and tested boundary.</p>
<div class="actions"><a class="button primary" href="#areas">Read the six areas <span>↓</span></a><a class="button secondary" href="BLUEPRINT.md">Analysis + buyer schedule <span>↓</span></a></div></div>
<aside class="position-panel" aria-label="Current evidentiary position"><div class="panel-cap">WHAT THE RECORD ESTABLISHES</div><dl>
<div><dt>Application continuity</dt><dd>Observed in-house, including a customer-authorized successor publisher.</dd></div>
<div><dt>Common data layer</dt><dd>Lattice-origin transfer and successor service remain untested.</dd></div>
<div><dt>Commercial effect</dt><dd>Customer migration, switching costs and valuation effects remain unmeasured.</dd></div></dl>
<p>A source-backed inquiry with explicit completion conditions.</p></aside></section>

<section id="position" class="section"><div class="section-title"><div class="eyebrow">SCOPE AND CORRECTION</div><h2>The original inquiry reaches beyond application deployment.</h2></div><div class="prose">{paragraphs(data["scope_correction"])}</div>
<div class="scope-note"><strong>Original structure.</strong> Five control surfaces: compute, boot, communications, update and evidence. Six final substitution areas: compute, signing authority, communications, update path, existing-asset support and recovery. The current data-layer inquiry crosses these areas.</div>
{citations(["JUNE","PUBLIC-EDITION","STACK","ARMY-JUNE"])}
<details class="glossary"><summary>Terms and boundaries</summary><dl>{glossary}</dl></details></section>

<section id="areas" class="section"><div class="section-title"><div class="eyebrow">THE SIX ORIGINAL SUBSTITUTION AREAS</div><h2>Track the dependency and the decision owner.</h2><p>All six remain open at the original system scope. Partial application evidence identifies a demonstrated boundary; it supplies no system-level pass.</p></div>
<nav class="area-navigation" aria-label="Substitution areas">{"".join(area_navigation)}</nav><div class="areas">{"".join(area_cards)}</div></section>

<section id="dependencies" class="section"><div class="section-title"><div class="eyebrow">DEPENDENCY MAP</div><h2>Where the cost of leaving accumulates.</h2><p>{esc(data["dependency_map"]["intro"])}</p></div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Dependency, customer right and current evidence"><table><thead><tr><th scope="col">Layer or obligation</th><th scope="col">Dependence</th><th scope="col">Right to specify</th><th scope="col">Evidence held</th></tr></thead><tbody>{dependency_rows}</tbody></table></div></section>

<section id="anduril" class="section"><div class="section-title"><div class="eyebrow">ANDURIL / LATTICE / NGC2</div><h2>The common data baseline is the relevant layer.</h2><p>The Army's application ecosystem and its shared infrastructure have different supplier roles. Public SDK terms, program announcements and negotiated customer rights also remain distinct evidence.</p></div>
<div class="context-rows">{context}</div>
<div class="scope-note"><strong>Current SCHISM result.</strong> The inspected record contains no Lattice interface implementation, authorized Lattice-origin export, semantic transfer verification or accepted replacement of its data service. General application handover establishes its own boundary.</div></section>

<section id="rights" class="section"><div class="section-title"><div class="eyebrow">PROCUREMENT AND CONTINUITY</div><h2>Specify the materials, rights and acceptance.</h2><p>These eight questions form a proposed buyer acceptance schedule. Each asks for an inspectable commitment and a responsible decision owner. Actual rights depend on the applicable agreement; the schedule is unagreed.</p></div>
<div class="rights-grid">{contract_cards}</div><p class="download-line"><a href="BLUEPRINT.md">Download the complete analysis and eight-row acceptance schedule ↓</a> · <a href="blueprint.json">Structured map and source register ↓</a></p></section>

<section id="successor" class="section"><div class="section-title"><div class="eyebrow">DATED CORRECTION · RETAINED EXECUTION</div><h2>A customer-selected successor publisher.</h2><p>{esc(successor["summary"])} The later in-house record changes the earlier assessment of this mechanism from untested to demonstrated within the conditions below.</p></div>
<div class="record-counts"><div><strong>38</strong><span>logged command outcomes</span></div><div><strong>33 + 5</strong><span>successes + intended refusals</span></div><div><strong>1</strong><span>reviewer on one Linux machine</span></div><div><strong>4</strong><span>distinct signing identities</span></div></div>
<p class="scope-note">This count is separate from the release's 38 automated source tests. Four logical roles share one person and one physical host. The successor received editable application source.</p>
<ol class="phase-list">{phases}</ol>
<p class="boundary">The reviewer reports an earlier test-program failure caused by a newline lost in transit. The supplied record contains the corrected script and passing sequence. This publication projects those retained records; it adds no execution run.</p>
<div class="scope-note"><strong>Revocation changes the fallback.</strong> With publisher A revoked, both its new release and its previous rollback target are refused. The demonstrated rollback proceeds between releases of the still-authorized successor.</div>
<p>{esc(successor["chronological_correction"]["current_assessment"])}</p>
<p class="download-line"><a href="{EVIDENCE}successor-publisher-evidence.json">All outcomes, data continuity and provenance ↓</a> · <a href="{EVIDENCE}successor_test.py">Exact retained test program ↓</a> · <a href="{EVIDENCE}README.md">Record and reproduction notes ↗</a></p>
<details class="command-record"><summary>Inspect all 38 recorded command outcomes</summary><div class="table-wrap" tabindex="0" role="region" aria-label="Successor-publisher command outcomes"><table><thead><tr><th scope="col">#</th><th scope="col">Recorded command</th><th scope="col">Observed disposition</th></tr></thead><tbody>{steps}</tbody></table></div></details>
<p class="record-identity">SCHISM Stack 0.1.1 source archive · 139,887 bytes<br>SHA-256 <code>{esc(successor["release"]["archive"]["sha256"])}</code></p>{citations(["SUCCESSOR-REVIEW","STACK-EVIDENCE"])}</section>

<section id="evidence" class="section"><div class="section-title"><div class="eyebrow">CLAIM-BY-CLAIM EVIDENCE</div><h2>Preserve the scope of each conclusion.</h2></div><div class="table-wrap" tabindex="0" role="region" aria-label="Claim evidence and limits"><table><thead><tr><th scope="col">Claim examined</th><th scope="col">Evidence status and scope</th><th scope="col">Limit</th></tr></thead><tbody>{ledger_rows}</tbody></table></div></section>

<section id="completion" class="section"><div class="section-title"><div class="eyebrow">COMPLETION CONDITIONS</div><h2>What would establish the wider proposition.</h2><p>Publication makes the inquiry inspectable. The following outcomes determine the strength of a supplier-substitution claim.</p></div><ol class="terminal-list">{terminal_rows}</ol></section>

<section id="sources" class="section"><div class="section-title"><div class="eyebrow">SOURCE REGISTER</div><h2>Fourteen records with explicit boundaries.</h2><p>Government announcements, supplier descriptions, source licences, retained execution and author inference remain separately attributed. Links identify what each record supports.</p></div><ol class="source-list">{source_rows}</ol></section>

<section class="archive-strip"><div><strong>Original provenance and historical edition</strong><p>Original dossier dated 26 June 2026. Public edition 1.2 dated 26 November 2026. This is a new analytical reconstruction with current source readings and a dated correction.</p><p class="record-identity">Retained original SHA-256 <code>{esc(data["provenance"]["original_sha256"])}</code></p></div><a href="../SCHISM-v1.2-offline.html">Historical public edition ↗</a><a href="../research-studio/">Research Studio 0.3.0 ↗</a></section>
</main><footer><a class="wordmark" href="../">AXM <span>/</span> SCHISM</a><p>Independent research by Jonathan Sandhu. Analysis dated 29 November 2026. <a href="SHA256SUMS">Record checksums</a>.</p><a href="https://github.com/BigBirdReturns/axm-tools/tree/main/schism/blueprint">Source ↗</a></footer></body></html>
'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    data=json.loads((ROOT/"blueprint.json").read_text(encoding="utf-8"))
    successor=json.loads((ROOT/EVIDENCE/"successor-publisher-evidence.json").read_text(encoding="utf-8"))
    output=render(data,successor)
    target=ROOT/"index.html"
    if args.check:
        if target.read_text(encoding="utf-8")!=output:
            raise SystemExit("Blueprint page differs from its source records")
        print("Blueprint page matches its source records")
    else:
        target.write_text(output,encoding="utf-8",newline="\n")
        print(f"Built blueprint: {len(data['six_areas'])} areas, {len(data['sources'])} sources, {len(successor['steps'])} command outcomes")

if __name__=="__main__":
    main()
