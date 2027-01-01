# axm-tools

A toolbox, not a project. Each directory in this repo is a small,
self-contained tool that runs itself: GitHub Actions for compute, committed
JSON for state, GitHub Pages for the interface. No servers, no databases, no
API keys, no bills — the whole point is that any one tool can be ignored for
a year and still be working when you come back.

## Tools

The Cantos instruments moved to their [own repository](https://github.com/BigBirdReturns/cantos) on 29 September 2026. Cantos is the umbrella for continuing evidence, judgment and work; Second Run is its execution and reuse program. [Open Cantos](https://bigbirdreturns.github.io/cantos/) to compare compute evidence. [Open Second Run](https://bigbirdreturns.github.io/axm-tools/second-run/) to replay a request, change a price and inspect task-level execution and reuse.

Old HTML addresses under the seven migrated directories redirect to the matching Cantos page. Publication stages frozen copies of the original non-HTML files for existing data and download links. These copies preserve the pre-move bytes; current sources and updates belong to Cantos. [`integration/cantos_compat.py`](integration/cantos_compat.py) verifies every destination against the Cantos Git tree before staging, after the existing release gate in each Pages publisher.

| Tool | What it does | Interface |
|------|--------------|-----------|
| [`workload-meter/`](workload-meter/) | Run a workload locally and reconcile accepted results with an invoice or a rate estimate. | [Open the workload meter](https://bigbirdreturns.github.io/axm-tools/workload-meter/) |
| [`operations/`](operations/) | Plant-specific lots, batches, packing and orders on the inherited CESMII engine: two example lines, retained corrections, portable records, wide and phone films, and publication-gated browser acceptance | [Run Today's spice run](https://bigbirdreturns.github.io/axm-tools/operations/la-criolla/) |
| [`playback/`](playback/) | Retained purchase-order replay from the public BPI 2019 log: 251,734-line summary, 656 locally recomputable examples, explicit authored checks and source scope | [Open Playback](https://bigbirdreturns.github.io/axm-tools/playback/) |
| [`unmanned-futures/`](unmanned-futures/) | UFI-specific ground-robotics learning lab: three pathways, causal fault diagnosis, editable stopping rules, portable learner evidence and educator preparation | [Open the Ground Robotics Lab](https://bigbirdreturns.github.io/axm-tools/unmanned-futures/) |
| [`schism/v2/`](schism/v2/) | Executable continuity test: source correction, origin closure, independent Python continuation, same-contract JavaScript return, Linux/Windows receipts and complete source | [Run SCHISM: the exit test](https://bigbirdreturns.github.io/axm-tools/schism/v2/) |
| [`industrial-continuity/`](industrial-continuity/) | Source-bound industrial planning, correction-induced stale decisions and reviews, actual local CSV intake, independently executable offline handoff, source and adversarial tests | [Run Industrial Continuity](https://bigbirdreturns.github.io/axm-tools/industrial-continuity/) |
| [`proof-workbench/`](proof-workbench/) | One portable runner over three pinned native proof kits, private engagement scope and delivery economics, evidence-referenced opportunity stages and independently replayable source delivery | [Open Proof Workbench](https://bigbirdreturns.github.io/axm-tools/proof-workbench/) |
| [`agent-flywheel/`](agent-flywheel/) | On-demand agent research using visitor evidence and a chosen model: diagnosis, prompt experiments, held-out evaluation, verifiable receipts and a portable local/CI runner | [Run Agent Flywheel](https://bigbirdreturns.github.io/axm-tools/agent-flywheel/) |
| [`cesmii-proof/`](cesmii-proof/) | Configurable i3X member application, editable evidence and rules, preserved corrections and reviews, offline receiving, official second-server verification, architecture guide and captioned demonstration | [Application and review](https://bigbirdreturns.github.io/axm-tools/cesmii-proof/review/) |
| [`bosc-delivery-lab/`](bosc-delivery-lab/) | BOSC-branded independent AXM receptionist reconstruction: recorded transaction acceptance, retained model failure, explicit confirmation, restoration and configuration reuse, with a runnable source kit | [Open the delivery review](https://bigbirdreturns.github.io/axm-tools/bosc-delivery-lab/) |
| [`team-commons/`](team-commons/) | Runnable collective-intelligence lab: complementary team evidence, linked corrections, reviewed method transfer, verified workspace recovery and offline browser kits | [MARY Team Commons](https://bigbirdreturns.github.io/axm-tools/team-commons/) |
| [`decision-floor/`](decision-floor/) | Source-recorded-time replay of decisions and floor receipts, plus signed, contract-scoped exchange between independent recorders; synthetic comparison, new cases and a qualified offline source kit | [Open Decision Continuity](https://bigbirdreturns.github.io/axm-tools/decision-floor/) |
| [`research-continuity/`](research-continuity/) | Retained-judgment workbench: original reasons and alternatives, current conditions, explicit obligations/discharge/reopening, successor history, native Genesis sealing and separate-machine verification; connected measurement and research instruments | [Run Research Continuity](https://bigbirdreturns.github.io/axm-tools/research-continuity/) |
| [`shelf/`](https://bigbirdreturns.github.io/cantos/shelf/) (moved to Cantos) | Claims about compute filed side by side: a five-question card format, a stdlib validator, mechanical refusal of invalid compositions, a "which cards can support this question" check, and a pull rule that imports other hubs' shelves as candidates without granting standing | [The shelf](https://bigbirdreturns.github.io/cantos/shelf/) — five cards, two model-stranger filings retained, nothing ranks |
| [`research-desk/`](https://bigbirdreturns.github.io/cantos/research-desk/) (moved to Cantos) | Compare supplied task results and costs, trace corrections into affected conclusions, and export reviewed client reports; includes a five-minute synthetic example and single-file offline app | [Open Research Desk](https://bigbirdreturns.github.io/cantos/research-desk/) |
| [`floor/`](https://bigbirdreturns.github.io/cantos/floor/) (moved to Cantos) | A written floor for a properly set up neocloud (86 sourced items), every ClusterMAX-reviewed shop's distance from it on public evidence with the shortfall sentences named, 35 prescriptions ordered by providers affected, and the telemetry and market inefficiencies behind them | [Distance to the floor](https://bigbirdreturns.github.io/cantos/floor/) |
| [`circulate/`](https://bigbirdreturns.github.io/cantos/circulate/) (moved to Cantos) | The loop: each cycle pulls new public rows (InferenceX artifacts, OpenComputePrices, provider status pages, the SemiAnalysis newsletter) through every joint of the instruments below, leaves a receipt, and runs eleven probes that try to break each joint. Receipts are the record that the machine is running, not a claim that any imported row is ours | [Read the receipts](https://bigbirdreturns.github.io/cantos/circulate/) |
| [`hot-aisle/`](https://bigbirdreturns.github.io/cantos/hot-aisle/) (moved to Cantos) | Qualify a vLLM deployment on Hot Aisle MI300X: a connected runner (CLI, localhost service, MCP) drives approved evaluations, retains every trial, writes a qualified record the page recomputes in the browser, and answers what needs retesting after a price, traffic or runtime change. Import path retained for offline evidence | [Qualify a deployment](https://bigbirdreturns.github.io/cantos/hot-aisle/) |
| [`mimo-one-gpu/`](mimo-one-gpu/) | Inspectable one-GPU MiMo experiment: permissioned hardware and checkpoint inspection, proposed host-memory offload, bounded canary and native benchmark handoff; actual MiMo inference remains unqualified | [Prepare the local test](https://bigbirdreturns.github.io/axm-tools/mimo-one-gpu/) |
| [`owned-learning-loop/`](owned-learning-loop/) | Public 12-month lead playbook for local-first adaptive AI: terminal outcomes, replayable traces, evals, workload routing, bounded adapters, promotion receipts and rollback | [Own the learning loop](https://bigbirdreturns.github.io/axm-tools/owned-learning-loop/) |
| [`procedure-reuse/`](procedure-reuse/) | Disposable four-case browser test for procedure admission, semantic drift, saved-record verification and a local receipt; includes a source-pinned Hronaut handoff with no shared accounts or machine access | [Open the interoperability test](https://bigbirdreturns.github.io/axm-tools/procedure-reuse/) |
| [`open-ai-economics/`](open-ai-economics/) | Free public-source report and local cost-per-successful-task calculator, with a separate quality gate, PDF, evidence ledger and downloadable sources | [Read the report + use the calculator](https://bigbirdreturns.github.io/axm-tools/open-ai-economics/) |
| [`manzanita-working-model/`](manzanita-working-model/) | Public-safe adoption front door: run one concrete problem through source, authority, safe action, fallback, closure, and learning; name the five organization-owned pilot gates; export a bounded no-effect preparation packet | [Working Model v1.0.0](https://bigbirdreturns.github.io/axm-tools/manzanita-working-model/) |
| [`manzanita/`](manzanita/) | Public-safe photographic place fabric with seven genuine apertures, image-registered conditions, five operational seats, assistance-first horticultural and wildfire remediation, an explicit adverse-use firewall, local export, and an Essential Attention handoff | [Place Fabric v1.6.0](https://bigbirdreturns.github.io/axm-tools/manzanita/) |
| [`manzanita-works/`](manzanita-works/) | Public-safe interactive Operating Fabric dreamboard that maps tools, time, talent, pilotage, mobility, prevention and support, stewardship, and money into one institutional substrate while keeping fundraising as a subordinate view | [Operating Fabric Dreamboard v0.2.0](https://bigbirdreturns.github.io/axm-tools/manzanita-works/?focus=fundraising) |
| [`essential-attention/`](essential-attention/) | Local FAB operating desk: one recommended next action, seven searchable records, five bounded decisions, local evidence custody, contained internal checks, cold continuity, and portable export without external-effect adapters | [standalone FAB operating desk](https://bigbirdreturns.github.io/axm-tools/essential-attention/) — opens on Today with one clear next move |
| [`clinical-site-fabric/`](clinical-site-fabric/) | Local multi-protocol clinical-site workbench: ingests de-identified CSV, JSON, NDJSON, model-certificate reports, and hash-only source artifacts; reconstructs protocol lineage, source events, authority, sponsor-separated views, GLP-1 exit evidence, and portable provider-loss packets | [standalone clinical-site workbench](https://bigbirdreturns.github.io/axm-tools/clinical-site-fabric/) — files remain in the browser session and no source-system writeback exists |
| [`case-zero/`](case-zero/) | Local external-qualification workbench for one failed client engagement: hashes selected evidence in the browser, exposes credential and PII-shaped holds, projects the ten bounded reconstruction jobs, and exports body-free or pseudonymized review packets without uploading source files | [standalone Case Zero workbench](https://bigbirdreturns.github.io/axm-tools/case-zero/) — no account, upload, model call, client contact, or source-system writeback |
| [`pelagos-governance/`](pelagos-governance/) | Venture Spine public-safe Pelagos Governance Layer: reconstructs counterparties, instruments, claims, evidence, rights, authority and founder decisions from the visible company state; separates technical maturity from economic force and operational authority; provides local intake and correction without external-effect adapters | [Pelagos Governance Layer](https://bigbirdreturns.github.io/axm-tools/pelagos-governance/) — public baseline only; private Pelagos state remains outside the repo |
| [`axm-witness/`](axm-witness/) | Department-controlled local export-ledger pilot for authorized Flock-shaped exports: exact source custody, signed evidence and human-decision history, rationale-bearing review, tamper detection, encrypted backup and same-key restoration, interrupted-import recovery, duplicate refusal, and replacement lineage | [AXM Witness Department Ledger 0.9.2](https://bigbirdreturns.github.io/axm-tools/axm-witness/) — 30/30 native qualification; upstream delivery completeness remains outside the ledger |
| [`polybolos/`](polybolos/) | Stable source-bound evidence contract for denied communications: records the requested handoff as complete, preserves the bounded fifteen-decision scenario as a permanent pass, accepts later evidence locally, and offers optional versioned qualification plans without retrospective scoring | [one-file evidence tool](https://bigbirdreturns.github.io/axm-tools/polybolos/) — direct standalone page, sanitized public cartridge, explicit private-source opt-in |
| [`acceptance.html`](acceptance.html) | OSW-ready physical-availability and evidence challenge: runs synthetic inventory, maintenance, and due-in surfaces locally, then accepts ordinary sponsor exports without transmitting them | [standalone demonstration](https://bigbirdreturns.github.io/axm-tools/acceptance.html) — one HTML file, zero network requests |
| [`organ-evolution/`](organ-evolution/) | Evaluate organ anatomy and candidate evolutions against function, authority, evidence, actors, migration, stress, and succession without a backend | [static workbench](https://bigbirdreturns.github.io/axm-tools/organ-evolution/) |
| [`pta-tracker/`](pta-tracker/) | District-first legislation watch for an Arcadia USD K-6 PTA: nightly fetch, relevance filter, one-click monthly board report | [static page](https://bigbirdreturns.github.io/axm-tools/pta-tracker/) + nightly Action |

## Reference areas (not tools)

Some top-level directories are not tools — they have no compute, no state,
and no nightly Action. They're versioned reference material that other
things build against. They still deploy with the site (the whole repo root
is the Pages artifact), but they follow their own internal law instead of
the tool layout, so don't try to fit them into it.

| Area | What it is | Surface |
|------|------------|---------|
| [`identity/`](identity/) | The AXM / SCG identity system: the pixel-dandelion mark, its four-token palette and type, frozen release bundles, and the provenance law (`SCG_MARK_CONSTITUTION.md`) that governs every rendering | [live showcase](https://bigbirdreturns.github.io/axm-tools/identity/) — self-contained page, no Action |

`identity/` is deliberately **not** a tool: no `scripts/`, no `data/`, no
workflow. Its `index.html` is a read-only showcase that renders the mark
live from the canonical source (`identity/scg/source/scg-pixel-mark.js`) —
it never redraws it. The rules live in the constitution; treat frozen
`releases/` bundles as immutable (a change is a new `vX`, never an edit in
place).

## The shape of a tool

Every tool follows the same conventions so the next one costs nothing to
add and none of them can break each other:

```
<tool>/
├── README.md        # what it does, how to deploy it, what can rot
├── index.html       # the entire UI — one static page, no build step
├── scripts/         # stdlib-only Python; no requirements.txt to go stale
└── data/            # state, committed to git by the tool's own workflow
```

- **One directory per tool, fully self-contained.** Tools never import from
  each other and share no library. Shared code is a dependency, and
  dependencies are maintenance; convention is copyable and rots alone.
- **Workflows live at the repo root** (GitHub requires it) but are named
  and scoped per tool: `.github/workflows/<tool>-<job>.yml`, touching only
  that tool's `data/`.
- **GitHub Pages deploys from Actions** (Settings → Pages → Source
  "GitHub Actions"). A tool's workflow uploads the *repo root* as the
  Pages artifact after refreshing its data, so each tool is reachable at
  `/<tool>/` and this repo's root page is just a directory of them. The
  deploy step must live in the same workflow as any data commit: pushes
  made with the built-in `GITHUB_TOKEN` never trigger other workflows, so
  a standalone on-push Pages workflow would silently skip every scheduled
  refresh. All deploys share the `pages` concurrency group, so tools
  queue rather than clobber each other.
- **Fail loud or show it.** A scheduled job that breaks entirely must exit
  nonzero so GitHub emails the owner; a source that breaks partially must
  be visible on the tool's page. Silent staleness is the only real failure
  mode a zero-maintenance tool has.

## The hostile-source seam

Any tool that watches the world will eventually hit a source that blocks
datacenter IPs — bot protection, paywalled feeds, APIs broken on purpose.
Don't fight that from inside an Action; it's a war of attrition you lose.
Instead, every fetcher honors an out-of-band drop-box
(`<tool>/data/observed.json`): items collected by a human, or by a
[ScreenGhost](https://github.com/BigBirdReturns/screenghost) observer
reading the source off a real device's screen — the one interface a vendor
cannot revoke, because it's the one their paying customers use. The
collector commits the file; the nightly job merges it. The tool stays
stdlib-only and free; the hard cases route around the blockade instead of
through it.

First instance: `pta-tracker`'s board-agenda system (Simbli) sits behind
Incapsula and can't be scraped — see
[ScreenGhost's PTA agenda observer example](https://github.com/BigBirdReturns/screenghost/blob/main/examples/pta_agenda_observer.md)
for the local-device path that fills `observed.json`.

## Adding a tool

1. Create `<tool>/` with the layout above; write the README first,
   including an honest "what can rot" section.
2. Add `.github/workflows/<tool>-<job>.yml` for any scheduled work; make
   total failure exit nonzero, and if the workflow commits data, end it
   with the upload-artifact + deploy-pages steps (see `pta-fetch.yml`).
3. Pre-seed `<tool>/data/` so the page renders before the first run.
4. Add the tool to the table above and to the root `index.html`.

## Succession

This repo is meant to outlive its tools, its platform, and whoever is
maintaining it this year. [`CONTINUITY.md`](CONTINUITY.md) is the handoff
document: which properties are invariant, which parts are expected to rot,
and how to change things legitimately — written for the next maintainer,
human or AI.
## Compute decision desk and workload instrument

The [compute desk](https://github.com/BigBirdReturns/cantos/tree/main/compute) and [workload instrument](https://github.com/BigBirdReturns/cantos/tree/main/hot-aisle) now live in Cantos. Use that checkout for execution and qualification; its [integration documentation](https://github.com/BigBirdReturns/cantos/blob/main/integration/README.md) records their source authorities, commands and boundaries. The retained integration files here support migration history and the axm-tools publication gate; this checkout no longer contains the moved execution sources.

## Atmark storefront and catalogue workshop

[Open the independent preview](https://bigbirdreturns.github.io/axm-tools/atmark/) · [Source and operating instructions](atmark/README.md). A free, local-first toolkit for a public 53-listing subset: source-bound catalogue normalisation, review queues, comparisons, CSV intake, image preparation and portable export. It contains no seller write integration. Qualification is retained in `atmark/data/qualification.json`.

## Knowledge Pack public reference

[Open the browser demo](https://bigbirdreturns.github.io/axm-tools/knowledge-pack/) or [inspect its source and tests](https://github.com/BigBirdReturns/axm-core/tree/main/examples/knowledge-pack). Real local WebAssembly verification, downloadable packages and native readers, and a reproducible transport reference.
