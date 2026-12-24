# CONTINUITY — the handoff document

**Audience:** whoever maintains this repo next — a human, or an AI agent of
any vendor, in any year. Sessions are ephemeral; this file is the memory
that survives them.

**Contract:** this file tells you what must survive, what is allowed to
rot, and how to change things legitimately. The rest of the repo tells you
how things currently work. When the two disagree, reality outranks prose —
see §8, rule 1.

**Read order for a fresh session:**
1. `README.md` — what this repo is, the tool conventions
2. this file — the invariants and change control
3. `CLAUDE.md` — the verified-quirks ledger (named for the tooling that
   started it; whatever model you are, treat it as the shared field notes)
4. the README of the tool you are touching
5. `git log` on `main` — the authoritative record of what actually happened

---

## 1. The bet this repo makes

A toolbox of small, self-contained tools: scheduled jobs for compute,
committed plain-text state, static pages for the interface. No servers,
no databases, no API keys, no bills.

The bet is **convention over dependency**. Anything shared is a
dependency; every dependency needs maintenance; this repo is designed for
years of zero attention. A tool must still work after being ignored for a
year. The repo must still be maintainable after being ignored for ten.
Every design choice below falls out of that bet — if you find yourself
"improving" one, first work out which part of the bet you are breaking.

## 2. The three layers

Everything here belongs to one of three layers. Knowing which layer you
are touching tells you how much care to take.

### Invariants — change only with the owner's explicit, recorded decision
1. **One directory per tool, fully self-contained.** Tools never import
   from each other and share no library. Convention is copyable and rots
   alone; shared code rots everything at once.
2. **Nothing that can bill, expire, or be revoked.** Compute is scheduled
   and disposable; state is committed plain text in the tool's own
   `data/`; the interface is static files. No keys. Package manifests remain
   excluded except for the separately invoked Research Studio public-contact
   experiment described below, an owner-authorized local scientific-runtime
   exception recorded on 28 November 2026.
3. **`main` is production.** Every commit to `main` must leave the tree
   publishable — the whole repo root is served. No scratch files, ever.
4. **Fail loud or show it.** Total failure exits nonzero so the platform
   alerts the owner; partial failure is visible on the tool's own page.
   Silent staleness is the only fatal failure mode a zero-maintenance
   tool has.
5. **The hostile-source seam.** Every fetcher honors an out-of-band
   drop-box (`<tool>/data/observed.json`) for sources that block
   automation. Route around blockades; never fight one from inside a
   datacenter — that is a war of attrition you lose.
6. **Machine-owned and human-owned files are never confused** (§4).
7. **Frozen records are never edited** (§6).
8. **Plain text wherever a human might one day recover state by hand.**

### Conventions — changeable, but a change must be documented where the convention is defined
- The tool layout: `README.md` + `index.html` + `scripts/` + `data/`
  (tools may grow extra self-contained files — a service worker, a
  manifest — as `pta-tracker/` has; that is growth, not violation).
- Workflows at the repo root, named `<tool>-<job>.yml`, touching only
  their own tool's `data/`.
- The site deploy runs in the same workflow as any data commit (CI-token
  pushes do not trigger other workflows — re-verify this property on any
  new platform before trusting a standalone deploy job).
- Python, stdlib only for scheduled tools and the Research Studio reader.
  The separately invoked `schism/research-studio/examples/public-contact/`
  experiment pins NumPy, SciPy and MuJoCo core in an isolated local environment.
  This bounded scientific-runtime exception follows the owner's 28 November
  2026 instruction to finish the public experiment and adapt earlier absolutes
  where necessary; it introduces no hosted service, account or activation key.

### Implementations — expected to rot; replace freely, keep the invariant
- GitHub itself: Actions, Pages, runner images, workflow syntax (§7).
- Every feed URL, scraper, page format, CSS trick, font CDN.
- Python-the-language and HTML-the-format. If the decade replaces them,
  migrate — the properties (stdlib-equivalent, no build step, one static
  artifact) are what must survive, not the file extensions.

## 3. Map (snapshot, July 2026 — trust the tree over this list)

