# Retained research fixture

This fixture carries existing public research into the catalogue-transfer test. It contains 17 authored documentary vendor records, their aggregate review, and seven source documents from the published nine-sphere continuation experiment. The records are actual retained work. Building or transferring this fixture verifies and moves recorded data; it computes no new dynamics.

## Rebuild and verify

From this directory:

~~~console
python3 -B build_fixture.py --check
~~~

Omit `--check` to rebuild `fixture.json` from the pinned bundled sources. The builder uses the Python standard library and the exact local copy of the Research Studio validator. It requires no network access, original checkout or native source directory. Rebuilding preserves the assembly timestamp in the source manifest and leaves every original observation, event, review and execution timestamp unchanged.

The retained fixture contains 25 source documents, 17 vendor records, 40 citation records representing 39 distinct URLs, four scoped terms readings and one inert-object campaign. Its nine objects each retain 146 samples, for 1,314 object-time samples and 3,942 coordinate values. Counts describe these specific source objects and do not aggregate experimental episodes.

## Input and provenance contract

`fixture.json` uses `schism.catalog-transfer-fixture/1`:

| Field | Meaning |
|---|---|
| `fixture_id` | Stable identity of this selected source corpus |
| `provenance` | Original repository, source revision, release, assembly timestamp, rights, selected-source boundary and copied-reader identity |
| `source_manifest` | Ordered entries with unique `id`, bundle-relative `path`, exact `sha256` and `bytes`, document `kind`, `record_id`, media type, rights and pinned public source URL |
| `documents` | One full parsed original object per selected source, identified by `source_id`, `kind` and `record_id`; unmapped fields remain present |
| `catalog` | A source-bound `research-index@1` projection accepted by the frozen Research Studio validator |

`source_manifest[].id` resolves `documents[].source_id` and `catalog.sources[].id`. Original JSON bytes remain in `sources/`; database-normalized values receive their own identity and cannot replace the hashes of those original files. `sources/MANIFEST.json` pins the corpus and original repository paths. The builder pins that manifest itself and verifies its Apache licence file.

The source revision is `db642c86dcfa4c9e2e0fedf1a493230938b6c45e` of `BigBirdReturns/axm-tools`. Every copied input matched the corresponding exact Git blob before fixture assembly. Its original publication subtree is `schism/research-studio/`, release 0.3.0.

The document kinds are:

- `documentary_findings`: the original aggregate findings, review history, qualifications and structured vendor cohort.
- `documentary_vendor`: one complete original vendor record, including claim scope, reported event, public citations, source qualifications and scoped terms where present.
- `continuation_experiment`: the original public experiment projection and artifact identities.
- `continuation_replay`: actual receiving timestamps and coordinates.
- `continuation_scene`: the actual executed scene carried by the producer.
- `continuation_verification`: the original retained scientific verification.
- `continuation_handover`: the public record of the existing same-estate Linux-to-Windows handover.
- `continuation_lineage`: the original source-builder relationship and dependency identities.
- `continuation_plan`: the exact plan carried by the producer.

Documentary source IDs are `public-vendor-findings` and `public-vendor-<original-vendor-id>`. The continuation IDs are `public-continuation-experiment`, `public-continuation-replay`, `public-continuation-scene`, `public-continuation-verification`, `public-continuation-handover`, `public-continuation-lineage` and `public-continuation-plan`.

## Meaning preserved by the projection

The catalogue retains all original vendor fields, including the structured citation dimensions, citation source levels, reported-event dates and participants, local execution classifications, licence scopes, sections, versions, restrictions, exceptions and limits. The original display launcher exposed a smaller projection. This fixture preserves the full source model so a receiving database can query it directly.

The continuation campaign binds its title, status, scope, metrics and notes to the original experiment document, and its replay to the complete original receiving record. Its `attempted`, `completed` and `failed` counters remain null. The existing campaign does not supply those counters.

The replay stores `frame_times_s`, 146 increasing simulator timestamps, and nine ordered `{id, r, traj}` records. Each trajectory contains 146 ordered `[x, y, z]` triples. Its declared `position` unit maps to the display's X, Y and Z units; its `time` unit maps to the saved timestamps. X/Z is a display-axis selection. The complete original units object, including its mass unit, remains in the source document. A receiver must verify this display mapping against the original replay units.

The actual executed scene differs from the example's default input. The retained producer raised one support. This fixture includes the executed scene with SHA-256 `ed814b6772e6a87f2cd7102feb5dfd18f94057c81ff9887ebf5acf2af21fb5e2`. Its identity is checked against the original experiment's artifact list, and its support geometry and object IDs are checked against the actual replay. Substituting the default scene would corrupt that relationship.

Each catalogue source uses `host: "portable-bundle"` and a relative `sources/...` path. This identifies the carried bytes. It makes no assertion that an original native source location is available. `observed_at` describes verification of those copied bytes during assembly. The source documents retain their original review and execution times; fixture generation does not recheck the cited websites.

## Frozen reader

`reader/studio.py`, `reader/web/` and `reader/LICENSE` are exact copies from the same published source revision. `reader/OWNER.json` records every copied file's original path, size and SHA-256. The builder verifies that owner file and every copied file before importing the validator. This tool has no runtime import from another tool.

The database-backed server supplies the frozen browser's `/api/catalog` response. The copied reader establishes the existing application schema and visible behavior. Independent database storage, query and continuation behavior belongs to the transfer implementation and its observed checks.

## Rights and source boundary

The authored documentary sample and application source use Apache-2.0. Short quotations and linked third-party material retain their original rights. The copied source documents retain their attributions and scoped terms readings; no linked third-party document is silently included or relicensed.

All 25 selected JSON documents are carried byte-for-byte. References within those historical records also identify other evidence in the complete published 0.3.0 release. This selected metadata fixture is not a complete scientific-runtime distribution. The existing public release remains the source for that complete experiment.

The fixture contains no private r09 catalogue, native source paths, private correspondence, PX4 implementation record or operational vehicle data. Its research subject matter includes documentary analysis of defence vendors; its computational data consists of authored inert spheres and static supports. Database transfer results describe this actual corpus and these application semantics.
