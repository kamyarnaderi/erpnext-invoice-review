from invoice_review import capture
from invoice_review.__main__ import demo_invoice

doc = demo_invoice()
doc["payment_schedule"] = [
    {"due_date": "2026-01-15", "payment_amount": 40},
    {"due_date": "2026-02-01", "payment_amount": 60},
]
reviewed = capture(doc)
doc["payment_schedule"][1]["due_date"] = "2026-02-02"
assert doc["grand_total"] == "100.00"
assert reviewed.changes(doc) == ("payment_schedule[2].due_date",)
print(*reviewed.changes(doc))
