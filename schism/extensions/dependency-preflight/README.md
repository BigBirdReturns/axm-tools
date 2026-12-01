# Signed dependency and support preflight

This extension adds a read-only prerequisite check for an existing SCHISM
application package. Its dependency-support.json is an ordinary payload file
inside the native closed inventory, covered by the package's existing Ed25519
signature. Stack 0.1.1, its application schema, keys, publisher grants, lifecycle
engine, installed applications and scientific inputs remain unchanged.

The tool verifies the package and the caller's expected publisher fingerprint,
binds the sidecar to the signed application id/version/data schema, checks its
license/support document bytes, observes OS/architecture and an explicitly
selected CPython interpreter, and hashes explicitly supplied input files. It
prints a JSON receipt to stdout and exits 0 when these technical prerequisites
pass, or 2 when they are refused. It installs nothing, initializes no operator
state, grants no authority, opens no service and runs no application command.

## Use the existing source runtime

Run the CLI using an already installed, qualified SCHISM source interpreter.
Supply the reviewed Stack 0.1.1 source folder as --controller. BASE_SOURCE.json
pins the exact native common, identity and bundle modules used for verification.
The adapter compiles those unchanged sources in memory and calls their package
inspection implementation; it adds no cryptographic format or dependency.
A changed verifier source requires a separately reviewed binding.

```sh
/path/to/schism-runtime/bin/python -B preflight.py \
  --controller /path/to/schism-stack-0.1.1 \
  --package /path/to/csv-summary-with-contract.schism \
  --publisher-key-id INDEPENDENTLY_ESTABLISHED_FINGERPRINT \
  --bind python=/path/to/recipient-python \
  --input csv-input=/path/to/prospective-input.csv
```

On Windows, select the corresponding runtime python.exe and absolute input
paths. Windows is represented by the supplied application contracts; this
extension's new qualification states the operating system it actually used.
The source controller and its existing installed cryptography dependency are
required; a standalone controller executable alone is not this tool's verifier
input. The tool does not download or create an environment.

The recipient selects a trusted interpreter through --bind; package content
cannot choose an executable for the probe. The fixed probe uses -I -S -B and
standard-library observation, with no package imports, site startup or inherited
PYTHONPATH. An optional declared interpreter hash is checked before invoking it.
This remains an operator-owned process boundary, not hostile-executable
containment. File input bindings are explicit, absolute and bounded to 512 MiB
each. They are read and hashed, and are not copied into application data.

The reusable check(package, controller, publisher_key_id, bindings, inputs)
function in preflight.py returns the same receipt dictionary without writing a
file. validate_contract(document) exposes the strict contract validator.
schema.json supplies the machine-readable structural schema and documents the
additional semantic checks. The CLI is a separate process and is the preferred
integration boundary for concurrent callers.

## Stage the actual shipped examples

stage_examples.py copies the exact existing csv-summary 1.0.0 and Fieldnotes
1.1.0 source bytes into a new directory, includes their existing Apache-2.0
license text, and adds the corresponding sidecar. It verifies the original
source hashes before writing and refuses an existing output directory. Its
source bindings are retained in the script and staging receipt. Original
application commands, manifests and data contracts stay byte-identical.

```sh
/path/to/python -B stage_examples.py \
  --schism-root /path/to/axm-tools/schism \
  --out /path/to/new-contract-staging
```

The resulting csv-summary and fieldnotes directories are ordinary application
sources. An authorized publisher can sign them using the unchanged native
command, with its operator state and package output outside application source:

```sh
/path/to/schism-runtime/bin/python /path/to/schism-stack/schism.py \
  --state /path/to/publisher-state pack /path/to/new-contract-staging/csv-summary \
  --output /path/to/csv-summary-with-contract.schism
```

The new sidecar and license are new payload bytes, so the resulting release has
its own identity. Existing published packages and source inventories remain
unchanged. The included csv-input.csv is a declared synthetic prospective input
for the actual CSV application. Preflight checks its exact hash. An operator
later supplies that file as the application's input.csv through its ordinary
data workflow. Fieldnotes has no external file requirement in this example;
the preflight does not inspect a restored notebook or validate its contents.

Both examples declare Python as recipient-supplied and support as not_committed.
The application license is identified by the actual supplied text and its hash.
The tool checks these declarations and document bytes without interpreting
legal permission or establishing a provider's service commitment. A real
support document can be included and signed with its claimed provider and
exact digest; human or organizational acceptance remains separate.

## Acceptance and authority

A passed receipt says that the selected package and supplied prerequisites met
the declared checks at observation time. It grants no scoped publisher trust,
deployment permission, legal right or support acceptance. Existing native
import/trust/deploy/run transitions remain the execution boundary. The check is
explicit and advisory; the unchanged controller does not require it. Programs
that later consume checked inputs must rebind their actual runtime and data at
execution to address changes after observation. No automatic install command or
payload hook is accepted in this schema.

The platform check covers declared OS and process architecture. The interpreter
check covers actual version/implementation and, when supplied, binary digest.
It does not qualify glibc ABI ranges, standard-library closure, driver support,
GPU execution, a clean host, customer authority, an external operator or the
meaning of an application's result. Those retain their existing programme
acceptance boundaries. A successful Fieldnotes prerequisite check also makes
no claim that its loopback port is available or that its service has started.

## Reproduce the bounded qualification

```sh
/path/to/schism-runtime/bin/python -B qualify.py \
  --schism-root /path/to/axm-tools/schism \
  --out /path/to/new-preflight-qualification
```

The qualification creates new isolated native supplier state and signs new test
packages outside the checkout. It uses the actual shipped application sources,
the native pack command and the native verifier. It checks successful CSV/Fieldnotes
prerequisites; missing interpreter/input; wrong architecture, input digest,
interpreter digest and publisher; malformed or mismatched sidecars; absent
declared license text; and tampered signed content. A signed package command
would create a marker if executed; the marker must remain absent. Every case
compares exact before/after inventories of synthetic application data, supplied
inputs, supplier state, staging sources and the package. The original Stack
source inventory and actual application sources must also remain unchanged.

QUALIFICATION.json belongs in the selected private output directory. It retains
raw native calls, all refusals and observations, source identities and the real
runtime. The test creates no application process or GPU job. All extension
source/configuration files are steward-owned under the parent SCHISM Apache-2.0
license; generated keys, packages, data and raw receipts belong to the caller's
output tree and are excluded from the distributable source.

## What can change

A new Stack verifier, application version, dependency/support schema, Python
behavior or supported platform requires a new explicit source binding and the
relevant acceptance. Preserve the old qualification and existing release bytes.
Unknown fields and schemas fail visibly. No workflow or publication is added.

## Optional bound task execution

The [bound-dispatch extension](BOUND-DISPATCH.md) connects the qualified prerequisite observation to an actual signed Python task, using the existing native Stack authorization and run lifecycle. Its [scoped qualification](BOUND-QUALIFICATION.json) records Linux receiving execution and refusal behavior. The original preflight API and controller source remain unchanged.
