# Successor-publisher record, 29 November 2026

The [structured evidence](successor-publisher-evidence.json) projects a retained in-house test of SCHISM Stack 0.1.1. It records 38 CLI command outcomes: 33 successes and five expected authorization refusals. These are distinct from the release's 38 automated source tests.

One reviewer used one Linux machine, four separate signing identities and four logical operator states. The small ledger application's source was available to its successor. The sequence retained customer data through successor updates, publisher revocation, rollback between successor releases, backup and restoration under a fresh operator. Five restored ledger entries were retained before the new run appended entry six.

## Files and provenance

- [successor-publisher-evidence.json](successor-publisher-evidence.json) preserves every command's label and exit disposition, the ledger entries, the dated assessment correction, original artifact digests and the projection's checks.
- [successor_test.py](successor_test.py) is the exact corrected program retained with the passing record.
- The source record captured at most 500 stdout characters and 400 trailing stderr characters per logged command. The raw private working record is identified by its hash in the projection.
- The earlier test-program newline error is reviewer-reported. Its separate raw failed record was not among the supplied artifacts.

The reviewer identified the public 0.1.1 source archive and its f189463c hash prefix. The full public download was separately checked during projection: 139,887 bytes, SHA-256 f189463ca1b600401db2db831128bfa90086cc0897f6c2c67a088826a9e14cab. That full archive digest is not embedded in the original command record.

## Reproduction prerequisites

Obtain the [Stack 0.1.1 source archive](../../../downloads/schism-stack-0.1.1-source.zip) and follow its included setup instructions for a Python interpreter with the locked Stack dependencies. Use a fresh scratch directory. The retained script expects the extracted Stack source at:

~~~text
<scratch-directory>/src/schism-stack/schism.py
~~~

Invoke the exact retained script with that scratch directory and the interpreter's path:

~~~sh
python successor_test.py <scratch-directory> <python-interpreter-with-stack-dependencies>
~~~

It creates fresh operator states, test applications, releases, ledger data and a new STEPS.json inside that scratch directory. A new execution produces a new record and new identities; preserve the published record separately. The script does not install prerequisites or clear an existing directory.

## What this establishes

The customer selects a publisher and revokes another at the application boundary. Revocation also removes the revoked publisher's earlier release as a rollback target. Source availability, lawful maintenance rights and operational capacity remain separate prerequisites.

A second organization taking over, data leaving Lattice, replacement of a common data service, physical-system substitution and measured commercial switching costs remain outside this test.
