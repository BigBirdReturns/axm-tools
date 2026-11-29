# Research data exit 0.1.0

This separately invoked local experiment transfers an existing research corpus from SQLite into PostgreSQL, continues useful research after the source reader stops, and restores that continued work from the receiving database's own backup. The public page presents the retained execution evidence and complete source kit.

The corpus contains actual previously published work: 17 documentary research records with their original citations and scoped terms readings, and the recorded positions of nine inert spheres. Its 25 original JSON documents contain 1,314 object-time samples. The fixture carries those bytes and their provenance. The computation analyses saved samples and performs no new simulation.

## The data boundary

The source implementation uses SQLite. The receiver uses PostgreSQL, its own relational tables, SQL queries and permissions. Both reconstruct the catalogue expected by the exact copied Research Studio 0.3.0 browser. The experiment tests one application data model across two actual database engines.

Individual records retain canonical typed JSON alongside native relational identities, references, bindings, citations, terms, objects, supports and trajectory samples. Original source bytes retain separate SHA-256 identities. This combination preserves fields that the current display does not use while making the scientific and documentary relationships queryable.

The receiver performs a new calculation after the source stops: each object's sample count, first and last timestamp, minimum and maximum recorded height, final height, radius, underlying support height and final clearance from that support. It writes a source-bound campaign classified as archived-data rescoring and exposes it through the unchanged reader. These are new calculations over existing observations, with their original experimental scope retained.

The evidence establishes an in-house research-data storage substitution. Wider system supplier replacement, another organisation assuming maintenance, a vendor-origin transfer and any procurement or valuation effect remain separate open questions. Documentary records about defence suppliers remain documentary records; the exercised computational data consists of inert objects and static supports.

## Run the complete case

The qualified execution profile uses Linux, Python 3.11 or newer, SQLite supplied with Python, and locally installed PostgreSQL server/client utilities. The retained receipt identifies the exact observed versions. PostgreSQL 18 is the tested major version. The optional browser check needs Node 22 or newer and Chrome or Chromium.

The runner creates a private cluster in a new output directory, listens on a private local Unix socket, creates its own database roles and stops every owned process on completion. It never selects an existing database cluster and installs no software. Run it as an ordinary account permitted to start PostgreSQL.

After extracting the source kit:

~~~console
cd research-data-exit-0.1.0
python3 -B build_fixture.py --check
python3 -B run_case.py \
  --output ../research-data-exit-run-001 \
  --pg-bin /usr/lib/postgresql/18/bin \
  --browser \
  --chrome /usr/bin/google-chrome \
  --node /usr/bin/node
~~~

The retained browser qualification used a second normal supervised job because the original combined database/browser job exhausted its 128-task allowance. The host limits and browser sandbox remained unchanged. To reproduce that execution arrangement, add `--external-browser` to the first command. Once the runner writes `BROWSER-REQUEST.json`, execute its argv in a separate job with its own resource allowance:

~~~console
python3 - <<'PY'
import json, subprocess
from pathlib import Path
request = json.loads(Path("../research-data-exit-run-001/BROWSER-REQUEST.json").read_text())
raise SystemExit(subprocess.run(request["argv"]).returncode)
PY
~~~

The parent retains the receiving database and reader while it waits for that run-specific browser receipt, then completes backup, restoration and cleanup. Its finite deadline fails the case if the browser does not return. A regular local environment with sufficient process capacity can use the single-command `--browser` form above.

Choose a new output directory outside the source kit for each run. Omitting `--browser` exercises the native transfer and HTTP checks and records the visual browser check as `not_requested`. A nonzero exit indicates a failed case; `QUALIFICATION.json` retains the completed checks, failure and cleanup state.

The source reader runs on an automatically chosen loopback port. After export and import acceptance, the runner stops that process and moves its SQLite working file into a retained-origin directory. It proves that the old endpoint refuses connection before requesting the new PostgreSQL analysis. The original file remains retained for audit. This is a measured source-service withdrawal under one operator's control.

The fresh receiver process reads its catalogue from PostgreSQL. Native SQL produces the analysis, a restricted writer role appends it, and the original browser displays it. The receiver's native custom-format backup is restored into a fresh database. The receiving operator deliberately reissues reader/writer grants after restore; database content and authorization policy retain distinct owners.

## What acceptance checks

| Property | Observed operation required by the runner |
|---|---|
| Complete selected input | Verify all 25 selected source identities, original bytes, record identities and declared source bindings |
| Typed values | Preserve null, missing, Boolean, integer and fractional values, array order and source text |
| Scientific meaning | Retain actual timestamps, units, executed scene, source links, scope and historical verification |
| Documentary meaning | Retain claim classification, citations, date basis, terms scope, restrictions, exceptions and limits |
| Native relational use | Query claims and citations; join saved trajectory samples to the actual scene geometry |
| Independent calculation | Compare both engines' answers with a separately implemented calculation from the original documents |
| Refused invalid transfers | Reject corrupted and semantically inconsistent bundles without committing a new receiving schema |
| Accepted-state retention | Verify the already accepted receiving data remains unchanged after failed imports |
| Actual recipient authority | Authenticate distinct database roles; refuse reader writes and writer changes to predecessor data |
| Work after withdrawal | Stop the source endpoint, withdraw its working database path, then append and display new rescoring |
| Recovery | Restore the original records and new work from a receiving PostgreSQL backup |
| Visible application behavior | Load, filter, inspect provenance, replay recorded samples and refresh in the copied browser |

