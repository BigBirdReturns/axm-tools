# Signed task dispatch with bound inputs

This extension connects the existing signed-prerequisite check to the Python
command that a recipient actually runs. SCHISM Stack 0.1.1 continues to own
package verification, publisher authorization, application generations, task
timeouts, process cancellation and retained execution history. The new launcher
is an ordinary signed application payload. The controller and its trust store
retain their existing formats and behavior.

The recipient chooses an exact application release, publisher fingerprint,
Python executable and input files in a local binding document. The launcher
rechecks the retained signed package and activated directory, checks the selected
Python executable against the recipient's SHA-256 expectation, verifies every
input against the signed prerequisite contract, and copies those inputs into
the current native run's work directory. The declared Python script receives
the snapshot paths. Its receipt records the executed command, executable,
snapshot identities, exit status and original prerequisite observations.

## Files and contracts

- `bound_task.py` is the signed payload launcher.
- `preflight.py` and `BASE_SOURCE.json` retain the previously qualified native
  verifier and prerequisite observations, unchanged.
- `dependency-support.json` uses the existing closed v1 prerequisite schema.
- `dependency-dispatch.json` selects one signed Python script and assigns a
  unique safe relative destination to every input snapshot.
- A private operator binding document supplies the installed controller source,
  selected release/publisher, Python path and digest, and actual input locations.
  It is supplied through ordinary Stack configuration as `AXM_DISPATCH_BINDINGS`.
- `stage_bound_examples.py` builds explicit CSV and passive replay applications
  from the existing source owners. `qualify_bound_dispatch.py` exercises their
  actual signed receiving-user path and refusal behavior.

The dispatch contract has exactly four fields:

```json
{
  "schema": "schism.dependency-dispatch/v1",
  "application": {"id": "my-task", "version": "0.1.0", "data_schema": "1"},
  "command": ["{python}", "{release}/task.py", "{input:observations}", "{data}/result.json"],
  "input_destinations": {"observations": "observations.json"}
}
```

The command must begin with `{python}` followed by a Python script in the signed
payload. The launcher inserts `-s -E -B` to suppress user-site packages,
Python-specific environment configuration and bytecode writes while retaining
the script's sibling imports. Supported substitutions are `{release}`, `{data}`,
`{work}` and `{input:ID}`. Each input must appear in the prerequisite contract;
snapshot destinations cannot escape the work directory or collide. A manifest
and the files it references can therefore retain their relative names inside
one input snapshot directory.

The binding document has exactly these fields:

```json
{
  "schema": "schism.operator-dispatch-binding/v1",
  "controller": "/absolute/path/to/schism/stack",
  "publisher_key_id": "THE_INDEPENDENTLY_SELECTED_PUBLISHER_FINGERPRINT",
  "release_id": "THE_SELECTED_NATIVE_RELEASE_SHA256",
  "python": {"path": "/absolute/path/to/python", "sha256": "THE_OBSERVED_EXECUTABLE_SHA256"},
  "inputs": {"observations": "/absolute/path/to/observations.json"}
}
```

The capitalized values are placeholders. Observe and retain the actual publisher,
release and interpreter identities before execution. The original prerequisite
check provides the executable digest in its `executable:python` observation.
The recipient's ordinary trust decision remains explicit; possession of a package
or binding file creates no native trust grant.

## Receiving-user operation

Use an existing Stack source installation and its configured runtime. The
launcher uses Stack's reviewed verifier sources and the runtime's existing
cryptography dependency. Its selected application interpreter can be a separate
standard-library Python runtime appropriate for the signed task.

1. Import the signed package with the existing `import` command and inspect its
   release and publisher identities. Authorize the publisher for the explicit
   application scope through the existing `trust` command.
2. Create the binding file and an environment JSON containing
   `{"AXM_DISPATCH_BINDINGS":"/absolute/path/to/bindings.json"}`. Supply that
   file through `configure APP_ID --environment ENVIRONMENT_JSON`.
3. Deploy the selected release with the observed application generation, then
   use `run APP_ID --expect GENERATION`. This preserves the existing generation
   conflict checks and native process ownership.
4. Read the ordinary job result and log. Each attempted launcher writes
   `dependency-dispatch-receipt.json` under that native run's work directory.
   Refusals report whether a command was attempted or started. Successful task
   output retains the application's existing data layout.

The adapter writes input snapshots and its own receipt only to the unique native
work directory. A prerequisite refusal starts no application command and writes
no application data. Once the application starts, its own signed code defines
its data behavior; unsuccessful execution is not a transaction rollback.

## Reproduce the receiver qualification

Choose an unused output directory. Supply the existing SCHISM source root and
the exact retained passive simulation evidence package explicitly:

```sh
python -B qualify_bound_dispatch.py \
  --schism-root /absolute/path/to/schism \
  --replay-source /absolute/path/to/TengwarOSS-replay-evidence \
  --out /absolute/path/to/new-qualification
```

The qualification creates isolated publisher and receiver identities and grants
trust only within those new states. It imports the staged packages, withdraws
the staging application-source directories, and runs the original CSV summary
and passive replay verifier from the receiver's signed copies. It also exercises
missing and altered inputs, selected-runtime/release/publisher mismatches,
signed-dispatch tampering and native publisher revocation. Path escape and an
inline-code command form receive separate parser checks.

The passive case binds the independently retained replay manifest
`a97aac4e425d9c2edf97d73a8cdc7cf368db8df023da6e17858c87f6742eb3b6`
and checks all 677 original record entries. It copies only passive verification
sources, the recorded simulation, replay HTML, manifest and retained check log.
Its project-level source licence remains unresolved, so that example remains a
private receiving exercise. The reusable adapter carries the existing Stack
Apache-2.0 licence; that licence does not relicense the replay materials.

## Scope and continuation

The source Stack receiving path passed all 16 checks on Linux x86_64 with
Python 3.14.4 and independently on Windows AMD64 with Python 3.13.15. Both runs
used the existing qualified Stack runtime and separately initialized recipient
state. Frozen controller binaries retain their separate receiving requirement.
The native task timeout and cancellation apply to the adapter and its child
process.

The adapter binds the executable file and declared inputs. A complete runtime
kit still needs the interpreter's standard library, extension modules, external
libraries and platform ABI. The source controller remains a declared installed
prerequisite. No new package manager, global installation or replacement signing
system is introduced.

The local operating-system account remains the security boundary. Input snapshots
separate execution from later ordinary changes to the source files. Before/after
executable checks detect ordinary identity changes; they do not establish
atomic execution under hostile concurrent mutation by that same account. A
successful replay establishes exact artifact/record consistency and its scoped
receiver execution, while historical event truth, authorship and new scientific
results retain their separate evidence requirements.
