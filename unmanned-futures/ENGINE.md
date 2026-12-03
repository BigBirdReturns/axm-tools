# UFI learning-record engine

Load `investigation-model.js`, then `lab-core.js`. Browser namespace: `window.UFILabCore`. Node: `require('./lab-core.js')`. These files use browser APIs and standard JavaScript only. No network connection, account, runtime package, server endpoint, or adjacent tool directory is required. The model calculates a teaching rover following a fixed guide. Every trace and measurement is simulated.

## Source boundary

`investigation-model.js` is byte-for-byte the original Fieldwork 2.2 model, SHA-256 **`9dcd935cf7823297c863e153c619b836e097ada120d029100202e27a5ccd9edc`**. It was recovered from the exact Fieldwork 2.2 ZIP, SHA-256 **`5efb862fe9ec79ce3f37b27b6171b93c1377dcb39cf5b6a12204c9f0d3b110fe`**, whose enclosed manifest verified all 68 distributed files. `lab-core.js` adds browser-local learning records and controlled action semantics. It preserves original model behavior and does not depend on the older Fieldwork `/api/store` service. Jonathan Sandhu's ownership/provenance remains applicable; this integration follows his current instruction to publish a UFI demonstration through axm-tools.

## State and selectors

```js
const Core = window.UFILabCore;
let state = Core.createState();
// Optional reproducible test setup: {id:'anon-example-0001', seed:741, now:ISO_UTC}
let view = Core.select(state, 'technical');
state = Core.dispatch(state, {type:'run', level:'technical'});
view = Core.select(state, 'technical');
```

Levels are `elementary`, `school`, and `technical`. The model internally receives `high-school` for `school`. Each level retains its own rule, selected case/course, attempt number, evidence ledger and writing. Technical case **A** is mechanical resistance; case **B** is weak supply. The user interface can label them Rover A and Rover B without revealing the cause. Other paths use a healthy rover. All paths share the same finite model.

`createState()` makes a new anonymous notebook, with a unique `anon-` identity and deterministic course seed. Default selected level is technical. Initial technical rule uses three consecutive readings; elementary and school start with one. All use 50% threshold, 12 cm/s and a latched stop. Default state contains no run or measured evidence.

`dispatch` returns a new plain JSON state and preserves the old state. Use it for changes. Its optional third argument is an exact ISO UTC timestamp for deterministic testing. `set-level` updates the selected workspace without creating a claimed learner observation. Every other action adds one immutable evidence event to that path's ledger, with a global chronological order and local sequence number. A matched repair trial records both executions inside one event. Thus one event can represent two simulation runs.

`select(state, level?)` returns an isolated copy for rendering:

| Field | Meaning |
| --- | --- |
| `level`, `phase`, `caseId`, `contextId` | Current path, practice/challenge selection, rover and unique context |
| `path` | Full path, including `rule`, `attempt`, `courseIndex`, `contexts`, `ledger` |
| `course` | Exact model course, with `path`, delivery `markStartCm` / `markEndCm`, and short dark strip |
| `rule`, `ruleFingerprint`, `ruleSummary` | Current finite controller and readable explanation |
| `interventions` | Currently applied repairs, as IDs |
| `lastRun`, `lastRunEvent` | Latest recorded run in this context; `null` before an actual user action |
| `needsRun` | No recorded run exists, or current rule/repairs differ from the last run |
| `latestTrial` | Latest matched repair comparison, including `before`, `after`, rule fingerprint and both intervention lists |
| `measurements` | All selected measurement events in the current context |
| `currentMeasurements` | Selected measurements matching the current intervention configuration |
| `latestByTest` | Most recent applicable event per test; read `event.measurement.values` and `.label` |
| `writing` | Current-context `prediction`, `notes`, and `conclusion` strings |
| `diagnosis` | Current-context `{choice, reason, at}`, or `null` |
| `events`, `runEvents` | Current-context evidence only |
| `counts` | Path events, current-context events/runs/measurements, and retained-context count |

`preview(state, level?)` returns a computed run without recording an observation. Use only for a clearly identified initial illustration or preview. The notebook should count only `select().runEvents`. A repair makes an actual matched before/after trial and records it without requiring an earlier run; its event names that action explicitly and never claims the learner previously performed a supply swap or another repair.

## Actions

```js
state = Core.dispatch(state, {type:'measure', level:'technical', test:'current'});
state = Core.dispatch(state, {type:'repair', level:'technical', repair:'release-drag'});
state = Core.dispatch(state, {type:'write', level:'technical', field:'conclusion', text:textarea.value});
```

