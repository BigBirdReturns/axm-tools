# AXM Note Transparency

An individually shared interactive example at https://bigbirdreturns.github.io/axm-tools/note-transparency/. The application follows mortgage-note activity through servicing cash, independent bank evidence, fund costs and investor allocations. Every financial and investor record is synthetic.

## Explore the application

The entry page opens the fund close and provides direct actions to inspect the paid-off loan, preview an investor statement and test a correction. The manager workspace preserves the original statement when a returned payment changes the current calculation. A separate bank-variance scenario demonstrates the publication gate. The How it works view explains the sample assumptions, operating roles, configuration inputs and documented vendor capabilities.

The numerical model uses integer US cents, a cash and historical-cost illustration, two synthetic equity investors with fixed 60/40 allocations, and an explicit profit-first distribution policy. These are demonstration assumptions.

## Reproduce the build and checks

This directory is the complete page. It uses HTML, CSS and classic JavaScript with no runtime CDN, external font or live financial API. The build and test scripts use only Node.js standard-library modules.

Run `node --test model.test.cjs` from this directory to verify the numerical model. Run `node build-offline.mjs` after changing any runtime asset to regenerate `offline.html`. The generated viewer embeds the same styles, model, public guide and application code.

The manager export records the fixed fixture identity, supported correction, bank-variance scenario and retained statement history. Opening that record in the matching offline viewer reconstructs the sample and recomputes the results. The investor export contains the selected synthetic investor account and shared fund and loan totals. Its statement schema is separate from the manager's replay record.

## Files and discovery

The runtime consists of `index.html`, `style.css`, `model.js`, `guide.js`, `app.js` and `offline.html`. This README, `build-offline.mjs` and `model.test.cjs` preserve the build and verification instructions alongside the page.

This page is intended for individual sharing and remains outside the main site catalog. Both the web entry point and generated offline viewer carry a `noindex,follow` robots directive. The canonical and Open Graph URLs point to this page on the existing GitHub Pages origin. Absolute AXM home links work from both the web page and the downloaded viewer.

## Demonstration boundaries

All actions update the current browser's local demonstration. The view selector previews the manager and investor experience; it provides no authentication. Saving a statement records a local version and sends no investor communication. Clearing a bank variance resets a test scenario.

Import accepts only the fixed synthetic fixture and its supported corrections. A live implementation requires actual servicing adapters, governing policies, persistent source records, authenticated access, identity-scoped exports and approved publication authority. Public vendor references document offered capabilities; they do not indicate active integrations or endorsements.

## Ownership

All shipped files are steward-owned. There are no machine-maintained feeds or scheduled writes. Visitor scenario state stays in that browser or in a file the visitor explicitly exports.

## What can rot

Vendor documentation and external links can change; their dated references do not renew themselves. Browser storage, download and printing behavior should be checked when those environments change. The synthetic calculations use no live market or servicing feed. Regenerate the offline viewer after any runtime change and rerun the model tests before publishing.
