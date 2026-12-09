# compute-allocation/ — Compute Allocation Desk

One static page: a working allocator for AI inference compute. Pick a model
and a speed per user and it shows the cost per million output tokens on each
accelerator and provider that lists one, a 28-day forecast, and where to
place the load. Below that it reports how the allocator scored on 2026
history it was not allowed to see, and on three weeks that had not happened
when its forecasts were written down.

Live: https://bigbirdreturns.github.io/axm-tools/compute-allocation/

Prices and benchmarks are as of 2026-12-08. The public compute ledger this
reads from is at https://bigbirdreturns.github.io/cantos/compute/.

## Files

- `index.html` — the whole page. No build step. It loads `data.js` and the
  IBM Plex fonts from Google Fonts, and nothing else.
- `data.js` — the numbers the page shows: the book for every model and
  speed, the replay results, the blind score. A dated snapshot.
- `preview.png` — the picture a link preview shows (1200 x 630).

Every file is steward-owned. Nothing here is machine-owned and no workflow
writes to this directory.

## Deliberate choices

- **Not listed on the root index.** It was put up to be sent as a link.
- **`noindex`.** Reachable by link, not by search. Delete the robots line in
  the page head to change that.
- **No workflow of its own.** It ships with the whole site on any push to
  `main`.

## What can rot

- **The date.** Everything is as of 2026-12-08. The allocator that writes
  `data.js` (forecaster, solver, replay, known-answer checks) is not in this
  repository; a refresh means running it and replacing `index.html` and
  `data.js` here together.
- **The forward test.** Forecasts for the 21 days after 2026-12-08 were written
  down and committed on that day. They can be scored after 29 December 2026;
  until then the page reports only the earlier three-week score.
- **The fonts.** If Google Fonts is unreachable the page falls back to system
  fonts and still works.
