# The work carries forward: one order finished in native Carbon

Live: https://bigbirdreturns.github.io/axm-tools/carbon-continuation/

One unfinished order (S00014) from the 32-order Odoo run was carried into
official Carbon Community Edition and finished there:

| Step | Result |
|---|---|
| Handover from Odoo | 1,954 accepted, 366 owed, 2,951 usable, 15 quarantined |
| Amend by 80 cases | 446 owed; requirement 2,400 |
| First shipment | 446 cases leave stock |
| Receiving | 443 accepted, 3 rejected |
| Return | 3 rejected cases into quarantine (18) |
| Hand-off | a second Carbon user takes the order and the 3 owed cases |
| First takeover program | failed (HTTP 422, wrongly recorded as done; record kept) |
| First repair | correctly refused: Carbon's confirmed-order lock left the fields unchanged |
| Second repair | reopen, edit, reconfirm, one replacement shipment, no charge |
| Final | 2,400 accepted, 2,502 usable, 18 quarantined, 0 in transit, 0 owed |
| Re-entry | finds the work finished; zero writes |

The final balance conserves the original 4,920 cases. The amendment and
receiving quantities were test inputs; the order, stock, shipment, return and
replacement are real Carbon transactions. The sales order is still "To Invoice"
and the 18 quarantined cases still await disposition. Carbon's hosted API/MCP
was not used (zero calls); everything went through the ordinary signed-in
application.

## Files

- `index.html`: the page (self-contained; runs offline once downloaded).
- `carbon-native-evidence.zip`: the Carbon programs (including both failed
  versions), native readbacks, receiving certificates, the independent review
  archive and the read bridge.
- `live-operation.html` and its `live-*` files: the earlier 32-order evidence
  browser (four models, two vendors, 76,800 accepted). The record arrives in
  two parts and is checked by hash before it renders.
- `release/`: the release receipts: native receipt, independent review (ten
  gates), browser and offline checks, hand-off, and `verify_delivery.py`.
  `release/public-edition.json` lists every file's hash here.

## What differs from the released bytes

This page was first published privately. To make it work at this address:

- `index.html` is `AXM_Carbon_Continuation.html` (sha256 `031d5c8f…`) with the
  private site address replaced by this one in five places, the footer
  "Design reference" link removed (that page was not retained), and link-card
  tags added.
- `live-operation.html` drops its "previous work" cards, whose three pages were
  not retained.
- `carbon-native-evidence.zip` is `AXM_Carbon_Work_and_Evidence.zip` under the
  name the page's receipt links to (same bytes, sha256 `de1af844…`).

`release/delivery-gate.json` and `release/external-access.json` still record
the private site's owner-only state at release time; this public copy is what
answered that open item.

Built by `build_public.py` in the run folder on W01:
`S:/Scratch/Runs/AXM-Design-20261210/continuity-carbon-20261211/continuation/axm-tools-public/`.
