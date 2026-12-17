"""Read the public purchase-order event log (IEEE XES) into one JSON line per order line.

Reads only. Money becomes whole cents so that every later sum is exact in any language.
usage: python3 -I ingest.py <log.xes> <orders.jsonl>
"""
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter

TRACE_KEYS = {
    "concept:name": "id", "Purchasing Document": "document", "Item": "item",
    "Item Type": "itemType", "Item Category": "category", "Company": "company",
    "Vendor": "vendor", "Name": "vendorName", "Document Type": "documentType",
    "Spend area text": "spendArea", "Sub spend area text": "subSpendArea",
    "Spend classification text": "spendClass", "Source": "source",
    "GR-Based Inv. Verif.": "grBasedInvoice", "Goods Receipt": "goodsReceipt",
    "Purch. Doc. Category name": "documentCategory",
}


def cents(text):
    return int(round(float(text) * 100))


def main(src, dst):
    traces = events = 0
    acts, users, cats, docs = Counter(), set(), Counter(), set()
    with open(dst, "w", encoding="utf-8") as out:
        depth = 0
        trace = None
        for action, node in ET.iterparse(src, events=("start", "end")):
            tag = node.tag
            if action == "start":
                depth += 1
                if tag == "trace":
                    trace = {"events": []}
                continue
            depth -= 1
            if tag == "event" and trace is not None:
                row = {}
                for child in node:
                    row[child.get("key")] = child.get("value")
                trace["events"].append([row.get("concept:name"), row.get("time:timestamp"),
                                        row.get("org:resource"), cents(row.get("Cumulative net worth (EUR)", "0")),
                                        row.get("User")])
                acts[row.get("concept:name")] += 1
                users.add(row.get("org:resource"))
                events += 1
                node.clear()
            elif tag == "trace" and trace is not None:
                for child in node:
                    key = child.get("key")
                    if child.tag != "event" and key in TRACE_KEYS:
                        value = child.get("value")
                        if child.tag == "boolean":
                            value = value == "true"
                        trace[TRACE_KEYS[key]] = value
                cats[trace.get("category")] += 1
                docs.add(trace.get("document"))
                out.write(json.dumps(trace, ensure_ascii=False, separators=(",", ":")) + "\n")
                traces += 1
                trace = None
                node.clear()
    report = {"orderLines": traces, "events": events, "purchaseDocuments": len(docs),
              "activities": len(acts), "users": len(users),
              "humanUsers": sum(1 for u in users if u and u.startswith("user_")),
              "batchUsers": sum(1 for u in users if u and u.startswith("batch_")),
              "otherUsers": sorted(u for u in users if not u or not (u.startswith("user_") or u.startswith("batch_")))[:5],
              "categories": dict(cats), "activityCounts": dict(acts.most_common())}
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
