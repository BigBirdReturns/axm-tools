# Cantos workload meter

[Open the page](https://bigbirdreturns.github.io/axm-tools/workload-meter/) · [Download the runner](https://bigbirdreturns.github.io/axm-tools/workload-meter/Cantos-Workload-Meter-1.0.zip) · [View a sample report](data/report.html)

Measure a job on your own machine and see what each accepted result costs. Keep the receipt, release the machine, and reconcile the rental when the final charge arrives.

**Start here** · Extract the entire folder. Open **Start.html** in a browser to build a command, or run the examples below in a terminal from the extracted folder. The meter uses Python 3.10+ and the standard library. On Windows use `py -3` in place of `python3`. Nothing here provisions or releases a VM.

## First run

```sh
python3 cantos.pyz demo --out cpu-check
```

Open `cpu-check/report.html`. You should see three local CPU calculations accepted. Blank prices intentionally leave costs open. This checks the installation and report path without a GPU.

## Run your own workload

### Any foreground job

Replace the command after `--` with the command you would normally run. The example rate is illustrative. Supply your actual rate per GPU-hour, GPU count and billing granularity.

```sh
python3 cantos.pyz exec --out run-a --gpu-hour 2.99 --gpus 1 --quantum-s 60 -- python3 my_job.py
```

The meter waits for the command, including setup and grading performed inside it. A successful exit records one completed process. To report outcomes for individual tasks, pass `--counts-file counts.json --workload-id batch-v1` **before** the separator. Have your program or grader write fresh counts to the path in the environment variable `CANTOS_COUNTS_FILE` before it exits. Count each original task once. Use a workload ID tied to the inputs and grading rules. For example, use a digest of both files.

```json
{"offered":100,"completed":99,"accepted":94,"retries":3}
```

Only run commands you trust. A command runs with your normal permissions, output and network access. Foreground work must wait for all child jobs. Package pipelines as scripts. The meter cannot follow a detached service after its launching command exits.

### Chat endpoint

```sh
python3 cantos.pyz run workload.csv --base-url http://127.0.0.1:8000/v1 --model YOUR_MODEL_ID --concurrency 1 --max-tokens 256 --retries 1 --deadline-s 60 --out run-a
```

Replace the input file and model ID. Use the served model name from your endpoint. The endpoint must support OpenAI-compatible chat completions. CSV accepts a `prompt` column, an optional `expected` column and optional `match`. UTF-8 JSON Lines or a JSON array may contain a prompt or a messages array per row.

```json
{"prompt":"Return only the capital of Kenya.","expected":"Nairobi"}
{"messages":[{"role":"user","content":"Return JSON with count equal to four."}],"expected":{"count":4},"match":"json"}
{"prompt":"Summarize this passage in a sentence."}
```

Exact matches compare trimmed text. Use `json` for structural equality or `contains` for a case-sensitive substring. Only use substring grading when that is genuinely sufficient. Omitting the answer key measures completion and timing, leaving quality ungraded. A missed deadline disqualifies an otherwise correct answer. Retries remain inside elapsed time. Use your own evaluator through the command mode for code, tools and open-ended work.

Add `--stream` when the endpoint supports server-sent events with usage. The report includes median first-text latency for streams and median and 95th-percentile response times for completed rows. Per-attempt timings and errors stay in the receipt. Missing usage stays unknown. Use `--identity` to record a non-sensitive model revision, serving image or runtime label. Only set `CANTOS_API_KEY` for a trusted endpoint requiring that key. Remote HTTPS endpoints require the explicit `--allow-remote` option and receive the workload.

### Existing Hot Aisle private Qwen VM

The [private Qwen recipe](https://hotaisle.xyz/private-inference/qwen3-coder) uses an isolated model container. After it is ready, put this extracted folder and your workload on the VM. Run in the folder as your normal Linux user.

```sh
sh hotaisle.sh workload.csv --out run-a --gpu-hour 2.99 --quantum-s 60
```

The helper expects Docker or Podman, `/run/hotaisle-demo-runtime`, the running `hotaisle-private` container, `nsenter` with sudo access and Qwen3 Coder 30B on port 8000 inside its network namespace. Review the included script first. It uses the VM host's Python and your user ID inside the model's network namespace. No port is published. If your installation differs, use the command or endpoint path matching it. Confirm the actual rate and rounding on your account.

## Reconcile the bill

**Save the output folder off the VM before releasing it.** Release the VM using your provider's console and confirm billing stopped. Run settlement anywhere with the meter and saved receipt. Choose a new output directory for every step.

The estimate covers the measured interval unless you supply additional time. The full rental charge replaces the hourly estimate for all GPUs. Enter separate charges for software, power, hardware, labor and external verification only if they are not already covered. A blank means unknown. Explicit zeroes or `--included` declare there is no separate charge for those items. The example below assumes hardware and electricity are in the rent.

```sh
python3 cantos.pyz settle run-a/receipt.json --rental-usd 5.98 --fee-usd 1.20 --included hardware,energy --labor-min 6 --labor-hour 40 --other-usd 0 --source "Sample invoice" --out settled-a
```

For these illustrative inputs, total cost is $11.18. With 94 accepted tasks, that is about $0.119 per accepted task. Replace the sample figures. A separate reported rental charge without the other lines still shows the rental amount and flags the unknowns.

**Import a rental bill** with an additive line-item CSV instead of typing `--rental-usd`. The default charge column is `amount_usd`. Name a custom column with `--amount-column`. Select your exact reservation with the optional filter. Without a filter, the meter sums all rows, including multiple VMs. Supply USD only. Exclude totals, subtotals, unrelated jobs and any charges entered separately. Negative credits reduce the selected charge. The tool cannot identify an unlabeled summary row.

```sh
python3 cantos.pyz settle run-a/receipt.json --bill charges.csv --filter-column reservation --filter-value example-01 --fee-usd 1.20 --included hardware,energy --labor-min 6 --labor-hour 40 --other-usd 0 --out settled-csv
```

The included `charges.csv` is synthetic. The matching rows add to $5.98. The receipt captures the file checksum, selection count and amount. For a single **complete** charge covering all applicable costs, use `--all-in-usd`. It supersedes every other amount. A provider rental bill normally covers only the rental line.

**Timing and rate rules**

- Supply `--seat-seconds` for the complete lease, or give `settle` both `--leased-at` and `--released-at` with time zones, such as `2026-12-30T20:30:00Z`. The interval must cover the measured run. Without that interval, add only outside work using `--setup-s`, `--verify-s` and `--idle-s`. A declared total duration already includes these phases.
- The meter rounds the greater of accounted seconds and `--minimum-s` up to a multiple of `--quantum-s`, default one second. It multiplies that time by GPU count and hourly rate. `--fee-min` is a software fee in USD per billed minute for the reservation. Use `--fee-usd` for different fee schedules. Invoice amounts always replace corresponding estimates.
- Use `--energy-kwh` and `--kwh-price` for allocated whole-system electricity. Hardware allocation is `--hardware-usd`. GPU power snapshots describe the runner host only. They do not measure whole-system energy. Count any separate API fees, storage, data transfer and verification in `--other-usd`. Exclude costs already inside another item.
- A shared reservation needs a defensible allocation. Do not assign the same whole bill to multiple runs. Settle with the amount applicable to each run. Enter a new `--prices file.json` to replace the earlier input set. Field names use underscores in place of flag hyphens.

## Compare and keep the evidence

Repeat the same workload with the alternative model or command. Preserve inputs, deadlines, grading and request controls. Give each run a unique output directory. Reconcile both receipts on the same accounting basis.

```sh
python3 cantos.pyz verify settled-a/receipt.json
python3 cantos.pyz compare settled-a/receipt.json settled-b/receipt.json --out comparison
```

Read `comparison/report.html`. Check the change in accepted counts alongside the price. A cheaper accepted result can still miss your required success rate. The meter withholds a cost ranking for mismatched conditions, incomplete costs, partial grades or no accepted work. A new serving configuration requires a new run. Changing prices alone needs only settlement. No inference occurs in verify, settle or compare.

Exit code 0 means the operation completed. Inspect the report for grading and decision status. Exit code 2 signals an input error, a failed execution or an incomparable pair. A failed job may still have a receipt and a cost. Review failures before deciding to repeat work.

## Data handling and inspection

The local interface and reports use no external assets. There is no Cantos upload service. The Python endpoint adapter omits prompt text, answer text and keys from the report and receipt. It retains timing, digests, grades, model name, operational metadata and your labels. Use non-sensitive labels and review files before sharing. A workload, model server, shell or hosting provider may keep its own logs. Network isolation alone cannot establish deletion. Verification checks file integrity and arithmetic. It does not authenticate invoices.

The Python sources and tests are included. `python3 build.py` rebuilds the zip application, and `python3 -B -m unittest discover -v` runs the test suite. For a deeper serving investigation, the [Open Compute Workbench](https://bigbirdreturns.github.io/cantos/public/open-compute/) contains separate tools for paired maintainer trials and operational evidence. Its historic comparison uses a different evidence format.


## What can rot

This page runs entirely in the browser. The downloadable Python runner does the measurement on the operator's machine. The model name, the Hot Aisle container layout, the endpoint protocol and invoice column names can change independently. Check those against the installation and the current bill. Use the foreground command if an adapter no longer matches. This release has no live price feed.

The sample uses the three built-in CPU tasks with synthetic prices, including a credit and a second reservation to exclude. The raw sample receipt and its report live under data/. Each release must update the archive checksum in the page and repeat these commands after extraction.

~~~sh
python3 cantos.pyz demo --out cpu-check --label CPU-test-synthetic-prices
python3 cantos.pyz settle cpu-check/receipt.json --bill charges.csv --filter-column reservation --filter-value example-01 --fee-usd 1.20 --included hardware,energy --labor-min 6 --labor-hour 40 --other-usd 0 --out settled
python3 cantos.pyz verify settled/receipt.json
~~~
