"""Source adapter: the public purchase-order record set "BPI Challenge 2019".

Real purchase orders from a paint and coatings maker, published by the company
through 4TU.ResearchData under CC BY 4.0 (doi 10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1).
The company masked names and scaled money values before publishing.

This file is the only place that knows the source system's own words.
"""
from __future__ import annotations

from purchase_flow import CASE_SCHEMA, sealed

SOURCE = {"recordSet": "BPI Challenge 2019",
          "doi": "10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1",
          "license": "CC BY 4.0"}

# The source system's event name -> the function it performs.
FUNCTION_OF = {
    "Create Purchase Order Item": "order",
    "Record Goods Receipt": "receive",
    "Cancel Goods Receipt": "receive-reversed",
    "Record Invoice Receipt": "invoice",
    "Cancel Invoice Receipt": "invoice-reversed",
    "Clear Invoice": "pay",
    "Vendor creates invoice": "vendor-invoice-dated",
    "Vendor creates debit memo": "vendor-note-dated",
    "Change Quantity": "revise-quantity",
    "Change Price": "revise-price",
    "Delete Purchase Order Item": "delete",
    "Reactivate Purchase Order Item": "reactivate",
}

# What each kind of line requires: (goods receipt needed, receipt must come before invoice, invoice expected here)
REQUIRES = {
    "3-way match, invoice after GR": (True, True, True),
    "3-way match, invoice before GR": (True, False, True),
    "2-way match": (False, False, True),
    "Consignment": (True, False, False),
}

VENDOR_DATED = ("Vendor creates invoice", "Vendor creates debit memo")


def build_case(trace, as_of):
    """One order line from ingest.py -> one sealed case the engine can replay."""
    requires_receipt, receipt_first, invoice_expected = REQUIRES[trace["category"]]
    events = []
    worth = 0
    for index, (name, at, by, cents, _user) in enumerate(trace["events"]):
        function = FUNCTION_OF.get(name, "note")
        if function == "order" and not worth:
            worth = cents
        events.append({"id": "e%04d" % (index + 1), "at": at, "by": by,
                       "function": function, "name": name, "worthCents": cents})
    line = {"document": trace["document"], "item": trace["item"], "kind": trace["category"],
            "itemType": trace["itemType"], "documentType": trace["documentType"],
            "company": trace["company"], "vendor": trace["vendor"],
            "spendArea": trace["spendArea"], "subSpendArea": trace["subSpendArea"],
            "requiresReceipt": requires_receipt, "receiptBeforeInvoice": receipt_first,
            "invoiceExpected": invoice_expected, "worthCents": worth}
    return sealed({"schema": CASE_SCHEMA, "caseId": trace["id"], "source": SOURCE,
                   "asOf": as_of, "line": line, "events": events})
