# Research Studio

Research Studio is a local, read-only projection of retained research. It binds file identities and selected JSON values to their exact source bytes, preserves original owners and evidence classes, and exposes a browser for history, recorded campaigns, research dependencies and implementation access. It can play already recorded object positions. It does not launch simulations or imported software.

The application uses Python 3.11 or newer and the standard library. Its static browser files use no external dependencies. `research-index@1` describes this review projection; existing project ledgers remain authoritative. The optional public contact experiment has a separately declared scientific runtime and executes only through its explicit command. The optional upstream PX4 case uses a public container build recipe and a finite passive observation invocation; each example owns its prerequisites and execution evidence.

## Run the public release

The source archive includes a complete documentary sample with seventeen vendor records, four scoped terms readings and their public sources:

```sh
python examples/documentary/run.py
```

The loopback reader opens at `http://127.0.0.1:8374/`. Select **Vendor access** to inspect the finding, the named records and the terms. Use `--check-only` to validate the included bytes without starting a server.

`examples/public-contact/` contains a separately runnable experiment: nine inert-sphere releases, two authored support geometries and two timesteps. It reuses the byte-identical retained Cantos model builder, includes every input and an independent analytic verifier, and records both accepted outcomes and a deliberate changed-output rejection. Its README supplies Windows and Linux environment setup and exact commands. The public page plays retained positions from that case; running the example computes new dynamics locally. The original reconstructed-room case remains separately identified in `examples/room-reproduction/`.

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

`data/independent-review.json` retains the separately attributed written review of the 0.2.2 contact experiment, including the reported repetition on an additional recipient. Directly inspected execution receipts and the independent reviewer report retain distinct evidence classes. `data/px4-license-reading.json` identifies the exact upstream BSD-3-Clause licence and its component boundary.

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
