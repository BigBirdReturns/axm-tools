"""Playback of recorded purchase-order events.

Reads retained records and recalculates. It sends nothing, orders nothing and
changes nothing in any system. Every event it replays is one that a source
system recorded; none is authored here.

The engine knows functions (order, receive, invoice, pay, ...), not any one
system's names. A source adapter turns a system's own event names into those
functions and states what each line requires.
"""
from __future__ import annotations

import calendar
import copy
import hashlib
import json

CASE_SCHEMA = "axm.recorded.purchase-case/1"
RUN_SCHEMA = "axm.recorded.purchase-run/1"
DAY_MS = 86400000
QUIET_DAYS = 90
YEAR_DAYS = 365

FUNCTIONS = ("order", "receive", "receive-reversed", "invoice", "invoice-reversed",
             "pay", "vendor-invoice-dated", "vendor-note-dated", "revise-quantity",
             "revise-price", "delete", "reactivate", "note")

RULES = {
    "order-after-vendor-invoice": "The order was written after the vendor's invoice date.",
    "date-out-of-range": "A date on the record is more than a year before the order, or after the record ends.",
    "invoice-before-receipt": "An invoice was recorded before any goods receipt, on a line that requires receipt first.",
    "paid-before-receipt": "An invoice was cleared for payment with no goods receipt on record.",
    "paid-without-invoice": "A payment was cleared with no invoice on record.",
    "billed-on-consignment": "An invoice or payment was recorded on a consignment line, which is billed outside this record.",
    "activity-on-deleted-line": "A receipt, invoice or payment was recorded on a deleted line.",
}

STANDINGS = {
    "closed-paid": (None, "Received, invoiced and cleared. Nothing is waiting."),
    "closed-paid-no-receipt-needed": (None, "Invoiced and cleared. This line needs no goods receipt."),
    "closed-consignment": (None, "Received on consignment. Billing is handled outside this record."),
    "closed-cancelled": (None, "Deleted with nothing received or invoiced."),
    "return-or-credit": (None, "A return or credit: the record shows a reversal with nothing before it to reverse."),
    "open-delivery": ("Vendor and receiving", "No goods receipt is on record."),
    "open-invoice": ("Vendor and accounts payable", "Goods are received. No invoice is on record."),
    "open-invoice-no-receipt-needed": ("Vendor and accounts payable", "No invoice is on record."),
    "open-receipt-for-invoice": ("Receiving", "An invoice is on record with no goods receipt."),
    "open-payment": ("Accounts payable", "The latest invoice has not been cleared."),
    "open-reversal": ("Accounts payable", "An invoice was cancelled after it had been cleared for payment. The cancellation has not been cleared."),
    "open-receipt-after-payment": ("Receiving and purchasing", "Cleared for payment with no goods receipt on record."),
}


