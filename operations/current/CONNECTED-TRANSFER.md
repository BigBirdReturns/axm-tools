# Connected operating cases: transfer and continuation

Open **throughput-connected.html** or **la-criolla-connected.html** beside this file. Both HTML files carry their code, company identity, fonts, operation and invented source fixtures. They run from a local file without contacting a server. The original operating screens remain at **throughput/index.html** and **la-criolla/index.html** and link back through **Source, decision and recorded outcome**.

## Run a complete case

1. Press **Read example source**, then **Work and retain plan**. The existing configured CSV reader records the source rows; the existing operation and frozen engine calculate their consequences.
2. Press **Create local demonstration actors**, explicitly select **Local fixture supervisor**, enter an operating reason, and press **Approve this plan** or **Reject this plan**. The observer and recorder have no approval permission. This enrollment creates an example session, not a customer identity.
3. Press **Read i3X counter fixture**, then **Read dispatch fixture**. The existing i3X history reader reads local invented response objects. Counter endpoints establish the separate recorded quantities. No production quantity comes from rate multiplied by elapsed time. Dispatch records are separate interval totals.
4. Inspect the comparison and its evidence drawer. Missing, conflicting or inconsistent evidence stays unresolved; zero is a valid recorded quantity.
5. Press **Save shift record** and **Save public trust policy**. Keep the two files distinct. **Reopen saved shift** verifies the current browser's retained record. At another receiver, first load the independently supplied public policy through **Load receiver trust policy**, then use **Open shift record**. A record never enrolls its own keys. A receiver without that policy refuses the signed decision.
6. A receiving shift can import a separate outcome or correction and save the continued record. Its source rows, older outcomes and old plan remain retained. Private demonstration keys are not restored; a fresh example creates a new signing session for new demonstration approvals.

The browser's saved record has a revision check. If another tab saves first, a stale save visibly refuses and preserves that accepted record. **Download current record** retains the other tab's local work before it reopens the accepted shift.

## What the two examples establish

All quantities, source identities, record dates, keys and operating events below are invented. The fixed event day is December 24, 2026, in UTC. The reader also retains its actual local read timestamp separately.

| Case | Existing operation and input | Plan from existing law | Separate outcome |
|---|---|---|---|
| ThroughPut | Day shift; timed purge allowance 65 minutes; current sequence retained because staging space is occupied | Current sequence capacity 800 parts; grouped capacity 830; local allocation 500; export allocation 300 of 400 on hold; trim capacity 480 | Press good count 740, input 760, rejects 20; trim good count 440, input 444, rejects 4; shipments 500 local, 0 export, 420 depot |
| La Criolla | Own brand; lot G-2207 receiving quantity corrected to 250 lb | Adobo 600 lb and 200 cases; Sazon 120 lb and 53 cases; original allocation order and holds remain in force | Adobo blended 590 lb, material used 600 lb, loss 10 lb, packed 190 cases; Sazon blended 115 lb, material used 120 lb, loss 5 lb, packed 50 cases; shipments 120, 70, 0 and 0 cases for orders 4471, 4480, 4482 and 4485 |

Adobo packing inspection separately records 192 cases entering inspection and 2 rejected; Sazon records 51 and 1. These counts reconcile to their packed totals. A plan's partial order quantity is capacity available under its rules, not a claim that a shipment occurred. The table retains the original hold wording beside the separate shipment count.

The existing NCMS availability replay remains the shipyard case. Its release and closeout records keep their existing job and cutoff semantics at **ncms-shipyard/replay.html**. The factory count schema is not imposed on that case.

## Actual component interface

The connected page invokes these existing components directly:

| Component | Ownership and use |
|---|---|
| engine/core.js and engine/commons-core.js | Existing unchanged decision engine. Combined identity: d64b6f02dfd23a2074d33c6a1b899514a6dce214257e7ba09f9fdcd502606207. |
| operation.js | Existing company operation, dependency propagation, retained decision history and reopened engine records. |
| sheet.js | Existing configured CSV import, field composition, observed-time precedence, duplicate handling, conflicts and corrections. |
| plants/throughput/day.json | Existing ThroughPut day operation. |
| plants/la-criolla/own-brand.json | Existing La Criolla own-brand operation. |
| statements/cesmii/review/lib/i3x.js | Existing reader, version 1.1.0, used unchanged through its documented injected fetch interface. |
| connected/runtime.js | Case contract, source receipt envelope, immutable plan snapshot, separate outcome journal, reconciliation and verified reopen. |
| connected/authority.js and authority-fixture.js | Standard WebCrypto ES256 signatures and separately pinned example permission policy. No private key is embedded or exported. |
| connected/app.js, page.html and style.css | Explicit browser actions and receiving-shift interface. |
| connected/fixtures/throughput.json and la-criolla.json | Declared source units, mappings, synthetic i3X responses, independent dispatch totals and balance constraints. |

Each page's **Portable components and transfer recipe** drawer carries exact SHA-256 identities for its built inputs. **connected/build-manifest.json** repeats those identities with each complete HTML's hash. A hash establishes content identity; the separate authority policy establishes the scoped demonstration signer.

The page is a connected extension of the company operation. The source reader, correction history, operation answers, policy check and outcome journal participate in one retained record. Older standalone CESMII demonstrations remain separate products; their captured public-line readings are not used as these companies' production.

## Source and outcome contracts

A source upload is a JSON envelope with schema **axm-connected-source/1**, a unique **id**, **company**, **operationId**, **evidenceClass: invented-example**, **recordedAt**, and the original **csv**. Use **Save source fixture** for the exact working example. The case pins its CSV mapping and unit contract. Each row includes its reported source, reason, record ID, unit, UTC observation timestamp, UTC recording timestamp and matching shift clock. Observation must precede recording, which must precede receipt. The original CSV text is retained by the existing sheet reader. Source record IDs are unique across all received envelopes; an exact repeated row remains idempotent, while a changed row must use a new ID.

A counter fixture uses schema **axm-connected-i3x-fixture/1**. Its object/value/history responses exercise the original reader's info, discovery, current-value, relationship and history requests through injected local fetch. Each binding pins a signal ID, machine, role, unit and declared counter epoch. The recorded interval quantity is the last retained counter value minus its first. Reopen reruns the unchanged reader against the retained fixture responses and compares stable source, history, relationship and request content before accepting the derived records; elapsed request durations and the new read timestamp remain execution metadata. Both exact endpoints, valid quality, matching units and a nondecreasing sampled history are required. Missing endpoints, conflicting values or a reset leave that measure unresolved. The epoch declaration describes this invented fixture; a real source requires independently established reset and coverage semantics.

An outcome upload is a JSON envelope with schema **axm-connected-outcomes/1**, a unique **id**, **company**, **operationId**, **evidenceClass: invented-example**, and **records**. Use **Save dispatch fixture** for a valid file. Each record carries:

- A unique record **id**, a configured **metric**, **kind**, **entity**, **quantity**, and exact **unit**.
- The exact case **startAt** and **endAt**, **observedAt**, **recordedAt**, reported **who**, and **reason**.
- The same company, operation and invented-evidence declaration as the envelope.

Each quantity is an interval total for one metric. Multiple records for the same interval do not add together. Equal totals corroborate one another; unequal totals conflict. Transaction streams need an explicit upstream interval aggregation contract before this interface can receive them.

A correction has a new record ID, a later recording timestamp, a fresh reason and a **supersedes** array naming the prior record or records for the same metric and interval. The prior records stay in the journal. A correction that resolves a conflict must name the conflicting records it replaces. An unknown target, wrong unit, earlier recording time or changed interval refuses.

For example, a verified dispatch recount for ThroughPut local pickup can preserve the original quantity while superseding its first source:

~~~json
{
  "schema": "axm-connected-outcomes/1",
  "id": "throughput-local-recount-file-02",
  "company": "throughput",
  "operationId": "day",
  "evidenceClass": "invented-example",
  "records": [{
    "id": "throughput-dispatch-local-02",
    "metric": "local-shipped",
    "kind": "shipped",
    "entity": "local",
    "quantity": 500,
    "unit": "parts",
    "startAt": "2026-12-24T06:15:00Z",
    "endAt": "2026-12-24T14:15:00Z",
    "observedAt": "2026-12-24T14:15:00Z",
    "recordedAt": "2026-12-24T14:30:00Z",
    "who": "Example receiving shift recorder",
    "reason": "Dispatch recount confirms the local pickup total.",
    "supersedes": ["throughput-dispatch-local-01"],
    "company": "throughput",
    "operationId": "day",
    "evidenceClass": "invented-example"
  }]
}
~~~

This records a reported example recount. It does not authenticate the person's typed name.

## Refusal and recovery

Wrong units and impossible chronology refuse before affecting accepted state. Reusing an ID with different contents refuses; use a new correction ID. Duplicate imports preserve totals. Source conflicts stay in the existing operation's history and block approval until a later supported correction resolves them. Changed inputs invalidate approval of the earlier plan; calculate and explicitly approve a new plan. Recorded outcomes cannot rewrite the old plan. A pending, disputed or superseded current operation becomes unresolved and labels its retained approval historical, including after save and reopen.

A missing or mismatched receiver policy leaves the signed record unopened. Load the separately supplied public policy only when the receiver intends to trust that enrollment, then reopen the record. A policy placed inside the record supplies no trust. A refusal never silently falls back to a more privileged actor. See **connected/authority.md** for the exact authority scope and the distinction from Genesis and customer IAM.

After an import is refused, the picker is cleared while its refusal message and accepted operating state remain. Load the missing separate policy or correct the data, then select the same physical file again. All four import handlers preserve this retry path.

A complete reconciliation means that the declared interval totals are present, nonconflicting, internally consistent and attached to an approved example plan. It does not mean that actual and planned quantities are equal, that the customer adopted the application, or that the examples measure operating gains.

## Rebuild and verify from the source tree

Use the complete Operations source tree so the existing engine, operations, reader, fonts and builders retain their owners. Python uses its standard library; runtime checks use Node. Browser checks need an installed Chromium browser and Playwright. The same commands operate in a copied source directory.

~~~text
python connected/build.py
node connected/runtime-check.cjs PATH_TO_EVIDENCE/runtime-test-report.json
node connected/browser-check.cjs PATH_TO_EVIDENCE/browser
node connected/authority.test.cjs PATH_TO_EVIDENCE/authority
node connected/authority-browser.cjs PATH_TO_EVIDENCE/authority
~~~

Set **PLAYWRIGHT** to the installed playwright-core module and **CHROME** to the browser executable when they are not at the retained W01 defaults. Browser verification is isolated, headless and muted; external requests are blocked. **connected/make-fixtures.py** regenerates the two declared invented fixture files from their explicit totals, without customer data or a production-rate calculation.

**python one-method.py** remains the original complete company comparison builder. It requires committed measured source. The connected runtime, browser tests, authority modules and builder are explicitly included in its shared-change accounting; the original zero-common-change addition scope remains unchanged.

Acceptance at creation: 62 runtime checks across both companies and 196 browser assertions across desktop and phone, including actual file downloads, separate-policy transfer, receiving-shift reopen, correction continuation, stale-tab refusal and original-page navigation. The browser checks use literal expected operating quantities and exercise the visible controls. The authority suite supplies separate cryptographic interoperability and permission evidence. The page's embedded component manifest identifies the verified source bytes.

These examples close the local source-to-operation-to-decision-to-outcome-to-reopen path. Actual customer interfaces, accountable organizational role enrollment, operational adoption and measured field outcomes remain separate evidence requirements.