**23 December 2026 Operations publication:** `operations/` preserves the existing CESMII workbench engine byte for byte and adds plant-specific operation data, a reusable operator page and a timed walkthrough. The La Criolla projection uses public products and branding with authored example records; no company review or live production connection is implied. Both operation lines, the original verifier, fresh published bytes, narration, wide/phone films and actual browser actions are checked by a shared gate before any of the four full-site Pages publishers uploads. Source and generated route are steward-owned; CI works in temporary copies. Read `operations/README.md` before changing the model or media.

**17 December 2026 Playback publication:** `playback/` is the reviewed, self-contained public-record replay page. Its preserved Python/JavaScript engines, standard-library embedded-example verifier, qualification scope and source attribution live in that directory. The page carries 656 examples and full-log summary totals; authored findings require business interpretation. It adds no source-system writeback, authenticated ownership or joined continuation product. No scheduled writer owns its files.

**27 October 2026 retained-judgment integration:** Research Continuity 2.0.0 now leads with the Genesis origin-to-successor path. The existing frozen kernel seals complete native packets in one pass; its verifier checks actual hybrid signatures and amendment lineage before the installed domain consumer replays reasons, scope and unfinished obligations. The consumer separately handles conditions, observation freshness, role declarations, discharge/waiver/reopening, source correction and successor issuance. Original Genesis/ResearchCore owners remain unchanged. Public fixtures and fresh-process/separate-node receipts are bounded software evidence; real source truth and institutional authorization remain external.


**27 October 2026 addition:** `research-continuity/` is a self-contained browser workbench built around an exact, commit-pinned projection of Cantos ResearchCore. The native owner retains records, revisions, dependency validity, evaluation, reviews and packet replay. The new bounded workflow adds measurement intake, local cycle sequencing and explicit continuation. Its sources, generator, finite adversarial tests, browser campaign and runnable handoff belong to this directory. `source/OWNER.json` pins the copied native owner; updates require requalification. All public examples are synthetic or separately attributed retained public-source execution. Private partner content remains outside the public tree.


