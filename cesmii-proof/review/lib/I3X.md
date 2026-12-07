# i3x.js: reading a line from an i3X server, in the browser

`i3x.js` lets a plain web page read a bottling line from an i3X 1.0 server, straight from the visitor's own browser. No server of ours is involved, nothing is installed, and it uses no other script.

```html
<script src="lib/i3x.js"></script>
<script>
  AXM.i3x.readLine("https://opcua.i3x.dev/cesmii/v1", { windowMinutes: 60 })
    .then(function (tape) { /* hand the tape to AXM.report.build(tape) */ })
    .catch(function (e) { alert(e.message); });   // always a plain sentence
</script>
```

It works from a `file://` page and in Node (`require("./i3x.js")`, Node 18 or later). Options: `windowMinutes` (default 60, most 1440), `signal` (an AbortSignal, to cancel), `onProgress` (called with the step it is on), `currentOnly` (see "No history").

The server has to allow reading from a web page (CESMII's three public servers do).

## What it asks for, in order

1. **`GET /info`** - what the server is, its i3X version, and whether it keeps history.
2. **`GET /objects`** - the whole list of equipment, with each item's parent. The line and its machines are found here, by structure, never by a fixed name or id (see below).
3. **`POST /objects/related`** (`FlowsTo`) and **`POST /objects/value`** - sent together. The first asks which machine feeds which, the second reads the present value of every signal a shift report needs. If the server has no flow links, machines are put in order by the equipment number in their names (401, 402, ...), else in the order the server listed them. The tape says which (`source.orderedBy`).
4. **`POST /objects/history`**, one request for the whole window - the quiet signals: machine state, starved, blocked and the reject count. A server keeps these only where they change, so an hour of them is a few kilobytes. Every stop in the report comes from this request.
5. **`POST /objects/history`**, seven short requests - the production and input counts, each a 20 second slice, spread evenly from the start of the window to its end. A bottle counter ticks every second, so an hour of it for a whole line is several megabytes; seven slices are about a twentieth of that. They are enough to say what each machine made (last reading minus first), its running rate (the readings inside a slice), and which machine feeds which (one machine's output count stays just ahead of the next one's input count at every slice). A note in the tape says the counts were sampled.
6. Only if a count came back with fewer than three readings (a server that answers a slice with nothing when the count did not move just then): one more request for those counts over the whole window.

On CESMII's line that is 12 requests and about 0.6 MB, half of it the equipment list. The stop reason, which that server records every second, is read as a present value only.

## How it finds the line

It looks for a **machine**: an item that has, somewhere below it, both a production count (ProdProcessedCount, good_count, ...) and a machine state (the PackML execute state, or `state`). The line is the parent that has the most such machines (a name with "line", "bottling", "filling" or "packing" wins a tie). Names are compared in lower case with punctuation ignored, so `ProdProcessedCount` and `prod_processed_count` are the same. It takes, for each machine:

| signal | looks for |
|---|---|
| produced | ProdProcessedCount, good_count |
| rejected | ProdDefectiveCount, reject_count |
| consumed | ProdConsumedCount |
| state | the execute state's CurrentState, or `state` |
| blocked / starved | EquipmentBlocked / EquipmentStarved, blocked / starved |
| stop reason | StopReason |
| speed | CurMachSpeed, speed (present value only) |

Counts arrive as numbers; the unit comes from the count's own name (`bottles`, `cases`, `pallets`) and is kept on the element. A machine missing a signal is kept, and a note says what it lacks.

## What it returns

A Tape (`axm.i3x.tape/1`, described in `SHAPES.md`). Beyond the fixed fields it adds: `elements[].role` (`ancestor`, `line`, `machine`, `node`), `elements[].signal` and `machineId` on each signal, `elements[].order` on machines, `source.coverage`, `source.orderedBy`, `source.windowMinutes`, and `notes` (plain sentences about anything it left out). `requests` lists every request made, with its status, time and size.

A counter's history is kept as read (about 140 points for a busy counter) and thinned only if a server returns far more; state and flags keep only the points where the value changed. When the server says "no change" for a quiet signal, the value it holds from before the window is carried in as the one point, with its real timestamp.

## Limits

- At most **14 requests**, **2 at a time**, **12 seconds** each, **20 seconds** in all. No retries. Nothing runs by itself: one call, one read.
- If the server is slow early on, fewer count slices are asked for (three at the least). A slice that fails is left out and the note says how many were read. If the quiet signals cannot be read, the read fails with a plain sentence.
- More than 12 machines: the first 12 are read, and a note says so.
- Cancel with the `signal`; it stops at once.

## What it says when it cannot

Every failure is an `Error` with a plain `message` and a short `code`; `e.requests` lists what was tried.

| situation | message (start) | code |
|---|---|---|
| address is not a web address | That is not a web address. | `bad-address` |
| server down, wrong address, or it does not allow web pages | The server did not answer. | `unreachable` |
| 401 or 403 | The server refused the request (it answered 403). | `refused` |
| no `/info` | That address does not look like an i3X server. | `not-i3x` |
| one request over 12 s | The server took longer than 12 seconds to answer. | `timeout` |
| whole read over 20 s | Reading took longer than 20 seconds, so it was stopped. | `timeout` |
| server declares no history | This server keeps no history, so it cannot say what the machines did over the last 60 minutes. | `no-history` |
| no line found | No packaging line was found on this server. | `no-line` |
| cancelled | Reading was cancelled. | `cancelled` |

### No history

CESMII's `/uns/v1` server says it keeps no history, so a normal read stops with the sentence above. Pass `currentOnly: true` to get a tape with present values only (4 requests) and a note saying so.

## CESMII's public servers

- `https://opcua.i3x.dev/cesmii/v1`: the one the page reads.
- `https://opcua.i3x.dev/uns/v1`: answers quickly and says it keeps no history, so a normal read stops with the sentence above.
- `https://opcua.i3x.dev/i3x2ua/v1`: the same line through a second gateway. Its equipment list alone is 1.7 MB and takes about 7 seconds, so it is not offered on the page.
