# Shapes: Tape in, Report out

Owner: part A (report engine). `report.js` reads a Tape and returns a Report; `profile.js` turns a Report into an SM Profile (NodeSet2 XML). Field names in the brief are kept; everything below marked *optional* is an extension.

```
<script src="lib/report.js"></script>   -> window.AXM.report.build(tape)    -> Report (sync)
<script src="lib/profile.js"></script>  -> window.AXM.profile.nodeset(report) -> string (XML)
Node: const report = require('./lib/report.js'); report.build(tape)
```

## Tape (what the engine needs from i3X)

```
{
  "schema": "axm.i3x.tape/1",
  "source": { "baseUrl", "serverName", "specVersion", "readAt", "windowStart", "windowEnd", "label",
              "coverage": [[startISO, endISO], ...]          // optional, see "Time covered"
  },
  "elements": [ { "elementId", "displayName", "typeId", "parentId", "unit",
                  "current": { "value", "quality", "timestamp" },
                  "history": [ [timestampISO, value, quality], ... ] } ],
  "relationships": [ { "subject", "predicate", "object" } ],
  "requests": [ { "method", "path", "status", "ms", "bytes" } ]
}
```

### Elements the engine looks for, per machine

The engine finds machines from the tree (`parentId`), not from a list of names. A **machine** is the nearest
common ancestor of a production counter and an execution state below it. Signals are matched by the last
segment of `displayName` (or `elementId`), case-insensitive. The CESMII demo line (i3x-on-UA, PackML) names are:

| Need | displayName (PackML) | Value in `history` / `current` | Without it |
|---|---|---|---|
| Made (output count) | `ProdProcessedCount` | number, or the PackMLCountDataType array/object (`AccCount`, else `Count`; `Name` is used as unit if `unit` is empty) | machine is listed, "made" is null, note says so |
| Took in (input count) | `ProdConsumedCount` | same | no material flow from that machine; line order falls back to labels |
| Rejected | `ProdDefectiveCount` | same | figure omitted |
| Execution state | `CurrentState` whose parent is `ExecuteState` (PackML). Fallbacks, in order: `CurrentState` under `MachineryItemState`, then a `CurrentState` directly under the machine's state machine | string (`Execute`, `Held`, `Suspended`, ...) or `{ "Text": ... }` / LocalizedText | stops cannot be found; note says so |
| Waiting for infeed | `EquipmentStarved` | boolean | stops count as the machine's own |
| Blocked at discharge | `EquipmentBlocked` | boolean | same |
| Stop reason (if served) | `StopReason` (PackMLAlarmDataType `Value`/`Message`) or any element named `*StopReason*` | number or text | stop kind is taken from state + starved/blocked |
| Speed (optional) | `CurMachSpeed` | number | unused for ranking |

Also send the machine element itself and its ancestors (line, plant) with `displayName`, `typeId`, `parentId`,
so roles and names can be shown. `unit` on a counter element should be the material unit as a plural noun
(`bottles`, `cases`, `pallets`); if empty, the engine takes `Name` from the count value; if both are missing the
figure carries no unit and a note says so.

Running states: `Execute`, `Executing`, `Running`. Stopped states: `Held`, `Holding`, `Unholding`, `Suspended`,
`Suspending`, `Unsuspending`, `Stopped`, `Stopping`, `Aborted`, `Aborting`, `Idle`, `Starting`, `Resetting`,
`Clearing`, `Complete`, `Completing`. Anything else is "unknown".

### History rules

- One entry per **value change** is enough; repeated samples of the same value may be dropped.
- Include the last value **before** `windowStart` (with its real timestamp) for state, starved and blocked,
  so the engine knows the state at the start and whether a stop was already open.
- Quality `Good*` (including `Good_HistorianInterpolated`) is trusted. Any other quality, or `value: null`
  with a non-Good quality, marks the time from that entry until the next good entry as **unknown**
  (`GoodNoData` with `null` is skipped, as i3X returns it for "no change in this slice").
- Counters are read inside the window only. A counter that goes down starts a new epoch; the drop is not counted.
- If an element has no `history`, the engine uses `current` only and says in `notes` that this source keeps no history.

