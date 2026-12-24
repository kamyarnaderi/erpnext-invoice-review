"""Construct an unsaved ERPNext controller and its real child records on a new site."""

import frappe
from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice

from invoice_review import ReviewRequired, capture
from invoice_review.__main__ import demo_invoice


def exercise():
    invoice = frappe.get_doc(demo_invoice())
    if (
        not isinstance(invoice, SalesInvoice)
        or invoice.items[0].doctype != "Sales Invoice Item"
    ):
        raise AssertionError("Expected ERPNext controller and child item")
    invoice.append(
        "taxes",
        {"charge_type": "Actual", "account_head": "Synthetic Tax", "tax_amount": 0},
    )
    invoice.append(
        "payment_schedule", {"due_date": "2026-02-01", "payment_amount": 100}
    )
    baseline = capture(invoice)
    baseline.require_unchanged(invoice.as_dict())
    invoice.items[0].qty = 1
    invoice.items[0].rate = 100
    invoice.payment_schedule[0].due_date = "2026-01-20"
    try:
        baseline.require_unchanged(invoice)
    except ReviewRequired as exc:
        expected = ("items[1].qty", "items[1].rate", "payment_schedule[1].due_date")
        if exc.paths != expected:
            raise AssertionError("Unexpected diff paths") from exc
    else:
        raise AssertionError("Expected a second review")
    print("PASS: ERPNext SalesInvoice and child documents, no ledger posting.")


if __name__ == "__main__":
    frappe.init(site="synthetic.localhost")
    try:
        frappe.connect()
        exercise()
    finally:
        frappe.destroy()
