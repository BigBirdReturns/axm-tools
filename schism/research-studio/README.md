# Research Studio

Run experiments locally, keep their inputs and results, and carry usable simulation state to another operator. Research Studio 0.3.0 ships complete runnable examples, source-bound result inspection and the existing SCHISM application handover interface.

The included physics example exports a native MuJoCo model and complete integration state while inert objects are moving. A receiving process loads that artifact and computes subsequent motion through contact. The recorded-data example ships every required source and input for rechecking one nominal episode and 144 original PX4 telemetry captures. The browser remains a local, read-only view of retained records; each computational action requires its explicit command.

## Run the complete recorded-data example

Python 3.11 or newer and the standard library suffice. From the extracted archive:

```sh
python examples/retained-records/run.py --output retained-replay
```

The program verifies its complete source/input manifest, the original nominal trace and all 144 received telemetry captures. It writes analytical results, recorded trajectories and a compatible historical curriculum record into a fresh directory. Its modified public codec has its own identity; historical native School admission retains its separate scope. The included GPS alignment table describes a later 92-flight diagnostic study and remains separate from the original 144 captures. See [the complete example](examples/retained-records/README.md) and [its source manifest](examples/retained-records/SOURCE-MANIFEST.json).

## Compute and continue a new experiment

Python 3.12 or newer and the pinned scientific runtime are required. On Linux:

```sh
python3 -m venv physics-env
physics-env/bin/python -m pip install --only-binary=:all: -r examples/continuation/requirements.txt
physics-env/bin/python examples/continuation/run.py --output continuation-run
```

On Windows:

```powershell
python -m venv physics-env
physics-env\Scripts\python -m pip install --only-binary=:all: -r examples/continuation/requirements.txt
physics-env\Scripts\python examples/continuation/run.py --output continuation-run
```

The runner computes a moving checkpoint, starts a separate receiving process from that state, computes an uninterrupted reference and compares the observations. Its output includes a native MJCF model, the complete supported integration vector, exact configuration bytes, trajectories and verification.

Copy `examples/continuation/scene.json` to `my-scene.json`, edit a support height or an inert sphere's declared size or starting position, and pass `--scene my-scene.json`. Inputs receive their own identities without changing the published program. The [continuation README](examples/continuation/README.md) gives the separate produce/consume commands and the supported scene domain.

