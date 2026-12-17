# AXM Playback: retained purchase-order replay

[Open Playback](https://bigbirdreturns.github.io/axm-tools/playback/) · [Receipt-reversal example](https://bigbirdreturns.github.io/axm-tools/playback/#order=4507001688_00020&step=4)

Playback reconstructs what a recorded purchase-order history supports at each step. This release uses the public, anonymized **BPI Challenge 2019** log of purchasing events from 2018. Its single HTML file includes the full-log summary, 656 selected examples and the replay engine. Open `index.html` locally to rerun those examples offline.

## Evidence and scope

The retained full run covers **251,734 order lines**, **76,349 purchase orders** and **1,595,923 events**. Independent Python and JavaScript implementations produced matching case and result digests for every line. The browser recomputes all **656 embedded examples** on load and when **Recalculate again** is clicked.

Under the authored checks, **3,645 lines are flagged for review**, **246,997 have no authored finding**, and **1,092 possible return or credit lines are set aside**. Engine agreement establishes consistency of the implementations, not an accuracy rate or proof of financial loss.

- **3,427** lines have an order recorded after the vendor's invoice date. This sequence may be routine at the source company.
- **147** lines have invoice clearance with no positive net receipt count where the line requires a receipt. The guard excludes **1,044 two-way-match lines** and **14,498 consignment lines** from this receipt requirement.
- Checks overlap; their counts are not disjoint categories.
- Review teams are suggested mappings. Open and closed states are inferred. These labels do not authenticate responsibility or establish institutional approval.

The featured line, `4507001688_00020`, records a goods receipt, its cancellation, a later invoice receipt and eventual invoice clearance while the net receipt-event count remains zero. Step controls expose the evidence at each transition.

## Source and limits

**BPI Challenge 2019**, published through 4TU.ResearchData under **CC BY 4.0**. Names were anonymized and monetary values scaled. The selected examples, replay logic and presentation are AXM's derived work.

- [Dataset and DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1)
- [Source process documentation](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The source contains scaled monetary values for individual events. This implementation checks sequence and presence; **amount reconciliation and allocation across receipts, invoices and clearances are not implemented or validated**. Displayed values are scaled source units, not original prices. The source excludes approval workflows and does not capture original decision rationale or evaluated alternatives.

The embedded-data digest checks retained-data consistency. It does not authenticate source origin or cover the whole HTML file and engine. The review release's full-file SHA-256 is `c008c463388c38e26b2ebbc233b4d2bf84fc9c0f553b1298606ae61cfb477145`.

This is an inspectable prototype using public records. Independent receiving, obligation continuation and authenticated record mechanisms elsewhere in AXM remain separate proofs. This page does not write to source systems.

## Files and ownership

- `index.html`: complete static application, authored presentation, engine and selected data.
- `scripts/purchase_flow.py` and `scripts/purchase_flow.js`: preserved independent replay engines.
- `scripts/source_bpi2019.py`: Python source adapter; the JavaScript module embeds its adapter.
- `scripts/ingest.py`, `scripts/replay_all.py`, `scripts/replay_all.js`: optional full-log reproduction.
- `scripts/verify_embedded.cjs`: standard-library Node verifier for all 656 examples.
- `data/qualification.json`: release scope, checks and digests.

All files are steward-owned; no scheduled process writes this directory. Obtain the full source log from its DOI and place regenerated files outside the published repository.

## Reproduce

From the repository root:

```sh
node playback/scripts/verify_embedded.cjs
```

This verifies the published file, embedded engine and data digests, and reruns each selected case. With the public XES source and an existing scratch directory, reproduce the full-log outputs:

```sh
python3 -I playback/scripts/ingest.py /absolute/path/BPI_Challenge_2019.xes /absolute/scratch/orders.jsonl
python3 -I playback/scripts/replay_all.py /absolute/scratch/orders.jsonl /absolute/scratch 4
node playback/scripts/replay_all.js /absolute/scratch/orders.jsonl 2019-01-18T13:34:00.000Z /absolute/scratch/js-digests.txt
```

Python retains case and run digests in `results.jsonl`; JavaScript retains the corresponding digests. These commands leave the published page unchanged.

## Publication and what can rot

The existing Pages workflow publishes this directory. There is no tool-specific build, backend, CDN dependency, external font, telemetry or live feed. Source links and hosting may change; the saved HTML remains usable locally. Browser JavaScript support can change, so recheck visible behavior and the Node verification before revising a release. The 2018 source and 2019 cutoff remain fixed historical evidence.

Reviewed edition, 17 December 2026. The original replay engine and embedded data remain unchanged; presentation qualifies findings, monetary values, inferred review mappings and digest coverage.