The exchange manifest can be pinned through a separately retained SHA-256. That pin identifies the transferred snapshot. It does not establish an outside organisation's identity or the truth of documentary claims. The local source files and exact transformation rules provide the evidentiary authority for this case.

The original reader validator uses ordinary Python equality in some projection comparisons. The transfer layer adds type-sensitive canonical comparisons and independently verifies the displayed replay's units against its source. Tests specifically exercise distinctions that ordinary equality could collapse.

## Files and ownership

| Path | Responsibility |
|---|---|
| `transfer.py` | Validated relational normalization, SQLite source, transport, PostgreSQL receiver, native queries, rescoring and backup |
| `run_case.py` | Isolated real-engine execution, independent numeric oracle, source withdrawal, HTTP, role and restore checks |
| `qualify_controls.py` | Independently constructed malformed inputs, atomic refusal checks and actual database privilege tests |
| `reader_server.py` | Read-only loopback adapter that loads and validates current database data for each catalogue request |
| `check_browser.cjs` | Desktop and mobile checks against the actual receiving reader |
| `build_fixture.py`, `fixture.json`, `sources/` | Reproducible selected corpus, exact source bytes and source identities |
| `reader/` | Exact locally copied Research Studio 0.3.0 validator and web assets, identified by `OWNER.json` |
| `FIXTURE.md` | Source boundary, field contract, provenance and rights |
| `evidence/` | Bounded public projection of the retained qualification, queries and independent oracle |
| `build_release.py` | Deterministic source archive, public evidence page and file identities |

All runtime imports remain inside this directory. The optional native PostgreSQL experiment leaves the hosted page static and introduces no hosted service, shared account, activation key or scheduled job. The accepted Research Studio 0.3.0 release and installed reader services retain their own identities.

The Python API supports use outside the complete case:

~~~python
from pathlib import Path
import transfer

transfer.build_sqlite(Path("fixture.json"), Path("/private/run/origin.sqlite"))
manifest = transfer.export_sqlite(Path("/private/run/origin.sqlite"),
                                 Path("/private/run/exchange"))
# pg identifies a separately provisioned receiving database and local credentials.
transfer.import_postgres(manifest, pg, expected_manifest_sha256=trusted_manifest_sha256)
transfer.grant_roles(pg, reader="catalog_reader", writer="catalog_writer")
answers = transfer.query_postgres(reader_pg)
catalog = transfer.catalog_postgres(reader_pg)
~~~

The `pg` dictionary supplies `host`, `port`, `dbname`, `user`, `password`, and the direct `psql` path. The default schema is `schism_transfer`. The importer requires a new schema, validates the complete snapshot and commits it atomically. A receiving schema is an accepted snapshot with append-only analysis tables, rather than a live replication channel. Keep connection files outside the source kit with access restricted to the operator.

## Evidence limits

The retained execution uses two independent database engines under one organisation on one host. The receiver shares the defined application contract and authored Python transfer implementation with the source; the independent source-file oracle checks the scientific query result. This differs from two independently authored application implementations or an external recipient assuming support.

The fixture selects 25 original public JSON documents. Historical records also reference artifacts in the complete Research Studio release that are outside this selection. Preserving those references establishes metadata continuity; the complete scientific runtime and every external cited document remain outside this transfer boundary.

The test exercises a finite corpus, explicit single-writer append and bounded invalid inputs. Production-scale performance, online migration, concurrent source updates, cross-provider ACL equivalence and operational availability require separate acceptance. PostgreSQL owners and administrators remain capable of changing their databases. Restricted application-role results describe the granted roles, with the same local operator retaining administrative control.

The source documents retain their original review and execution dates. Transferring and checking them does not reread outside websites or renew scientific observations. The new campaign records archived-data analysis only.

## Source and licence

The authored implementation and the copied authored source use Apache-2.0. Original short quotations, linked material and upstream database/browser software retain their own rights. See `LICENSE`, `sources/LICENSE`, `reader/LICENSE`, and `FIXTURE.md`.

Relevant database contracts: [SQLite value types](https://www.sqlite.org/datatype3.html), [PostgreSQL 18 JSON types](https://www.postgresql.org/docs/18/datatype-json.html), [PostgreSQL privileges](https://www.postgresql.org/docs/18/ddl-priv.html), and [PostgreSQL backup](https://www.postgresql.org/docs/18/backup-dump.html).