The same example contains a SCHISM task manifest. Its first explicit invocation writes the moving checkpoint. A stopped-application backup carries its code and data to a recipient, which configures its local scientific interpreter and authorizes execution. The next explicit invocation computes the remaining dynamics. Completed data is terminal: another invocation verifies its output manifest and reports the existing result. The [SCHISM runtime and operator guide](https://bigbirdreturns.github.io/axm-tools/schism/) provide the separately installed application controller.

## Inspect the public records

```sh
python examples/documentary/run.py
```

The loopback reader opens at `http://127.0.0.1:8374/`. Select **Vendor access** for the documentary findings and scoped terms. Use `--check-only` to validate the included documentary bytes without starting a server. The public release page also shows the fresh continuation, complete replay and five-row GPS alignment table, each with its own source and scope.

The reader requires Python 3.11 or newer and the standard library. Its static browser files use no external dependencies. `research-index@1` describes its review projection; original project ledgers remain authoritative. Optional comparison tables bind their title, scope, columns and rows to declared source bytes and withhold values when those bindings fail.

The earlier [public contact experiment](examples/public-contact/README.md), original room-reproduction adapter and passive upstream PX4 example retain their own identities and prerequisites. The continuation example reuses the same unchanged Cantos model builder and isolated scientific-runtime family. No supplied example represents a vendor-product execution.

## Collect and verify

Create a private collection specification with `read_roots`, explicit `sources`, and a `catalog` template. Keep private paths, conversation material, assets and generated catalogs outside this source directory. A source can declare `expected_sha256`, `expected_bytes` and JSON-pointer `extract` bindings. Component, campaign, lineage, dependency, vendor, optional finding and optional implementation `derive` bindings reference those extracted fields. Collection hashes and extracts from the same bounded byte snapshot. Verification checks both the original bytes and the retained projections.

```sh
python app/studio.py collect --spec /private/collection-spec.json --output /private/catalog.json
python app/studio.py verify --catalog /private/catalog.json --root /original/source/root --output /private/verification.json
python app/studio.py serve --catalog /private/catalog.json --port 8374
```

Open `http://127.0.0.1:8374/` on that computer. The server accepts read requests only and exposes the declared catalog plus its fixed browser assets. It does not expose arbitrary source files. The OS account is the local privacy boundary; this is not an internet or multi-tenant service.

File identity checks establish which source was inspected. Historical claims and scientific acceptance retain their own scope. Campaign totals remain separate. A vendor's executed state requires source-derived implementation and invocation identity in a distinct execution record. That attribution still requires domain review before it establishes capability.

## Upstream software execution

`examples/px4-passive/` declares a separate upstream implementation case. It builds the exact PX4 v1.18.0 revision from public source, retains resolved dependencies and the resulting binary identity, and observes finite disarmed startup and heartbeat in an isolated local container. Its standard-library verifier checks retained source/build/run relationships and a deliberately altered receipt. The case README states the observed platform, setup, limits and exact invocation. This is an upstream PX4 record; the seventeen reviewed vendors retain their documentary evidence and execution states.

The optional `implementations` catalog collection presents each observed execution separately from the vendor cohort. An executed record requires a verified `execution_record` source with matching implementation, version, source commit, binary digest and invocation identity, a matching accepted verifier disposition, and source-derived scope and observations. The reader displays the recorded result and source links; it never invokes the software. A source-only record retains its own state. These fields establish the particular observed execution, with capability claims bounded by the actual case.

`data/independent-review.json` identifies the additional same-estate repetitions as an in-house reviewer report, including their reported scope and evidence boundary. The prior published attribution is preserved in release history. Directly inspected execution receipts and an attributed written report retain distinct evidence classes. `data/px4-license-reading.json` identifies the exact upstream BSD-3-Clause licence and its component boundary.

## Existing SCHISM lifecycle

`app/schism.json` packages this viewer as a SCHISM service with a loopback health endpoint. Use the existing SCHISM runtime and its documented signing and authority model. Pack only the explicit `app` directory. Its generated catalog belongs in the recipient's persistent `data/research-studio/catalog.json`, outside the code package.

First deploy the service into an empty application data directory so SCHISM records its declared schema. The reader starts without inventing a catalog: its interface reports unavailable data until the verified catalog is placed in the displayed data directory. The health endpoint describes reader readiness; `/api/catalog` validates every returned catalog and reports an error for missing or invalid data. A stopped-application backup carries the code and data to a separately initialized recipient, which independently authorizes the original application publisher. Keep the recorded source-host identity when moving a catalog; local browser playback on the recipient does not reverify unavailable source paths or rerun the historical experiments.

## Evidence and presentation

Components and lineage link to exact source references. Campaigns can carry additional declared metrics and optional playback. The native retained-film shape `{balls:[{traj:[[x,y,z],...]}],frames,fps}` remains unchanged in the catalog and is normalized only for display. Coordinates retain their declared units, including undeclared units. `replay_context.display_axes` can select two distinct named axes for display; existing records default to X/Y and the contact experiment declares X/Z. Recorded playback and new dynamics are different evidence classes.

Optional `findings` records carry source-bound conclusions alongside the underlying rows. A finding with `kind: "vendor-summary"` appears above the vendor table with `title`, `summary`, `metrics: [{label, value, scope}]`, `notes` and source references. Its counts describe the full reviewed roster while search and project filters select the rows below. The table exposes each vendor's published-demonstration class separately from its local execution state. Findings whose referenced source identity is unverified retain their source links while their values remain unavailable. Existing catalogs without findings remain valid.

Each vendor can carry source-derived `terms` readings. The reader presents the covered object, control, exceptions, exact sections and source version together. A reviewed SDK agreement, an approved distribution program, a separately licensed component and a customer-specific order retain their distinct scope. Missing terms readings remain visibly missing. A changed source clears its derived values; altering an exception fails the same projection check as altering a finding. These records describe documentary evidence and do not assert that a particular operator accepted an agreement.

## Dependencies and extension

The optional physics example pins its packages in an isolated local environment. This bounded exception supplies a real scientific solver while the reader and static page remain independent of hosted services, accounts and activation keys. The archive contains source and authored inputs; upstream package distributions supply their own binaries and notices. The separately invoked PX4 example builds upstream source within its declared Linux/amd64 container recipe and records resolved toolchain dependencies. Its container setup uses public upstream services; it supplies no private image, hosted account or activation requirement. Initial setup downloads those packages, and subsequent experiment execution uses local files. Versioned manifests identify a run's inputs. A deliberate extension creates a new manifest and new result identity; the sample documentation explains that transition.

## Validation and ownership

```sh
python -m unittest discover -s tests -v
```

The focused tests check source drift, extraction identity, projection tampering, provenance resolution, execution claims, overlapping counts, native playback preservation, read roots and actual loopback HTTP behavior. Browser acceptance belongs to each installed release and data projection.

All source files in this directory are steward-owned. Collection outputs and source specifications remain in the operator's private project records. An installed service keeps operator state, locked dependencies and receipts in a durable project runtime directory. `supervise_service.py` provides optional OS service supervision for an explicitly deployed SCHISM service. It starts through the controller, observes its state and stops through its generation-checked lifecycle; an operator stop is terminal for that supervision session. Task applications require their own explicit invocation and are never resumed by this supervisor. Apache-2.0 applies to this application source; source documents and scene assets retain their original rights.

The supervisor is qualified against SCHISM Stack 0.1.1. It also binds shutdown to the adopted release and run identity because a start/stop cycle does not advance the controller generation. Its guarded worker uses that version's ordinary durable stop path and application lock; this private API dependency fails closed for another controller version. See `QUALIFICATION.md` for the observed acceptance boundary. A service-manager start, including boot, explicitly starts the selected reader; an operator stop during supervision ends that session without automatic restart.

## Distribution history

Version 0.2.3 removes an unrelated personal-profile address from a superseded Dunedain attribution while retaining the correction event and current company/participant sources. The active download tree retires the affected 0.2.1 and 0.2.2 ZIPs. Their exact identities remain in `data/retired-distributions.json`, and the prior 0.2.2 qualification remains in `data/release-history/release-0.2.2-acceptance.json`. Historical Git commits, already downloaded copies and external caches remain separate copies. New release bytes receive their own manifest, checksum and acceptance record.