### Time covered

`coverage` is optional. If missing, the engine treats `[windowStart, min(windowEnd, readAt)]` as covered.
Time outside coverage is "unknown" for every machine and is never counted as stopped or running.

## Report

```
{
  "schema": "axm.line.report/1",
  "source": { ...tape.source },
  "headline": "plain sentence: which machine to check first and why",
  "window": { "start", "end", "minutes", "collectedMinutes" },
  "machines": [ {
      "id": "<machine elementId>",
      "key": "lb-403",                         // short slug from the name; used in figure keys
      "name": "LB-403 Labeler",
      "order": 3,                              // 1-based position along the material flow
      "role": "labeler",                       // filler | capper | labeler | case-packer | palletizer | machine
      "roleName": "Labeler",
      "roleEvidence": [ { "kind": "label" | "unit-change" | "flow-position" | "declared-type" | "behaviour",
                          "text": "plain sentence", "elementIds": [ ... ] } ],
      "made":    { "value", "unit", "elementId" },        // value null when not measurable
      "tookIn":  { "value", "unit", "elementId" } | null,
      "rejected":{ "value", "unit", "elementId" } | null,
      "state":   { "now": "Execute" | null, "since": ISO | null, "running": true | false | null },
      "runningSeconds", "stoppedSeconds", "unknownSeconds",
      "stops": [ { "start", "end", "seconds",
                   "kind": "hold" | "stop" | "waiting" | "blocked",
                   "states": [ "Held", ... ],
                   "causeMachineId": "<id of the machine whose stop came first>" | null,
                   "openAtStart": bool, "openAtEnd": bool } ],
      "ownStoppedSeconds",      // stopped, not starved and not blocked
      "causedWaitingSeconds",   // downstream starvation that followed this machine's own stops
      "waitedSeconds",          // this machine's starvation that followed an upstream machine's stops
      "ratePerMinute": number | null,
      "recoverable": { "value", "unit" } | null,  // stopped time at the running rate; a scenario, not a forecast
      "advice": "plain sentence"
  } ],
  "flow": [ { "from": id, "to": id, "unit": "bottles", "elementIds": [ ... ] } ],
  "firstCheck": { "machineId", "reason", "ownStoppedSeconds", "causedWaitingSeconds",
                  "events": [ { "upstreamStop": {start,end,seconds}, "downstreamMachineId",
                                "downstreamStop": {start,end,seconds}, "overlapSeconds" } ] } | null,
  "ranking": [ machineId, ... ],          // only machines that stopped; most worth checking first
  "priorities": [ { "rank", "machineId", "text", "ownStoppedSeconds", "causedWaitingSeconds", "stoppedSeconds" } ],
  "figures": { "<key>": { "value", "unit", "elementIds", "formula" } },
  "notes": [ "plain sentence about anything the source could not answer" ]
}
```

### Figure keys

Every number the page shows is in `figures`. Keys:

- `<machine key>.made`, `.tookIn`, `.rejected`, `.runningSeconds`, `.stoppedSeconds`, `.unknownSeconds`,
  `.ownStoppedSeconds`, `.causedWaitingSeconds`, `.waitedSeconds`, `.ratePerMinute`, `.recoverable`
- `firstCheck.score` (own stopped + caused waiting of the first machine), `firstCheck.causedWaitingMinutes`
- `window.minutes`, `window.collectedMinutes`

`formula` is a plain sentence (e.g. "last count minus first count in the window, 829014 - 651250").

### How the first check is chosen (same rule as the Python engine fixed on 2026-12-06)

1. Material flow: machine A feeds machine B when A's output count stays just ahead of B's input count (0 to 10% + 1), in the same unit, at every instant both were read (all instants if fewer than 3 are shared); the closest such A wins. So history readings for counters of different machines should share timestamps where the server allows (i3X history at a common interval does this).
2. A stop on B while starved is linked to A's own stop when A stopped first, B started waiting before A restarted, and A restarted before B did, with the overlap at least half of B's starved time. Stops open at the window edges are not linked.
3. Score = own stopped seconds + linked downstream waiting. Ties: more stopped seconds first.
