# Continue a moving physics experiment on another machine

Change an explicit scene input, compute a checkpoint while inert spheres are falling, carry the resulting native model and complete integration state, and let another MuJoCo process compute the remaining motion through contact. The receiving process produces new trajectories and final state. A separate uninterrupted run supplies the numerical reference.

This example uses the existing Cantos model builder without changes and MuJoCo 4.0.1. The default scene has nine independent spheres above a floor and two flat supports. The producer advances from 0 to 0.1 seconds; the receiver advances from that moving, pre-contact state to 3 seconds. The timestep is 0.001 seconds and samples are recorded at 50 Hz. Sphere-to-sphere collision is disabled by the retained builder. The numerical contact parameters are inherited; this example does not calibrate physical materials.

## Install the scientific runtime

Use Python 3.12 or newer. The requirements pin NumPy 2.3.5, SciPy 1.18.1 and mujoco-core 4.0.1. SciPy is included because the unchanged owner program imports it. Installation obtains the original upstream packages; this source directory carries no dependency binaries.

Windows, from the extracted Research Studio folder:

```text
python -m venv physics-env
physics-env\Scripts\python -m pip install --only-binary=:all: -r examples/continuation/requirements.txt
physics-env\Scripts\python examples/continuation/run.py --output continuation-run
```

Linux:

```text
python3 -m venv physics-env
physics-env/bin/python -m pip install --only-binary=:all: -r examples/continuation/requirements.txt
physics-env/bin/python examples/continuation/run.py --output continuation-run
```

The complete run uses separate producer, receiving, reference and verification processes. It requires a fresh output directory and returns nonzero on failure, preserving its logs and partial outputs. Computation uses the CPU with one thread per numerical library. Once the pinned packages are installed, execution is local. An existing qualified package directory may be selected with `run.py --deps PATH`.

## Change an input

Copy `examples/continuation/scene.json` to `my-scene.json`, edit a support's `max_m[2]` height, a sphere's `r_m`, or its `start_m`, then run:

```text
physics-env/bin/python examples/continuation/run.py --scene my-scene.json --output my-continuation-run
```

On Windows use `physics-env\Scripts\python`. For example, change the left support height from 0.12 to 0.18 metres. The scene still checkpoints before contact and settles at a different measured height. User inputs are copied unchanged into the producer bundle and receive their own byte identities. Source files retain their published manifest.

The bounded case accepts positive-radius spheres above static flat supports. Each projected sphere footprint must fit completely on a support or lie completely outside it. The checkpoint must precede contact. `--plan FILE` accepts a copied experiment plan with explicit timestep, checkpoint, duration, sample rate and tolerances, subject to the declared grid and size bounds. The retained model builder fixes gravity at 9.81 m/s².

## Produce here, continue elsewhere

The stage commands remain usable independently of SCHISM:

```text
python examples/continuation/produce.py --scene my-scene.json --output producer
python examples/continuation/consume.py --bundle producer --output receiver
python examples/continuation/consume.py --bundle producer --output reference --mode reference
python examples/continuation/verify.py --producer producer --receiver receiver --reference reference --report verification.json
```

Use the qualified interpreter in place of `python`. Between the first and second commands, copy the complete `producer` directory and this complete example source directory to another machine with the same pinned scientific packages. The producer's process may exit before the receiver starts.

The reusable handoff contains:

| File | Consumer contract |
| --- | --- |
| `checkpoint.xml` | Self-contained native MJCF with the measured position, orientation, velocity and time in the named `handoff` keyframe. MuJoCo loads it directly. |
| `state.json` | Exact `mjSTATE_INTEGRATION` vector, signature, dimensions and engine version. The receiver uses `mj_setState` to restore all supported integration fields, including warm-start and history state. |
| `initial-model.xml` | The exact native model parameters loaded before producer integration. |
| `scene.json`, `experiment.json` | Exact explicit configuration bytes, using metres, seconds and kilograms. |
| `producer-result.json` | Producer invocation identity, initial state, measured pre-contact samples and runtime. |
| `bundle.json` | File hashes and sizes binding the handoff to its producer and source closure. |

The named MJCF keyframe supports ordinary MuJoCo loading. Exact numerical continuation additionally uses `state.json`; a physical keyframe alone omits some integration fields. The receiver verifies every declared artifact before loading the native model. It preserves the producer identity and never synthesizes missing state.

## SCHISM task lifecycle

`schism.json` packages this directory as an explicit task. Configure `WORLD_PHYSICS_PYTHON` on each host to the qualified interpreter. If packages live in a separate existing directory, configure `WORLD_PHYSICS_DEPS`. Optional `CONTINUATION_SCENE` and `CONTINUATION_PLAN` select explicit inputs for the first invocation.

1. The first explicit invocation writes the producer bundle under `SCHISM_DATA/producer` and records `checkpoint_ready`.
2. Stop the application and carry its data using the existing SCHISM backup/restore or handover path.
3. The next explicit invocation consumes that carried bundle, computes fresh remaining dynamics, runs the uninterrupted reference and verification, and records `completed`.
4. A further invocation checks the complete result manifest and reports the terminal result without computing another run. A changed or missing recorded artifact makes that check fail.

The scientific interpreter belongs to each receiving host and is configured there. Application data contains relative artifact paths and the complete carried inputs. A failed invocation preserves its files and terminal failure state for inspection; it does not silently overwrite or restart them.

## Outputs and acceptance

The receiver writes `result.json`, `final-state.json` and `replay.json`. Replay is an existing Research Studio shape: `balls[{id,r,traj}], frames, fps` plus actual sample times and scene geometry. Recorded playback remains separate from the computation that produced those samples.

The standard-library verifier checks exact checkpoint restoration, preserved source and artifact identities, separate invocations, every continued position and velocity against corresponding uninterrupted samples, the complete final native state, contact occurrence, free fall before contact, analytic final support height, and settling. The configuration declares numerical tolerances. Counts distinguish the producer segment, receiving segment and uninterrupted reference; all use one authored configuration.

The complete runner also changes a copied state and a copied model while retaining their original declared identities. Both must be rejected before native dynamics. A third control removes a coordinate from a copied recorded sample and updates its replay digest. Exact finite-shape validation must reject it even after rehashing. These controls demonstrate integrity and shape enforcement. Hashes provide no independent authentication of a producer.

`run-summary.json` records the resulting status and metrics. `verification.json` retains each check and measured error; `negative-controls.json` retains rejection results. `RESULT-MANIFEST.json` binds every generated result file at completion so terminal checks also detect changed or missing playback and verification artifacts. A passed run proves this bounded numerical continuation, not physical calibration or general cross-version checkpoint compatibility. The receiving MuJoCo version must match.

## Source and maintenance

`SOURCE-MANIFEST.json` pins every shipped source, input, notice and document. `python examples/continuation/manifest.py` checks it; intentional source revisions use `--write` and establish a new source identity. The original builder remains pinned separately. `NOTICE.md` and `lineage.json` identify its owner, exact bytes and dependency licenses.

What can change: upstream wheel availability, supported Python/platform combinations and engine state layout. Requalify a runtime change with a fresh segmented/reference comparison. Retain the original engine version with any checkpoint that still needs continuation. Preserve failed runs and use new output directories for new experiments.
