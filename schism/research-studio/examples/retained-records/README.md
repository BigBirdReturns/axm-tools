# Retained records: reuse the data on your computer

This complete source example carries two kinds of recorded research through offline verification and replay. The source, data, record codecs, decoder, analytical methods and expected historical comparisons are included. Python 3.11 or newer and its standard library are sufficient.

From this directory, run:

    python -B run.py --output /absolute/path/to/a-new-result

On Windows, use a new directory such as C:\Temp\retained-records-result. The output must be outside this source package. The command writes RESULT.json, school/recording.json, hold/recording.json, the exact alignment table, manifests and an invocation record. The printed result uses artifact names rather than private filesystem locations.

## What moves through the example

The School input is one complete nominal episode retained on 27 October 2026. Two abstract agents move in a two-dimensional model over 260 recorded ticks and 26 virtual seconds. The original timeline bytes, scenario fingerprint and run identity survive the import. The public codec rechecks the recorded hash chain, time, stored transitions and causal-message identities, writes and reloads a compatible regression-candidate record, and confirms that repeating the import preserves its bytes. A deliberately altered copy fails verification.

This codec is a modified public extraction of the relevant AXM methods. It is separately identified by this distribution's manifest. The prior native School admission belongs to its historical execution; this invocation does not load the complete native School implementation. The supplied historical candidate record remains marked authority none and regression_candidate. No controller is executed, trained or promoted.

The PX4 input is the original received telemetry from two 72-flight simulator campaigns. The public decoder checks each recorded frame's checksum and recomputes the drift and altitude measures and their original comparisons. It reruns the retained analytical method; it is not an independent decoder. Projected arming, takeoff and landing fields retain their original reported status. This public example does not reverify the original full source/build closure, container execution or outgoing commands. A deliberately altered received frame fails decoding.

The original median maximum hold drifts are:

| Original host label | PX4 v1.17.0 | PX4 v1.18.0 |
| --- | ---: | ---: |
| machine-a | 4.414610477491679 m | 3.24666472799741 m |
| machine-b | 5.5787619731464915 m | 9.43568899515364 m |

The reversal is part of the retained finding. These figures do not establish a general ordering of the releases. Neighbouring start times are correlated, so the original statistical tests do not establish independent samples. Analytical comparisons use a relative/absolute tolerance of 1e-9; presented statistics round to 12 decimal places. Raw telemetry and displayed positions retain their original bytes and values.

## Why the alignment table is separate

inputs/alignment/alignment-table.json is the exact retained table from a later in-house diagnostic study of 92 logged flights. Its GPS startup-time groups explain the observed host dependence while retaining the unresolved initialization dependency. GPS startup time marks changes that occur alongside barometer, magnetometer and estimator initialization; the precise triggering module remains unresolved.

The original 144 telemetry captures lack the logs needed to measure their startup alignment directly. Matching their outcomes to the later groups remains an inference. This invocation carries and displays the later table; it does not reanalyse its ULogs, rerun those flights or add them to the original campaign's count. All measurements concern the simulator setup.

## Reading the playback

School coordinates use model-coordinate units in a square from 0 to 100. Physical metres are undeclared. The clock uses the stored virtual nanoseconds converted to seconds. The 261 displayed frames contain the initial state followed by 260 recorded post-states.

The PX4 playback selects original flight 01 from each release and source host. It retains PX4-reported LOCAL_POSITION_NED positions in metres: X north, Y east, Z down. The combined view uses only elapsed timestamps present in all four original captures after each first hold sample is aligned to zero. It interpolates no positions. The full selected trajectories remain in the recording, and the exact 144 received captures remain in the inputs. These are selected illustrative trajectories, not median trajectories.

## Source and result identities

SOURCE-MANIFEST.json covers every source, notice and input file in this public example. run.py verifies that complete distribution before using the data. SOURCE-PROVENANCE.json records the historical source artifacts and exact hashes while explicitly distinguishing the modified public implementation from the earlier 649-file private circulation payload.

inputs/school/provenance.json retains the original archive identity and member names without its former private filesystem location. The original episode timeline and all 144 received telemetry captures remain byte-identical. Location-bearing wrapper metadata has a new public identity. The original full source and build manifests remain provenance references, not claims that their entire contents are included or reverified here.

OUTPUT-MANIFEST.json identifies the generated results. INVOCATION.json records Python, operating system and execution time without a hostname or local path. Replays add zero flights, zero new episodes and zero training edges.

## Modify and carry it

This source package is editable. A deliberate change to the data or method creates a new experiment identity. Keep the original data and lineage when making a comparison, update the relevant expected records and descriptions, then run python -B manifest.py to identify the changed distribution. The manifest builder is explicit and never runs automatically during verification.

The same directory can be carried as ordinary files or packaged as a finite SCHISM task by the surrounding circulation example. The task owns its output directory; the supplied data and historical source records remain read-only inputs. The example requires no account, service, container, GPU, network connection or flight stack installation.

Apache-2.0 covers this example and its AXM-derived source. NOTICE.md identifies the modifications and retained upstream notices. No upstream PX4 binary, full controller, flight-producing script, live network adapter, training loop or external world asset is distributed.