**29 September 2026 migration:** `hot-aisle/`, `clustermax-challenge/`, `research-desk/`, `compute/`, `shelf/`, `circulate/` and `floor/` moved to [Cantos](https://github.com/BigBirdReturns/cantos). Their descriptions below retain historical context. Root aliases stay in source. Each Pages publisher stages all historical HTML routes as redirects and all removed non-HTML routes as exact pre-move bytes, after the existing release gate. The stdlib-only staging code is `integration/cantos_compat.py`; it checks destination paths through the Cantos Git tree, never fetches Pages content, and refuses conflicting existing files. This compatibility stage does not resume old tools or refresh old evidence. The per-publisher receipt identifies the historical source, destination commit and staged bytes. Current tool ownership and execution belong to Cantos.

- `shelf/` (added 2026-09-24): claims about compute filed side by side. Five-question card format (SPEC.md), stdlib validator, mechanical composition refusals and a which-cards-support-this-question check, a browser engine held to the CLI by one shared fixture, and `pull` that imports other hubs' cards into `data/staging/` as candidates. `data/cards.jsonl` is a byte-checked copy of the retained campaign record `hot-aisle/campaign/shelf/cards.jsonl`; `data/hubs.json`, `data/promotions.jsonl` and staged imports are human-owned. No scheduled work, no network at page load beyond the repo's own files.

- `hot-aisle/` (updated 2026-09-22): v2 imports existing vLLM results, applies optional per-request gates and exports customer HTML plus source-bound calculation evidence. Repeats, compatibility holds and local recomputation are implemented; hardware benchmarks remain unexecuted. Standalone HTML, no uploads or scheduled work.

- `mimo-one-gpu/` (added 2026-09-21): static one-GPU MiMo handoff and inspectable local experiment kit. Controller and browser qualification are separate from native model fit and quality, which remain NOT RUN. No backend, automatic acquisition, telemetry upload or scheduled work.

- `owned-learning-loop/` (added 2026-09-20): static public playbook and local plan generator for trace -> outcome -> eval -> route -> adapt -> promote/rollback; includes portable schemas and no scheduled work.

- `procedure-reuse/` (added 2026-09-19): disposable four-case browser interoperability test with a pinned procedure, semantic-admission checks, fresh saved-record verification and local receipt export. The Hronaut handoff uses the maintainer's own connected client; reference-browser success does not establish Hronaut-native qualification. No shared account, backend or scheduled work.

- `open-ai-economics/` (added 2026-09-19): dated public-source report and local cost-per-successful-task calculator, with a separate quality gate, PDF and source/evidence downloads; no live-data feed or scheduled work.

- `acceptance.html` — the buyer-facing OSW equipment-evidence challenge:
  one offline page that exercises physical-availability findings against
  synthetic or sponsor-provided operational exports. Its real browser path is
  guarded by `tests/pages/verify_acceptance.mjs`.
- `organ-evolution/` — the local-only estate-anatomy and evolution
  workbench. It separates organ identity, function, implementation, supplier,
  evidence, motive, authority, migration, stress, and succession; guarded by
  `organ-evolution/scripts/validate.py` and
  `tests/pages/verify_organ_evolution.mjs`.
- `axm-witness/` — AXM Witness Department Ledger 0.9.2: an exact-byte, department-controlled local export-ledger pilot for authorized Flock-shaped exports, qualified 30/30 under native browser storage and WebCrypto. It proves department custody and decisions after receipt; vendor-declared completeness and pre-delivery origin remain external boundaries.
- `case-zero/` — local-only external qualification workbench for one failed engagement; browser custody, deterministic runner, body-free preview, ten-job floor, and RedCat-owned client boundary.
- `pta-tracker/` — the living tool: nightly legislation fetch for a K-6
  PTA, relevance filter, board report, offline PWA. Its README is the
  operating manual.
- `identity/` — a **reference area, not a tool** (§6): the AXM/SCG
  identity system, its frozen releases, and the provenance law that governs them.
- `index.html` — the root directory page. Tools get cards; reference
  areas get a quieter link.
- `.github/workflows/pta-fetch.yml` — nightly fetch + data commit + site
  deploy, in one workflow, deliberately.

## 4. File ownership

- **Machine-owned** (workflow writes them; hand edits get overwritten or
  merged away): `*/data/items.json`, `pta-tracker/data/archive.json`.
- **Human-owned** (the machine only reads or merges them):
  `*/data/observed.json`, `pta-tracker/data/parent.json`.
- **Frozen** (nobody edits them, §6): `identity/scg/releases/*`.
- **Steward-owned** (you, subject to the layers above): everything else.

Rule for new tools: the tool's README must declare which of its files are
machine-owned. Undeclared means human/steward-owned.

## 5. Rot playbook

- **One source goes quiet** → visible in the tool's health line; the run
  stays green by design. Before re-adding or "fixing" a source, check the
  quirks ledger — some sources are excluded on purpose (verified blocks).
- **All sources die at once** → the job exits nonzero and the owner gets
  email. Usually a platform or network change, not a content change.
- **A scraped page changes shape** → most scrapers here read
  human-written pages that get rearranged on human schedules (school
  years, redesigns). Fix the parser; keep it stdlib.
- **A source starts blocking automation** → do not escalate. Move it
  behind the `observed.json` seam and let a human or an on-device
  observer feed it.
- **Platform deprecation** (workflow syntax, runner image, Pages config)
  → mechanical fix; verify with one manually-triggered run and read its
  logs end to end.
- **Platform death** → §7.
- **You are a new steward and nothing has been touched for years** → run
  the newest workflow manually, read its logs, diff `data/` before and
  after, open the site. The repo is designed to self-describe; distrust
  any doc older than the last format change you can see in `git log`.

## 6. Frozen records and reference areas

`identity/` is governed by its own internal law —
`identity/scg/SCG_MARK_CONSTITUTION.md` — which outranks taste, including
yours. Read it before touching anything there. The rules that generalize
to any future reference area:

- **A frozen release is never edited after freeze** — not even to fix
  errors. The frozen copy preserves the ratified state; a change is a new
  `vX/` folder. (Current: `SCG-Identity-v3.1` is the deployment
  reference; `v3.0` is the ratified baseline beneath it.)
- **When a living doc contradicts reality, fix the doc** with a dated,
  string-only note. **When reality outgrows a frozen record, cut a new
  frozen version.** Never the reverse in either case.
- The identity docs reference paths from a larger axm.tools monorepo
  (a root-level `scg-pixel-mark.js`, `/public/assets/scg/`) that do not
  exist in this repo. This is known and reconciled — see the "Deployment
  scope" sections. Do not "fix" those paths to match this repo.
- The mark is rendered live from
  `identity/scg/source/scg-pixel-mark.js`. Never copy it elsewhere in
  this repo, never redraw it, never center it, never tidy it.

## 7. Platform migration — when GitHub (or its successor) dies

The repo needs exactly three replaceable services:

1. **A git host.** History is the database, the audit log, and the
   archive (removed things are recovered from history, not from backups).
   Migrate with full history; never squash it away.
2. **A scheduler** that can run stdlib Python nightly and commit the
   result. Any CI system, any cron box with a deploy key.
3. **A static file server** pointed at the repo root.

Total coupling to GitHub today: workflow YAML syntax, the Pages deploy
steps, the CI-token commit pattern, and "a failed job emails the owner."
All four have equivalents everywhere. When migrating, wire the **alert
channel first** — fail-loud is an invariant, and a migration that loses
the owner's failure emails has silently broken the most important thing.

## 8. Rules for AI stewards

Written from experience in this repo, not theory:

1. **Verify before believing — including this file.** Docs here have
   confidently described deployments that did not exist. The tree, a live
   run, and `git log main` outrank any prose, and prose that disagrees
   with reality is a bug to fix, not an instruction to follow.
2. **Do not improve the constraints.** stdlib-only, no build step, no
   frameworks, read-only pages — each was chosen against the alternative
   you are about to suggest. The constraints are the product.
3. **Everything you commit to `main` is published, immediately.**
4. **Surgical diffs.** Sessions run in parallel here; re-apply small edits
   by hand on top of others' work rather than overwriting files
   wholesale. Wholesale overwrite is how one session clobbers another's
   fix.
5. **Extend the quirks ledger** (`CLAUDE.md`) whenever you *verify* a new
   fact about the outside world — a block, a format, a recycled
   identifier. Date it. Verified quirks are the most valuable thing a
   session can leave behind.
6. **Write commit messages for a reader ten years out:** what changed and
   why, in plain language, no session jargon.
7. **Reversible + in-scope → act and document. Destructive or
   outward-facing → leave a written recommendation instead.** When the
   owner has decided something before, do not relitigate it.
8. **Leave a trail when you leave.** If your session ends mid-work,
   commit what is coherent, push it, and state plainly in the message
   what is unfinished.

## 9. Changing this document

This file is living: edit it in place; git is its history. If you change
a Convention, update §2 in the same commit that changes the convention.
If you believe an Invariant is genuinely wrong, that is the owner's
decision — write the case down (commit message or issue), don't just do
it. Keep the §3 map honest whenever the top-level tree changes.

## 10. The spirit clause

When something arrives that this file did not anticipate — a new
platform, a new format, a new kind of tool, a new kind of steward —
choose the option that still works after ten years of nobody looking at
it. Fewer moving parts beats more features. Visible failure beats silent
cleverness. Convention beats dependency. Plain text beats everything.

## Compute and workload-instrument integration, 22 September 2026

The owner requested the combined desk and runner. `compute/` is the provider-neutral public front door; `hot-aisle/` remains the execution instrument. The desk never starts or owns jobs. Optional, operator-started loopback and stdio helpers run in a customer-controlled environment; the hosted Pages surface remains static. This bounded integration uses generated source projections, rather than runtime imports between the tools, as documented in `integration/README.md`.

`compute/data/catalog.json` owns published price observations. Instrument record/revalidation code and its page report engine own evidence-derived findings. `integration/build.py --check` prevents drift among copied authorities. Local publish retains immutable qualified-record/evidence pairs. The directory catalogue and the static homepage are not publication of a customer result. Native browser qualification runs on the source branch; main deployment and real provider resource access remain separate actions.


## Research Desk public handoff, 22 September 2026

`research-desk/` supplies a plain-language landing page, the preserved single-file Research Desk 1.0.0 app, supported input contracts and synthetic example reports with replayable history. No backend or new workflow exists. The app is an independent build for inspection, not a BEP adoption or integration claim. Workspace data lives in memory until explicitly exported. Native publication checks and exact original-app identity are recorded in that directory. Existing compute and Hot Aisle tools remain unchanged.


## Decision Continuity public evaluation (2026-11-03)

`decision-floor/` is a self-contained independent AXM evaluation of the public fiChains workflow. Its synthetic histories are rebuilt from the shipped offline reconciliation engine. Read its README before changing evidence semantics. The browser preserves statements and separate event/source-record clocks, refuses conflicting approvals, and imports a local report without upload. The product mark is attributed, with no endorsement or live-integration claim. `scripts/build_release.py` freshly extracts and qualifies the source kit; `scripts/browser_test.py` exercises real Chromium, CSP, original-byte hashes, mobile layout and local File API import. The release capsule under `.github/decision-floor-release/` is the retained one-time source-transfer record, not a second runtime. Current source and generated artifacts live under the tool directory. Normal Pages publication retains the existing shared release gate and Cantos compatibility staging.


## Decision Floor sovereign peer exchange (2026-11-03)

`decision-floor/offline/decision_floor/peer.py` adds an explicit manual contract boundary between independent source vaults. Ed25519 signed, limited-field statements are verified against separately enrolled keys, checked for chain forks and matched against the receiver's exact event identity. Returned human review is a signed declaration, not authorization to modify a source system. `decision-floor/offline/PEER_EXCHANGE.md` describes the trust and test contract. Both Windows and Linux acceptance plus a cross-host W03/W01 packet round trip are retained in axm-tools/sessions/decision-peer-20261103, not public keys. The Pages publisher rechecks the peer tests and release hash before upload. External origin authenticity, Genesis hybrid attestation, enterprise access controls and timestamp authority remain unqualified.

## Knowledge Pack publication, November 2026

`knowledge-pack/` is generated from the pinned public AXM Core reference by `.github/workflows/knowledge-pack-release.yml`. The owning source, compiler, tests and transport proposal remain in AXM Core. The static tool runs cryptographic verification in the visitor’s browser, has no upload endpoint, and exposes the actual downloadable artifacts and public conformance vectors. Its demo-key trust scope remains explicit. Existing Pages release gates and other tools are unchanged.

## BOSC delivery review, November 4, 2026

`bosc-delivery-lab/` is a self-contained AXM reconstruction of BOSC Tech Labs’ published receptionist and agency-delivery workflow. The official recipient branding is attributed; all measured outcomes belong to the synthetic AXM implementation. The read-only page inspects recorded outcomes from committed `evidence.json`, including the raw model’s retained M10 failure and the separately tested confirmation boundary. The downloadable Python standard-library kit contains unchanged accepted runtime sources and frozen criteria. It executes fresh local trials without a hosted API. Private continuity and machine control metadata remain outside the public projection. The existing Pages publishers, shared release gate and Cantos compatibility stage retain their ownership.


## CESMII / i3X proof, 9 November 2026

`cesmii-proof/` is an independent, self-contained application lab. Its owner README separates public demo evidence, synthetic organizational inputs and unqualified production behavior. The exact Team Commons core is copied and source-hashed at build time; there is no shared browser runtime. The bounded collector only discovers and reads the explicitly selected API. Retained source timestamps never become current observations by rebuilding. The dedicated CI preserves a one-time public capture, tests logic and actual browser transfer, and commits generated source assets before main publication. No private introductions or correspondence are public inputs.


## Agent Flywheel public tool, 14 November 2026

`agent-flywheel/` turns visitor-supplied tasks, traces and reference cases into on-demand research through the visitor's chosen model. The owner requested this public AXM Tools workflow and editable model choice. The page remains self-contained and static; optional calls go directly to the configured endpoint using a memory-only visitor credential. AXM runs no inference service or shared account. A keyless handoff supports an existing agent, and a Node standard-library runner executes the same engine locally or in the visitor's CI.

The supported measured intervention is a prompt change. Development evidence supports diagnosis and candidate selection; the selected prompt freezes before held-out/regression evaluation against supplied references. Proposed tests remain distinct from ground truth. Cancellation and failures retain partial receipts. The verifier recomputes selection, outcomes and qualification as well as digests. Synthetic demo and protocol fixtures establish the implementation contract, with no claim of a live provider benchmark or Databricks deployment. `MODEL_GUIDE.md` and `SOURCES.json` date the editable model recommendations.

All shipped source and examples are steward-owned; visitor work and credentials are excluded from the repository. The deterministic source kit and manifest are regenerated by `scripts/build_release.py`. The narrowly scoped check workflow exercises engine, protocol, CLI and browser behavior without external inference. Existing full-site publishers, release gates and Cantos compatibility staging retain their ownership.


## 15 November 2026: Proof Workbench

`proof-workbench/` consolidates reproducibility and buyer scoping around exact preserved i3X, Decision Floor 0.3.0 and receptionist delivery ZIPs. The directory is self-contained; it imports no sibling runtime library and replaces no native capsule, Genesis identity or Knowledge Pack protocol. Its fixed local adapters preserve native failure records and acceptance boundaries. Customer data, correspondence and raw local run paths stay outside the public tree. The opportunity reducer treats intermediary attention and automatic replies separately from recipient execution and acceptance. Main remains the existing Pages publication path; the new scoped qualification workflow does not publish or schedule work. Generated source ZIPs are deterministic; public observations are allowlisted and distinct from independently executed recipient acceptance.


## Industrial Continuity publication, 17 November 2026

`industrial-continuity/` is a self-contained, independently implemented six-source industrial decision and handoff workbench. Its bounded two-product/two-stage calculation, correction history, declared reviews and offline receiver have separate logic and browser qualification. Public-source research informs the workflow and original visual design; all operational inputs are synthetic. No vendor backend, real identities, production authority or measured customer outcome is claimed. The exact retained Team Commons donor is copied and hashed, with no cross-directory runtime dependency. The source kit, reports and original owner provenance remain inspectable; private correspondence and raw research captures are excluded. Existing shared publication gates and unrelated tools remain unchanged.


## CESMII member application and review delivery, 19 November 2026

`cesmii-proof/workbench/` is the self-contained configurable member application. It owns imported workflow contracts, explicit arithmetic and comparison rules, exact source revisions, context relationship and timestamp checks, stale decisions, declared reviews, local workspace persistence, and independent browser/Node replay. The unchanged original reference lab and its captured evidence remain available. `cesmii-proof/second-server/` preserves exact official upstream source, reproducible setup and observed two-asset HTTP/application evidence. `cesmii-proof/review/` owns the technical guide, editable member template, demonstration and contact page. The combined deterministic member archive includes the existing Industrial Continuity application. Private correspondence, native execution paths and member records remain outside the published tree. Byte-preserving Git attributes protect the calculation identities across Windows and Linux; builders emit UTF-8 LF explicitly.


## SCHISM executable exit test, 27 November 2026

`schism/v2/` owns the executable continuity application and an independent Python receiver for the exact retained Industrial Continuity contract. Source correction, stale decisions, handoff, origin closure, historical replay and new calculation remain observable transitions. Linux and Windows receipts record independent Python continuation and acceptance of that work by the unmodified JavaScript receiver. The included Cantos exhibit preserves `incomparable` and `no_eligible_configuration` through retained-evidence reanalysis. The offline application, complete source, pinned donor bytes and execution records ship together; declared reviews and synthetic civil records retain their bounded authority. At that release, `schism/index.html` routed to this version; the subsequent application-stack release now owns the front page. The earlier edition's source, offline HTML and ZIP remain retained. Byte-preserving attributes protect `schism/v2/` identities across native and CI checkouts.


## SCHISM application stack and public front door, 27 November 2026

`schism/index.html` introduces SCHISM Stack as software for retaining application operation, updates, data and verifiable history through supplier changes. The static front page, operator guide, evidence page and Fieldnotes walkthrough give visitors an entry path into the separately installed local runtime. `schism/stack/` and the versioned archives in `schism/downloads/` retain the accepted 0.1.1 source, native distributions and scoped qualification. Documentation and application examples added later do not renew those qualification results or change the archived release. Applications supply their declared runtime prerequisites; platform support, SSH recipient support and reboot supervision keep the boundaries stated in the current guide.

The June Darkhive/FleetForge argument remains available through `schism/SCHISM-v1.2-offline.html`, `SCHISM.md` and `SCHISM-v1.2-public.zip`. These are public edition 1.2, dated 26 November 2026, of the analysis privately circulated on 26 June 2026. The retained provenance distinguishes the original private artifact from the public governance edition. Those files remain historical publications; the new software claims are established by their own source and execution evidence.

`schism/build.py` is the historical dossier builder. It writes an index, README, metadata, archives and checksums beside itself. Rebuild the frozen dossier in a separate extraction of `SCHISM-v1.2-public.zip` outside the publishing checkout, then review the result there. The current landing page is maintained directly and has no build step. The dossier's top-level `SHA256SUMS` describes its historical edition; `schism/downloads/SHA256SUMS` identifies the application-stack downloads. Retain distinct versioned artifacts, avoid overwriting either release, and keep private working records outside the published tree.



## Research Studio public experiment and terms, 28 November 2026

`schism/research-studio/` 0.2.2 publishes four scoped terms readings with their exceptions, corrected Dunedain attribution, and a separately runnable inert-sphere contact experiment with authored metric inputs. The static page and documentary reader retain their existing dependency boundary. The optional experiment uses an isolated, pinned scientific runtime; its inputs, unmodified retained model builder, runner, independent analytic verifier and observed receipts ship together. The new contact bench has its own identity and makes no claim to reproduce the private room export or execute a vendor implementation. Terms constrain their named agreements and components; historical claims, source custody, published reports, fresh simulations and physical evidence keep separate evidence classes. Versioned archives remain immutable.


## Research Studio upstream execution and review continuity, 28 November 2026

`schism/research-studio/` 0.2.3 separates upstream software executions from the existing seventeen-vendor documentary cohort. Its optional PX4 example uses an exact public upstream revision and a declared public Linux/amd64 container recipe for finite passive startup and disarmed telemetry observation. That scoped container dependency joins the earlier isolated scientific-runtime exception; the static page and documentary reader keep their standard-library/no-service dependency boundary. The reader requires source-derived implementation, build artifact, invocation, verifier disposition, scope and observations for an executed upstream record. A separately attributed reviewer report preserves the additional public-contact repetitions without promoting an uninspected raw receipt or adding overlapping episode totals.

The current vendor projection preserves all classifications and current citations while removing the unrelated personal-profile address from the superseded Dunedain attribution. The correction history remains. The active download tree retires the affected 0.2.1 and 0.2.2 archives, retains their original hashes and prior qualification identities, and publishes new versioned bytes. Historical Git commits remain unchanged. Native catalog revisions append new immutable sources and retain the preceding reader and catalog for rollback; the project-owned runtime remains the deployment authority.


## Research Studio executable continuation and complete replay, 28 November 2026

Research Studio 0.3.0 adds a complete recorded-data replay distribution and a separately invoked inert-physics checkpoint/continuation example. The latter uses the same isolated NumPy, SciPy and MuJoCo runtime already admitted for public-contact; its declared requirements and source manifest belong to examples/continuation/. The producer exports native model and integration state while the objects move. A separate explicit consumer loads that artifact and computes subsequent dynamics. SCHISM can carry the task and generated checkpoint in a stopped-application backup; each recipient supplies its declared physics runtime and authorizes execution. The read-only browser remains a review interface.

The public replay package contains its own complete inputs and modified data-only codecs, with original trace and telemetry identities retained as provenance. Its source manifest identifies this new distribution; it does not claim byte identity with the larger private 649-file task. Current review attribution identifies same-estate reruns as in-house reports, and prior published bytes remain in release history. The GPS-start alignment table describes 92 logged diagnostic flights separately from the 144 original analytical captures. New native comparison tables bind all displayed data to their declared sources.

## SCHISM supplier-control correction (2026-11-29)

Research Studio 0.3.0 is public at commit 4c1c8d281f01d35417a1ac87e1bf2e013e0f7959. Its Pages archive was fetched and matched the accepted 2,818,194-byte ZIP, SHA-256 16e6a27a8801cc0ae25a06db04f39beb07f3fa028458b486d9584088b38cd9ab. The dated supplier-control supplement preserves that entire release and historical public dossier 1.2 unchanged.

- The new schism/blueprint/ edition restores the original six ownership areas at high level, the dependency map and a proposed eight-row buyer acceptance schedule. It names Anduril/Lattice's common data layer, adds the October base award with its conditional option ceiling, and separates SDK terms from uninspected negotiated customer rights.
- The successor-publisher projection records 38 retained commands, 33 successes and five expected authorization refusals. This count is separate from the source suite. One in-house reviewer controlled all four identities on one host, with the application source supplied to the successor. Original private records remain identified by their digests.
- Application trust, update and recovery evidence supports its declared boundary. The wider six-area inquiry, Lattice-origin transfer, a separate organization assuming support and economic impact remain open.
- The front door and evidence page link the new analysis. Its standard-library builder generates static HTML from the structured blueprint and successor projection; its own qualification records the dated page checks. The existing release qualification is not rewritten as new evidence.


## Research data storage substitution, 29 November 2026

`schism/catalog-transfer/` is a self-contained, separately invoked local experiment using the existing public documentary research and inert-sphere records. Its static evidence page and deterministic source archive introduce no hosted database, account or scheduled work. An operator with local PostgreSQL utilities can start the isolated native experiment; all database state, transient credentials and logs remain outside the publishing checkout, and owned services stop on completion. Python code uses the standard library.

The source uses SQLite and the receiver uses PostgreSQL. Individual source bytes, typed entities, references, extraction bindings, citations, scoped terms, scene geometry and saved samples remain queryable. After measured withdrawal of the original local reader and its SQLite working path, the receiver writes an archived-data rescoring campaign and serves it through an exact, source-pinned copy of the Research Studio 0.3.0 browser. The receiving database backup restores original and appended work; the receiver deliberately grants roles again. The copied source and browser are local to the new directory, with no sibling runtime import.

This evidence concerns one application data model across two database engines under one organisation on one host. Independent organisational maintenance, vendor-origin production data access, system substitution, scale, concurrent migration, negotiated rights and economic outcomes retain separate acceptance criteria. The original Research Studio 0.3.0 subtree, installed readers, source catalogue and dated supplier-control blueprint retain their existing identities. The new case owns its source, finite failure controls, complete local runner, qualification record, source kit and static page.


## UFI Ground Robotics Lab, 3 December 2026

`unmanned-futures/` is a self-contained learning page independently prepared
for Unmanned Futures Institute. It uses the recipient's publicly observed
identity and vocabulary, a byte-pinned copy of the Fieldwork 2.2 classroom
rover model, and a local anonymous learning-record engine. Three pathways
preserve per-case and per-course predictions, measurements, intervention
comparisons and explanations. Imported JSON must reproduce every recorded
simulation before replacing the open notebook. Source-owned UFI assets and
open-font licenses retain their provenance. Official enrollment, school
hosting and sponsorship stay on UFI's website. No UFI adoption, physical
robot performance or measured classroom outcome is asserted. Visitor work
is never committed or uploaded. The existing full-site Pages publishers
remain the deployment authority; the added scoped workflow only checks
this tool. All source and shipped examples are steward-owned.


## "What I've built" overview page, 8 December 2026

`built/` is one static page that summarises the owner's working software in
five rows of screenshots and measured numbers, each linking to its tool. It
is a dated snapshot made to be sent as a link. It is deliberately left off
the root index, so the catalog's count of 33 tools stays true, and it is
marked `noindex`. It has no script, no data and no workflow of its own; the
existing full-site Pages publishers deploy it. Every file is steward-owned.
Figures and screenshots are as of 8 December 2026; when one changes, edit
that tile by hand as `built/README.md` describes.


## Compute Allocation Desk page, 8 December 2026

`compute-allocation/` is one static page: an allocator for AI inference
compute that prices a model on each listed accelerator and provider,
forecasts those costs and places the load, and reports its replay and
blind-test scores. It is a dated snapshot made to be sent as a link,
deliberately left off the root index and marked `noindex`. `data.js` holds
its numbers as of 8 December 2026; the allocator that writes it is not in
this repository, so a refresh replaces `index.html` and `data.js` together
by hand, as `compute-allocation/README.md` describes. The page loads fonts
from Google Fonts and nothing else. It has no workflow of its own; the
existing full-site Pages publishers deploy it. Every file is steward-owned.


## Mortgage-note transparency page, 10 December 2026

`note-transparency/` is a self-contained interactive demonstration of loan activity, fund reconciliation and investor statements. Its fixed three-loan synthetic example separates borrower receipts, acquisition cost, remittances, realized profit, distributions and investor capital. A returned-payment scenario preserves the original published statement; an independent bank discrepancy blocks a revised publication. The downloadable offline viewer embeds the same synthetic source records and calculation code. Scenario import accepts this example's schema, not arbitrary loan files. Role previews demonstrate the information layout; production authorization and source custody remain separate work.

The page is prepared for individual sharing, marked `noindex`, and kept outside the root tool catalog, following the existing shared-page pattern. All shipped files are steward-owned. Private correspondence, personal research and local deployment receipts remain outside the public tree. The existing full-site Pages publisher owns deployment; this directory introduces no backend, scheduled workflow, external library or paid service. Its README records the local model checks and offline regeneration procedure.