class PurchaseError(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def sealed(value):
    value = dict(value)
    value.pop("sha256", None)
    value["sha256"] = digest(value)
    return value


def verify_seal(value, schema):
    if not isinstance(value, dict) or value.get("schema") != schema:
        raise PurchaseError("Unexpected record schema.")
    plain = dict(value)
    expected = plain.pop("sha256", None)
    if expected != digest(plain):
        raise PurchaseError("Retained record digest differs from its contents.")


def ms(text):
    """Whole milliseconds since 1970 for 'YYYY-MM-DDTHH:MM:SS.mmmZ'."""
    if not isinstance(text, str) or len(text) != 24 or text[-1] != "Z":
        raise PurchaseError("Use an exact UTC instant.")
    try:
        parts = (int(text[0:4]), int(text[5:7]), int(text[8:10]),
                 int(text[11:13]), int(text[14:16]), int(text[17:19]))
        return calendar.timegm(parts) * 1000 + int(text[20:23])
    except ValueError as error:
        raise PurchaseError("Use an exact UTC instant.") from error


def initial_state():
    return {"ordered": False, "deleted": False, "receipts": 0, "invoices": 0,
            "invoicesRecorded": 0, "pays": 0, "invoiceOpen": False, "returnFlow": False,
            "reversalOpen": False,
            "changesAfterReceipt": 0, "vendorInvoiceMs": None, "lastRecordedMs": None}


def apply_event(state, event, line, as_of_ms):
    """Apply one recorded event. Returns the rule ids that stopped holding at this event."""
    kind = event["function"]
    at = ms(event["at"])
    found = []
    vendor_dated = kind in ("vendor-invoice-dated", "vendor-note-dated")
    if at > as_of_ms:
        found.append("date-out-of-range")
    if not vendor_dated:
        state["lastRecordedMs"] = at
    if kind == "vendor-invoice-dated":
        if state["vendorInvoiceMs"] is None or at < state["vendorInvoiceMs"]:
            state["vendorInvoiceMs"] = at
    elif kind == "order":
        if state["vendorInvoiceMs"] is not None and not state["ordered"]:
            gap = (at - state["vendorInvoiceMs"]) // DAY_MS
            if gap > YEAR_DAYS:
                found.append("date-out-of-range")
            elif gap >= 1:
                found.append("order-after-vendor-invoice")
        state["ordered"] = True
    elif kind == "receive":
        if state["deleted"]:
            found.append("activity-on-deleted-line")
        state["receipts"] += 1
    elif kind == "receive-reversed":
        if state["receipts"] <= 0:
            state["returnFlow"] = True
        state["receipts"] -= 1
    elif kind == "invoice":
        if state["deleted"]:
            found.append("activity-on-deleted-line")
        if not line["invoiceExpected"]:
            found.append("billed-on-consignment")
        elif line["receiptBeforeInvoice"] and state["receipts"] <= 0:
            found.append("invoice-before-receipt")
        state["invoices"] += 1
        state["invoicesRecorded"] += 1
        state["invoiceOpen"] = True
    elif kind == "invoice-reversed":
        if state["invoices"] <= 0:
            state["returnFlow"] = True
        if state["pays"] > 0 and not state["invoiceOpen"]:
            state["reversalOpen"] = True
        state["invoices"] -= 1
        if state["invoices"] <= 0:
            state["invoiceOpen"] = False
    elif kind == "pay":
        if state["returnFlow"]:
            pass
        elif not line["invoiceExpected"]:
            found.append("billed-on-consignment")
        elif state["invoicesRecorded"] == 0:
            found.append("paid-without-invoice")
        elif state["invoices"] > 0:
            if state["deleted"]:
                found.append("activity-on-deleted-line")
            if line["requiresReceipt"] and state["receipts"] <= 0:
                found.append("paid-before-receipt")
        state["pays"] += 1
        state["invoiceOpen"] = False
        state["reversalOpen"] = False
    elif kind in ("revise-quantity", "revise-price"):
        if state["receipts"] > 0:
            state["changesAfterReceipt"] += 1
    elif kind == "delete":
        state["deleted"] = True
    elif kind == "reactivate":
        state["deleted"] = False
    elif kind not in ("note", "vendor-note-dated"):
        raise PurchaseError("Unknown event function.")
    return found


def settle(state, line):
    """Where the line stands when the record ends, and whose move it is."""
    live_invoice = state["invoices"] > 0
    received = state["receipts"] > 0
    if state["returnFlow"]:
        return "return-or-credit"
    if state["deleted"] and not received and not live_invoice:
        return "closed-cancelled"
    if not line["invoiceExpected"]:
        return "closed-consignment" if received else "open-delivery"
    if not line["requiresReceipt"]:
        if live_invoice and state["invoiceOpen"]:
            return "open-payment"
        if state["reversalOpen"]:
            return "open-reversal"
        return "closed-paid-no-receipt-needed" if live_invoice else "open-invoice-no-receipt-needed"
    if live_invoice and state["invoiceOpen"]:
        return "open-payment" if received else "open-receipt-for-invoice"
    if state["reversalOpen"]:
        return "open-reversal"
    if live_invoice:
        return "closed-paid" if received else "open-receipt-after-payment"
    return "open-invoice" if received else "open-delivery"


def snapshot(state):
    return {"receipts": state["receipts"], "invoices": state["invoices"], "pays": state["pays"],
            "deleted": state["deleted"], "invoiceOpen": state["invoiceOpen"],
            "returnFlow": state["returnFlow"]}


def run(case):
    """Replay one sealed case. Deterministic: the same case always gives the same sealed run."""
    verify_seal(case, CASE_SCHEMA)
    line = case["line"]
    as_of = ms(case["asOf"])
    state = initial_state()
    rows, findings, seen = [], [], set()
    previous = None
    for event in case["events"]:
        if event["function"] not in FUNCTIONS:
            raise PurchaseError("Unknown event function.")
        if event["id"] in seen:
            raise PurchaseError("One event identity appears twice.")
        seen.add(event["id"])
        found = apply_event(state, event, line, as_of)
        row = {"eventId": event["id"], "at": event["at"], "by": event["by"],
               "function": event["function"], "name": event["name"],
               "payloadSha256": digest(event), "findings": found,
               "state": snapshot(state), "previousSha256": previous}
        row["sha256"] = digest(row)
        previous = row["sha256"]
        rows.append(row)
        for rule in found:
            findings.append({"rule": rule, "eventId": event["id"], "at": event["at"], "by": event["by"]})
    standing = settle(state, line)
    owner = STANDINGS[standing][0]
    last = state["lastRecordedMs"]
    quiet = 0 if last is None else max(0, (as_of - last) // DAY_MS)
    is_open = owner is not None
    judged = not state["returnFlow"]
    summary = {"judged": judged, "held": judged and not findings, "rules": sorted({row["rule"] for row in findings}),
               "firstBreak": copy.deepcopy(findings[0]) if findings else None,
               "changesAfterReceipt": state["changesAfterReceipt"],
               "standing": standing, "owner": owner, "open": is_open,
               "quietDays": quiet, "stuck": is_open and quiet > QUIET_DAYS,
               "eventCount": len(rows), "worthCents": line["worthCents"]}
    return sealed({"schema": RUN_SCHEMA, "caseId": case["caseId"], "caseSha256": case["sha256"],
                   "mode": "recorded-events-replay", "externalEffects": 0,
                   "rows": rows, "findings": findings, "summary": summary,
                   "ledgerSha256": previous})