| Type | Additional fields | Behavior |
| --- | --- | --- |
| `set-level` | `level` | Selects an independent learner path |
| `run` | none | Executes current course, rule and interventions; records exact samples |
| `measure` | `test`: `supply`, `current`, `reference`, `freewheel` | Records only the instrument the learner chose |
| `repair` | `repair`: `replace-supply`, `release-drag`, `zero-sensor` | Technical only; compares before/after with exactly one new repair and the same frozen controller |
| `restore-condition` | none | Removes current repairs; retains earlier tests, runs and writing |
| `set-rule` | `patch` | Changes allowed rule fields; previous run snapshots remain unchanged |
| `set-phase` | `phase`: `practice` or `challenge` | Returns to the retained context for this phase/course/case |
| `set-case` | `caseId`: `A` or `B` | Technical only; switches to that rover's independent repairs and writing |
| `new-course` | none | Opens a fresh challenge floor, preserves rule, begins with original fault and empty writing |
| `write` | `field`: `prediction`, `notes`, `conclusion`; `text` | Records learner writing in the current context |
| `diagnose` | `diagnosis`: `supply`, `drag`, `sensor`, `unsure`; `reason` | Technical only; retains the learner's choice and justification |
| `restart-path` | none | Starts a fresh attempt on this path; retains the previous attempt in the evidence ledger |

All actions accept `level`; omission uses `state.activeLevel`. Rule patches accept `name`, `thresholdPct` (integer 5–95), `consecutiveReadings` (integer 1–5), `latchStop` (boolean), and `speedCmS` (8, 12, or 16). The model rejects extra fields, arbitrary executable programs and out-of-range settings. Rule identity is a deterministic comparison label, not a cryptographic authenticity guarantee.

Writing is bounded to 3,000 characters per field, diagnostic reasoning to 2,000. Save field edits on blur/change or an explicit Save action. Appending a new evidence entry for every keystroke wastes the 512-event path limit. UI state can temporarily retain input drafts between these commits. Changing cases or levels should commit pending drafts before dispatching the navigation action.

## Evidence, import, and refresh

```js
const json = Core.exportJSON(state); // Readable, complete, reconstructible ledger.
const restored = Core.importJSON(json); // Throws LabError on an invalid record.
// Only replace the open state after importJSON succeeds.

let browserStorage;
try { browserStorage = window.localStorage; } catch { browserStorage = null; }
const persistence = Core.createPersistence(browserStorage, {key:'ufi-ground-lab-v1'});
const loaded = persistence.load();
if (loaded.ok && loaded.state) state = loaded.state;
const saved = persistence.save(state);
// Render saved.status/error in the product; never promise Saved when ok is false.
```

`importJSON` accepts only `ufi.learning-record.v1` and the exact model edition. It bounds file size, nesting, collections, text and action counts, rejects prototype keys, and reconstructs every event from its action. Imported samples, repairs, rule snapshots, order, measurements and final path state must exactly match replay. The importer rejects forged results and edits that no longer match the retained evidence. It preserves legitimate learner text as text, including mathematical inequality symbols and quoted markup. **Render all learner text with `textContent` or form values; never insert it into HTML.** The core does not render or execute imported text. A printed HTML exporter must escape text and embedded JSON independently.

This schema verifies internal reproducibility, not the identity of a learner or authenticity against a determined editor. All source is public and no server signs the record. The product should describe a local learning notebook, not a secure examination system.

Persistence `load()` returns `{ok,status,state,error}`; `save()` and `clear()` return `{ok,status,error}`. Statuses are `empty`, `restored`, `saved`, `cleared`, `invalid`, `quota`, or `unavailable`. Read-back prevents a silent no-op storage provider from being reported as saved. Corrupt stored data remains untouched after a failed load; the UI can offer export/import or deliberate reset. Storage failures preserve the in-memory state so the user can export it. Browser storage can be cleared by the device/browser and is not a cloud backup.

Fresh anonymous learner: replace state with `createState()` and explicitly save the new record after the interface has handled any desired export of the old one. `restart-path` keeps evidence; a new learner begins a new notebook.

## Causal reference

At a standard 12 cm/s request:

| Model condition | Loaded supply | Settled wheel speed | Motor current | Equal-push wheel travel | Reference tiles |
| --- | ---: | ---: | ---: | ---: | --- |
| Healthy | 6 V | 12 cm/s | 0.30 A | 15 cm | 82% / 18% |
| Case A, wheel resistance | 6 V | 4.8 cm/s | 0.90 A | 6 cm | 82% / 18% |
| Case B, weak supply | 2.4 V | 4.8 cm/s | 0.30 A | 15 cm | 82% / 18% |

Freeing the wheel repairs A; replacing the drive supply repairs B. An unrelated repair leaves the causal symptom intact. The model also supports a sensor offset, although neither initial technical case assigns it. Zeroing that offset has no effect on A/B. The practice delivery bay is 112–128 cm. A healthy one-reading rule stops at 51.12 cm; the three-reading rule parks at 120.72 cm. A slow unrepaired robot ends the 20-second run at 95.52 cm. Sampling interval is 0.2 s. New course geometry and delivery bay depend on the recorded seed and context.

## Verification

Run `node scripts/check-core.js`. The checks cover exact model identity, equal symptoms with distinct causes, wrong and correct matched repairs, before/after rule equality, immutable prior records, all three paths, per-case writing, rule and course transfer, attempt retention, reproducible JSON import/export, invalid/tampered import rejection, refresh recovery, explicit storage failures, and execution as a browser global without CommonJS. These checks validate software behavior. They do not establish classroom learning outcomes or public UI layout quality.
