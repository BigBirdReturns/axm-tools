# Public contact-bench experiment

This experiment drops nine inert spheres onto an authored metric scene, changes the support geometry, repeats both worlds at half the timestep, and checks the resulting trajectories against declared mathematical predictions. Its inputs, model builder, adapter, verifier and source manifest are included. The simulation uses the unchanged Cantos v3.3 plane, box and sphere builder already used by the original room work.

The authored bench has a floor and two flat supports at 0.12 m and 0.24 m. Three sphere radii, 0.01 m, 0.02 m and 0.04 m, appear at each support height. The same nine release records run in four cases: floor only and bench, each at 0.001 s and 0.0005 s timesteps. Each case advances three simulated seconds and records 151 samples at 50 Hz. Contact probes interact with the static geometry independently; the retained builder disables probe-to-probe collisions.

## Run from the downloaded source

Python 3.12 or newer and the three pinned packages are required. Create a separate environment from the source archive's root:

Windows:

```powershell
python -m venv physics-env
physics-env\Scripts\python -m pip install --only-binary=:all: -r examples/public-contact/requirements.txt
physics-env\Scripts\python examples/public-contact/run.py --output contact-bench-run
```

Linux:

```sh
python3 -m venv physics-env
physics-env/bin/python -m pip install --only-binary=:all: -r examples/public-contact/requirements.txt
physics-env/bin/python examples/public-contact/run.py --output contact-bench-run
```

The runtime consists of `numpy==2.3.5`, `scipy==1.18.1` and `mujoco-core==4.0.1`. The initial installation downloads public upstream packages. Execution thereafter uses local files and CPU simulation, with no GPU, account, API key, renderer or remote simulation service. MuJoCo's core distribution supplies its native simulation library. SciPy remains installed because the unchanged owner program imports it, although this bounded case uses only its model-building functions.

`--output` must name a fresh directory. Omitting it creates a temporary directory and prints its location. An existing qualified package directory can be selected explicitly with `--deps`; a new recipient can use the virtual-environment commands above.

## What the experiment checks

At 0.1 s, all spheres remain above their eventual supports. The verifier compares their vertical motion with free fall from rest, using the declared acceleration 9.81 m/s² and a first-order integration error bound. Halving the timestep must reduce that position error to at most 55 percent of the coarse result. The final centre height must lie within 1 mm of the declared support height plus sphere radius; final speed, horizontal drift and motion over the final half-second have separate bounds. A sphere resting above a raised support must differ from the floor-only result by that support's declared height, within 2 mm. The tolerance acknowledges numerical soft contact; the case does not calibrate a physical material.

`verify.py` runs in a separate process, uses only the Python standard library and imports no simulator. It derives the predictions from `scene.json` and `experiment.json`, checks recorded positions and velocities, and verifies source and output identity. `run.py` then changes one copied final height by 2 cm and updates that copy's artifact digest. The independent geometric prediction must still reject it. The original accepted result remains unchanged.

The output directory contains `results.json`, four `replay-*.json` files, the actual MuJoCo models as XML, the attempt record, `verification.json`, `negative-control.json` and `run-summary.json`. Replay files preserve the Research Studio `{balls:[{id,r,traj}],frames,fps}` shape and add metric scene geometry. The main result retains unrounded positions and velocities. Verification can be repeated without simulation:

```sh
python examples/public-contact/verify.py --out contact-bench-run --report contact-bench-run/verification-again.json
```

## Scope and source identity

This is a new authored experiment connected to the existing physics source. It supplies a public, repeatable geometry-to-dynamics comparison. The original reconstructed room, its private height field and its retained 165-object trajectories are a separate case. Nine initial records repeated across two worlds and two timesteps produce 36 object trajectories, rather than 36 distinct initial conditions. The counting record defines those units explicitly.

`lineage.json` identifies the unchanged 23,412-byte owner program by SHA-256. The source manifest pins the ten files that define this experiment. Altered source is refused until a deliberate new revision is recorded. To extend the experiment, copy the directory, change the declared inputs or plan, and run `python manifest.py --write` there; subsequent results carry that new manifest identity. Changes to the owner engine also require a truthful update of its lineage declaration.

The authored source and scene use the enclosing release's Apache-2.0 licence. Upstream packages retain their own licences and bundled notices, linked in `lineage.json`; their binaries are downloaded from their original distributions rather than repackaged in this archive. Runtime versions, platform family and measured residuals belong to each run's receipts. The release qualification records the environments actually exercised.
