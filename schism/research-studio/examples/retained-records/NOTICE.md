# Source notices and modifications

This public example is distributed under the accompanying Apache License 2.0, following the Research Studio and AXM Embodied source licenses.

school_codec.py is a modified read-only extraction from AXM Embodied's danger_room.py and danger_school.py. The original module identities appear in SOURCE-PROVENANCE.json. The extraction retains recorded-transition verification and scenario-record serialization/import, and removes the active controller, simulation runner, network adapter and candidate-evaluation implementation. Portable record writes explicitly use UTF-8 and LF. The original native source files are not reproduced in full.

telemetry.py is a modified data-only extraction of the operator-authored hold-flight verifier. It retains received-frame decoding and analytical calculations, with no message sender, build, simulator or flight-launch path. It reruns the retained analytical method and does not constitute an independent decoder. run.py and manifest.py provide this public distribution's complete runner and explicit identity builder.

The nominal trace and PX4 telemetry are retained operator-generated simulation records. Their original byte identities are preserved. Metadata projected from private owner records receives a new public identity and is marked as such. Historical source/module hashes attribute those records; they do not imply the original executable or full source tree is present.

PX4 Development Team notices for the two upstream releases are retained under licenses/ as attribution for the software that originally generated the telemetry. No PX4 executable or source tree is included. These notices do not claim PX4 endorsement or substitute for the license of this separately authored example.

The earlier private School task carried Click 8.1.8 under BSD-3-Clause, including its Pallets and Python Software Foundation notices. This public data-only implementation does not include or depend on Click.
