# built/ — "What I've built"

One static page that shows, on one screen, the working software Jonathan
Sandhu has built: twenty tiles in five rows, each a screenshot or a measured
number, each linking to the thing itself. Made on 8 December 2026 and kept at
a stable address so it can be sent as a link.

Live: https://bigbirdreturns.github.io/axm-tools/built/

## Files

- `index.html` — the whole page. No script, no build step, and no network
  use beyond its own pictures. Four columns on a desktop, two on a tablet,
  one on a phone.
- `thumbs/*.jpg` — 17 screenshots, 800 x 450.
- `preview.png` — the picture a link preview shows (1200 x 630).

Every file is steward-owned. Nothing here is machine-owned and no workflow
writes to this directory.

## Deliberate choices

- **Not listed on the root index.** The page says the catalog holds 33
  tools. This page summarises them; it is not a 34th.
- **`noindex`.** Reachable by link, not by search. Delete the robots line in
  the page head to change that.
- **No workflow of its own.** It ships with the whole site on any push to
  `main`.

## What can rot

- **Figures.** Every number is as of 8 December 2026 or the date printed
  beside it (33 catalog tools, 60 of 61 courses, the PX4 pull request still
  open, and so on). When one changes, edit that tile's text in `index.html`
  by hand and change the date in the page head.
- **Screenshots.** They show the public pages as they looked on 8 December
  2026. A page that is redesigned needs a new 800 x 450 picture under the
  same file name.
- **Links.** Each tile links to a page in this repo, in `clifford-number`,
  in `cantos`, on `axm.tools` or on GitHub. If one of those moves, fix the
  link here.
