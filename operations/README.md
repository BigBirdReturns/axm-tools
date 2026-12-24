# Operations

[Open Today's spice run](https://bigbirdreturns.github.io/axm-tools/operations/la-criolla/) · [Wide video](https://bigbirdreturns.github.io/axm-tools/operations/la-criolla/la-criolla-wide.mp4) · [Phone video](https://bigbirdreturns.github.io/axm-tools/operations/la-criolla/la-criolla-phone.mp4)

A plant day on one page: ingredient lots, batches, packing and customer orders. Change a source quantity, see which answers depend on it, work those answers through and preserve the decisions they replace. Save one record and reopen it in a fresh browser; every answer is recomputed before the record is accepted.

The La Criolla example uses its public products and visual identity. All recipes, quantities, orders, people and operational records are authored examples. La Criolla has not reviewed this application, and no scale, filler, ERP or customer identity service is connected. Its name and mark belong to La Criolla. The application makes no production-acceptance claim.

## Run the operation

- **Own brand:** Adobo and Sazón run through ingredient availability, blending, packing and four orders. The oregano shortage changes order 4480 from 70 to 51 feasible cases. Five dependent answers are recomputed; four remain untouched.
- **Private label:** customer-owned material, the loaded label versus the approved label, quality release, a partial order and the material to return. The second operation lives in one data file.
- **Watch, 1 min:** the application plays its own controls in time with the retained computer narration.
- **Walk me through it:** the same authored sequence waits for the visitor's actions.
- **Hand it to the next person:** save, reopen and recheck the complete history. The explicit alteration control demonstrates refusal of an inconsistent record.
- **How it is wired:** inspect each fact and the answers that depend on it.

The two downloadable films show the own-brand walkthrough in landscape and portrait. Both carry the existing narration; English VTT and SRT captions accompany them. Private-label behavior remains interactive and is exercised by the same release gate.

## What is inherited

`engine/core.js` and `engine/commons-core.js` are exact copies of the existing CESMII workbench engine. Their combined engine identity is `d64b6f02dfd23a2074d33c6a1b899514a6dce214257e7ba09f9fdcd502606207`. The original workbench verifier accepts the individual decisions produced by this operation layer.

`operation.js` joins decisions through shared source facts and carried results. `app.js`, `show.js`, `page.html` and `style.css` supply the reusable interface and guided demonstration. The company folder supplies the operation data, wording, public mark, styles, narration and films. A second company starts with those verified components and a new plant folder.

## Build and verify

Run these from the repository root with Python 3.12 or later and Node 22 or later:

```sh
node operations/test.cjs operations/plants/la-criolla cesmii-proof/workbench/verify-capsule.cjs
python operations/build.py operations/plants/la-criolla --output-dir operations/la-criolla --publish
node operations/browser-test.cjs operations/la-criolla/index.html --out /tmp/operations-browser --require-media
```

The browser runner uses an installed Playwright module through `PLAYWRIGHT` and an existing Chromium or Edge executable through `CHROME`. These are authoring and verification dependencies; visitors need only a browser. The builder uses the Python standard library. There is no cross-tool browser import or hosted backend.

The publisher runs the unchanged 79-check source suite, the original workbench verifier, a fresh build in a temporary directory, exact published-file comparisons, media identity and complete video decode, and the browser acceptance scenarios. Browser checks cover quantity correction, reservations, private-label ownership and quality holds, record transfer, rejection of inconsistent records, narration and its fallback, walkthrough actions, narrow screens and both videos. Reports and browser tooling stay outside the published repository.

`.github/workflows/operations-check.yml` qualifies relevant pushes and pull requests. The shared `.github/actions/qualify-operations` action also gates all four existing full-site Pages publishers before upload, including scheduled refreshes. A failure stops publication. Existing Cantos compatibility and unrelated release checks retain their separate ownership.

## Files and changes

| Path | Owner and purpose |
|---|---|
| `plants/la-criolla/` | Authored example operations, public brand projection, timed demonstration and canonical media |
| `engine/` | Byte-preserved inherited calculation engine |
| `test.cjs`, `plants/la-criolla/check.cjs` | Existing source and plant acceptance checks |
| `browser-test.cjs`, `check-release.py` | Browser and publication checks |
| `media-manifest.json` | Exact shipped media identities and stream expectations |
| `la-criolla/` | Committed generated HTML, narration, two MP4s, posters and captions |
| `show/record.cjs` | Recorder for the real application's timed walkthrough |

These files are steward-owned. CI verifies them in temporary copies and publishes committed bytes; it does not rewrite the operation or generate a new film during deployment. After changing a plant, rebuild its route and update the corresponding media only when its demonstrated behavior changes. Retain the prior evidence and identify the new recorded source.

Public brand and product source: [La Criolla](https://lacriolla.com/). Partner context: [CESMII project submissions and partner directory](https://www.cesmii.org/impact/rfp-project-submissions/). The application itself identifies the boundary between examples and a plant's actual records.

Jonathan Sandhu, AXM. jvssandhu@gmail.com
