"""Synthetic example. No database or site required."""

from . import capture


def demo_invoice():
    return {
        "doctype": "Sales Invoice",
        "name": "DEMO-1",
        "company": "Example Workshop",
        "customer": "Demo Customer",
        "posting_date": "2026-01-01",
        "due_date": "2026-02-01",
        "currency": "EUR",
        "grand_total": "100.00",
        "items": [
            {"item_code": "SERVICE", "uom": "Hour", "qty": 2, "rate": 50, "amount": 100}
        ],
        "taxes": [],
        "payment_schedule": [],
    }


def main():
    invoice = demo_invoice()
    reviewed = capture(invoice)
    invoice["items"][0].update(qty=1, rate=100)
    print("Grand total remains EUR 100.00")
    print("Review again:", ", ".join(reviewed.changes(invoice)))


if __name__ == "__main__":
    main()
