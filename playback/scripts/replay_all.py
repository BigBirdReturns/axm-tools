"""Replay every order line in the record set and total what was found.

usage: python3 -I replay_all.py <orders.jsonl> <outdir> [workers]
Writes results.jsonl (one row per order line) and summary.json.
"""
import json
import os
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from purchase_flow import RULES, STANDINGS, QUIET_DAYS, run  # noqa: E402
from source_bpi2019 import SOURCE, VENDOR_DATED, build_case  # noqa: E402

AS_OF = None


def record_end(path):
    """The last instant a system recorded anything. Vendor-typed document dates are left out."""
    latest = ""
    with open(path, encoding="utf-8") as lines:
        for text in lines:
            for name, at, *_ in json.loads(text)["events"]:
                if name not in VENDOR_DATED and at > latest:
                    latest = at
    return latest


def init(as_of):
    global AS_OF
    AS_OF = as_of


def actor_class(by):
    if by.startswith("user_"):
        return "person"
    if by.startswith("batch_"):
        return "automatic job"
    return "no user on record"


def replay(text):
    trace = json.loads(text)
    case = build_case(trace, AS_OF)
    result = run(case)
    s = result["summary"]
    return {"id": trace["id"], "caseSha256": case["sha256"], "runSha256": result["sha256"],
            "judged": s["judged"], "held": s["held"], "rules": s["rules"], "firstBreak": s["firstBreak"],
            "findings": [[f["rule"], f["eventId"], f["by"]] for f in result["findings"]],
            "standing": s["standing"], "open": s["open"], "stuck": s["stuck"],
            "quietDays": s["quietDays"], "events": s["eventCount"], "worthCents": s["worthCents"],
            "changes": s["changesAfterReceipt"], "kind": trace["category"],
            "spendArea": trace["spendArea"], "document": trace["document"]}


def main(path, outdir, workers):
    as_of = record_end(path)
    lines = events = held = changed = stuck = returns = 0
    documents, broken_documents = set(), set()
    worth = Counter()
    rule_lines, rule_worth, rule_events = Counter(), Counter(), Counter()
    rule_actor = defaultdict(Counter)
    first_rule = Counter()
    standing_lines, standing_worth = Counter(), Counter()
    stuck_lines, stuck_worth = Counter(), Counter()
    kind_lines, kind_broken = Counter(), Counter()
    with open(path, encoding="utf-8") as source, \
            open(os.path.join(outdir, "results.jsonl"), "w", encoding="utf-8") as out, \
            Pool(workers, init, (as_of,)) as pool:
        for row in pool.imap(replay, source, chunksize=2000):
            out.write(json.dumps(row, separators=(",", ":")) + "\n")
            lines += 1
            events += row["events"]
            documents.add(row["document"])
            worth["all"] += row["worthCents"]
            kind_lines[row["kind"]] += 1
            if not row["judged"]:
                returns += 1
                worth["returns"] += row["worthCents"]
            elif row["held"]:
                held += 1
                worth["held"] += row["worthCents"]
            else:
                worth["broken"] += row["worthCents"]
                broken_documents.add(row["document"])
                kind_broken[row["kind"]] += 1
                first_rule[row["firstBreak"]["rule"]] += 1
                for rule in row["rules"]:
                    rule_lines[rule] += 1
                    rule_worth[rule] += row["worthCents"]
                seen = set()
                for rule, _event, by in row["findings"]:
                    rule_events[rule] += 1
                    if rule not in seen:
                        seen.add(rule)
                        rule_actor[rule][actor_class(by)] += 1
            if row["changes"]:
                changed += 1
                worth["changed"] += row["worthCents"]
            standing_lines[row["standing"]] += 1
            standing_worth[row["standing"]] += row["worthCents"]
            if row["stuck"]:
                stuck += 1
                stuck_lines[row["standing"]] += 1
                stuck_worth[row["standing"]] += row["worthCents"]
    summary = {
        "schema": "axm.recorded.purchase-summary/1", "source": SOURCE, "asOf": as_of,
        "quietDays": QUIET_DAYS,
        "lines": lines, "events": events, "documents": len(documents),
        "held": held, "broken": lines - held - returns, "returns": returns, "brokenDocuments": len(broken_documents),
        "changedAfterReceipt": changed, "stuck": stuck, "worthCents": dict(worth),
        "rules": [{"rule": rule, "words": RULES[rule], "lines": rule_lines[rule],
                   "worthCents": rule_worth[rule], "occurrences": rule_events[rule],
                   "firstOnLine": first_rule[rule], "recordedBy": dict(rule_actor[rule])}
                  for rule in sorted(RULES, key=lambda r: (-rule_lines[r], r))],
        "standings": [{"standing": code, "owner": STANDINGS[code][0], "words": STANDINGS[code][1],
                       "lines": standing_lines[code], "worthCents": standing_worth[code],
                       "stuckLines": stuck_lines[code], "stuckWorthCents": stuck_worth[code]}
                      for code in sorted(STANDINGS, key=lambda c: (-standing_lines[c], c))],
        "kinds": [{"kind": kind, "lines": kind_lines[kind], "broken": kind_broken[kind]}
                  for kind in sorted(kind_lines, key=lambda k: -kind_lines[k])],
    }
    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as out:
        json.dump(summary, out, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 8)
