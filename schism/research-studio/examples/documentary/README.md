# Public documentary sample

From the extracted Research Studio source folder, run:

```console
python examples/documentary/run.py
```

Open `http://127.0.0.1:8374/` and select **Vendor access**. The separate **Software execution** view reads the included upstream PX4 passive-execution receipt. Python 3.11 or newer and its standard library supply the entire sample. It works without a network connection or account.

The launcher checks `findings.json` and the 17 vendor records against their published SHA-256 checksums, confirms that the vendor records match the aggregate document, creates a local collection specification, extracts the declared findings and vendor fields from those same source bytes, and independently verifies the resulting catalog. It then serves the reader on loopback. The generated catalog and receipt go into a new temporary directory, whose path it prints. Use `--output PATH` to choose a retained directory; use `--port NUMBER` if the default port is occupied. Press Ctrl+C to stop the reader.

To run the verification without starting a server:

```console
python examples/documentary/run.py --check-only --output documentary-run
```

`findings.json` contains an authored public projection of the vendor review begun on 27 November 2026 Pacific, with a terms and attribution revision on 28 November Pacific. Its original primary-source addendum retains a 28 November UTC timestamp. It preserves 17 vendor records, their claim scopes, evidence classifications, the aggregate finding, participant accounts and 39 distinct current public citation URLs. Four vendor records include primary terms readings with their covered objects, exceptions, document versions and exact source sections; the public reader displays those fields directly from the individually pinned vendor sources. Dunedain now cites a company interoperability statement, an original integration account and the company-source role attribution; its former profile-only attribution remains marked as superseded history, with the unrelated personal-profile address removed in 0.2.3. The source record's digest identifies the retained derivation. The included projection omits private source paths and correspondence.

The optional implementation index and its exact execution receipt are also pinned. The reader derives implementation identity, scope, observations and verifier disposition from that receipt; the reviewed vendor cohort retains its original counts and execution states. Collecting the sample executes no upstream process.

The sample checks the included documentary file and its extraction. It does not fetch or reverify the cited websites and does not execute a vendor implementation. Three counts vendor records with reported component substitution at mission autonomy; it is not a count of locally executed stacks. The lower-layer result remains bounded to the evidence reviewed. All public citations remain available in the JSON and the public ledger page.

The source and authored sample use the enclosing Apache-2.0 license. Short quotations and linked third-party documents retain their own original rights; each terms reading describes the specified agreement and does not determine an individual operator's contractual position. The files in this example are steward-owned. Generated catalogs, specifications and verification receipts belong to the person running the example and are created outside this example directory by default.
