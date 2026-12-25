# no-gps-terrain/ — "No GPS, camera only: how far off is the drone?"

One static page reporting the position error of TengwarOSS's camera-only
navigation over three kinds of ground: a town (Hays, Kansas), a mountain
pass (Independence Pass, Colorado) and a forest (Great Smoky Mountains,
Tennessee). Simulated flights over real public aerial photographs, scored
against truth. Measured and published on 14 December 2026. Six real flights
(town, forest and farmland in Germany, February and June 2022) were added on
24 December 2026 from the public "Leaving the City" dataset (CC BY 4.0).

Live: https://bigbirdreturns.github.io/axm-tools/no-gps-terrain/

## Files

- `index.html` — the whole page. No script, no build step, no network use
  beyond its own pictures. Three columns on a desktop, one on a phone.
- `tile-*.jpg` — the flown tracks over each square, coloured by error.
- `tracks-*.jpg` — the same for both matchers, with per-flight figures.
- `match-road.jpg`, `match-tundra.jpg` — a camera frame beside the map
  drawn from the same place, over the pass road and over tundra.
- `season-*.jpg` — one forest spot in three public photographs.
- `camera-frames.jpg` — six frames from the simulated camera.
- `preview.jpg` — the picture a link preview shows (1200 x 630).
- `real-tracks-*.jpg` — the real flights over the 2021 map, February above
  June, coloured by error.
- `real-views.jpg` — three real frames beside the map drawn from where the
  tracker put the camera.
- `results-real-flights.tsv` — every real run, the failed one included. Its
  header lines carry the data credits; `heights` is `ground` (bare earth) or
  `surface` (treetops and roofs).
- `results.tsv` — every scored simulated run, including control runs the page does
  not show.

Every file is steward-owned. Nothing here is machine-owned and no workflow
writes to this directory.

## Reading results.tsv

One row per run. Distances are metres, shares are fractions of the flight.

- `site` — `town`, `mountain`, `forest` film the photograph draped over the
  lidar surface. `town_flat` and `forest_flat` film it on bare ground.
- `run` — flight letter, matcher (`loftr`, or `lightglue` for DISK with
  LightGlue), then `autumn` for the October 2022 forest map (otherwise the
  May 2023 one) and `dem10` for 10 m heights in place of 30 m.
- `located`, `on_map`, `bridged` — share of the flight with any position,
  with a position from the map, and carried on frame-to-frame motion.
- `med`, `p95`, `max` — position error. `side_*` is error across the
  ground, `height_med` is signed height error.
- `steady_offset`, `about_*` — the constant part of the error over the
  flight, and the scatter around it.
- `within10`, `no_map_s`, `over10_s` — share of the flight within 10 m,
  seconds without the map, seconds more than 10 m off.

Forest flights A and B with the autumn map leave the area that photograph
covers part-way through, so the page reports flights C and D instead. Runs
that never found the map have no row.

## Deliberate choices

- **Not listed on the root index.** It is a result from one project, not a
  tool in the catalog.
- **`noindex`.** Reachable by link, not by search. Delete the robots line in
  the page head to change that.
- **No workflow of its own.** It ships with the whole site on any push to
  `main`.
- **No code.** The navigation pipeline is not in this repository and is not
  public.

## What can rot

Nothing fetches at view time. The numbers are a record of one run on one
date; if the pipeline is flown again, publish the new table beside this one
rather than editing it.
