# Ground Robotics Lab prepared for UFI

A self-contained, working browser learning experience prepared by Jonathan
Sandhu for Unmanned Futures Institute. The page follows UFI's public corporate
identity and learning-to-program workflow. It is an independent demonstration;
UFI has not adopted it or supplied learner records.

## Use

Open `index.html` through an ordinary static web server or GitHub Pages. No
account, subscription, installation, API key or model connection is required.
Choose an elementary, school or technical pathway, make a prediction, take
measurements, try an intervention and inspect the notebook. The same
deterministic model computes every fresh run. Anonymous work stays in the
visitor's browser unless the visitor explicitly downloads it.

The notebook exports portable JSON and a readable HTML report. Import validates
the package before replacing the current local notebook. A fresh-learner action
starts a clean notebook after offering a download. Official enrollment, hosting
and sponsorship links lead to UFI's existing website; this page receives no
inquiries, donations or personal details.

## Ownership and source boundaries

All committed files are steward-owned. There are no machine-owned data feeds,
scheduled jobs, credentials or runtime dependencies on another axm-tools tool.
Visitor notebooks never enter the repository. `data/provenance.json` identifies
the official public identity sources and the retained Fieldwork 2.2 simulation
source. UFI marks and artwork remain UFI's property. Font licenses accompany
the locally served font files. The lesson and simulation are proposed teaching
material, not an assertion of UFI adoption or measured classroom outcomes.

The simulator deliberately models a bounded classroom rover. It distinguishes
command, wheel speed, supply voltage, current and floor-sensor response; it is
not a prediction of any particular physical robot. Case A and B share a slow
wheel symptom but respond to different interventions. The advanced controller
can be tested against a changed course, with exact parameters retained in each
run.

## Development and publication

Serve this directory, for example with `python3 -m http.server 8080` from the
repository root, then open `/unmanned-futures/`. Run the checks documented in
`scripts/` before committing. The existing full-site Pages publisher owns
deployment. This tool's scoped workflow only qualifies the page; it introduces
no second publisher and does not change other tools' release gates.

## What can rot

UFI may change its official identity, vocabulary, program scope or contact
routes; the provenance record dates the public reference used here. Browser
storage can be cleared, blocked or exhausted. A visible storage notice reports
that condition, and downloads remain the portable copy. JSON format migrations
must preserve previous evidence and reject unsupported versions visibly.
Browser APIs and the GitHub Pages platform may change. The page has no build
step or CDN dependencies, so another ordinary static server can serve its
complete source directory.
