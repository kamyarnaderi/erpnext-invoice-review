# Compare a trusted review with a Frappe draft

Use an existing custom app on a disposable site. Install this library in its Python environment. It has no migrations and creates no DocTypes.

At review time, have the server read the complete saved Sales Invoice, verify reviewer permissions and capture the reviewed version in a protected, versioned record. Preserve child rows. Associate the record with the exact invoice and site. A snapshot is an in-memory object, so persist the reviewed document fields in a protected store if the check runs in a later request. Avoid logging field values.

At submission time, read the approved baseline independently. The following adapter takes a loader supplied by your own app.

```python
import frappe
from invoice_review import ReviewError, ReviewRequired, capture

def check_review(doc, load_approved):
    approved = load_approved(doc.name)
    if approved is None:
        frappe.throw("An approved invoice version is required.")
    try:
        capture(approved).require_unchanged(doc)
    except ReviewRequired as exc:
        frappe.throw("Review these fields again — " + ", ".join(exc.paths))
    except ReviewError:
        frappe.throw("Cannot compare this invoice with its approved version.")
```

Call this adapter from your app's Sales Invoice `before_submit` handler. The loader must verify the record is current and approved and prevent concurrent revocation during submission. Never accept a baseline supplied by a browser or recapture the current draft as the baseline at submission. Ensure no later handler changes a reviewed field.

Before enabling a rule, compare your actual workflow requirements with the field lists in the package. POS invoices, returns and debit notes are outside the example. Test permissions, rejections and changed terms on your own disposable site before considering broader use.
