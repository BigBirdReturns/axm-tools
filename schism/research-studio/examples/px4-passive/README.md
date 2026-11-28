# Passive upstream PX4 case

This case builds **PX4-Autopilot v1.18.0**, commit `935addf1d6bec6e955b155494a52e7eb4b750eb3`, from the upstream repository, starts its built-in SIH simulator without selecting an airframe, observes disarmed heartbeat messages for 20 seconds, and shuts down the process. It publishes native software-execution evidence with source, build, raw telemetry and terminal-state receipts. The subject is upstream PX4; the 17-vendor review cohort and Auterion's covered-software execution count remain separate.

## Run from public inputs

Requirements: Linux x86_64, Docker with access to its daemon, Python 3.11 or later, network access during the build, and several gigabytes of free storage for upstream source, dependencies and the resulting image. The observation itself uses a container with no external network or device mounts, a quota of two CPUs and a 1 GiB memory ceiling.

From this directory:

```sh
python3 run.py --out /absolute/path/to/a-new-result
python3 verify.py /absolute/path/to/a-new-result
```

The result directory must be new. The first command builds the supplied Dockerfile, observes the process, seals its receipts, runs the independent verifier, and checks rejection of three deliberately changed receipts. A later observation may reuse that exact built image:

```sh
python3 run.py --reuse-image --out /absolute/path/to/another-new-result
```

The first build requires public Ubuntu package repositories, PyPI, the PX4 repository and its public submodules. The Dockerfile pins the official Ubuntu 24.04 linux/amd64 base by registry digest and pins the exact PX4 commit. It resolves apt and Python dependencies at build time and records their versions. Rebuilt executables may therefore have different byte hashes; the reproduced claim concerns the declared source, startup, disarmed telemetry and termination checks. Each run binds its actual executable hash to its own build record. The source archive contains neither a full upstream binary nor a private container dependency.

## Verify the bundled evidence

```sh
python3 verify.py evidence
```

`SOURCE-MANIFEST.json` binds the authored case inputs. `evidence/MANIFEST.json` binds the public result files. `evidence/execution.json` states the source and executable identities, invocation identity, scope, observations and verifier disposition. `build.json` records the exact recursive submodule objects, toolchain, resolved packages, upstream licence identity and build-log hash; the full compilation log remains with the producing run.

The observer receives on container loopback and has no MAVLink transmit path. The verifier uses a separate bitwise CRC implementation to decode every retained raw heartbeat, checks its reported fields, rejects an observed armed flag, and evaluates source, container, startup and shutdown receipts. The negative controls refresh ordinary file digests after changing the source identity, a raw heartbeat or the reported verification summary, so they test semantic verification beyond file hashing. This is independent recomputation by supplied code; an independent operator's rerun remains a distinct evidence tier.

Success establishes a source-bound native PX4 startup and passive telemetry observation. The health record preserves heartbeat system_status and the startup console, including any health warnings; it does not grade vehicle readiness. Flight performance, control behavior, hardware operation, autonomy swaps and vendor implementation comparisons fall outside this case. Historical simulator campaign counts are unchanged.

## Public source and licence

- [Pinned PX4 release](https://github.com/PX4/PX4-Autopilot/releases/tag/v1.18.0)
- [Exact source revision](https://github.com/PX4/PX4-Autopilot/tree/935addf1d6bec6e955b155494a52e7eb4b750eb3)
- [Upstream licence](https://github.com/PX4/PX4-Autopilot/blob/935addf1d6bec6e955b155494a52e7eb4b750eb3/LICENSE)
- [Official Ubuntu image](https://hub.docker.com/_/ubuntu)

`PX4-LICENSE.txt` preserves the upstream BSD 3-Clause notice, conditions and disclaimer. The public build fetches the upstream tree and submodules with their own notices intact; those source identities remain in every build record. This case makes no endorsement claim. The public base is `ubuntu:24.04@sha256:9a04f13b3f80ef056361e30868593b1cfd2279fe19e4081cb93a90bf56819d6a`.
