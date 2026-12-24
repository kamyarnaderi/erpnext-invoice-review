# ERPNext Invoice Review

[راهنمای فارسی](docs/fa.md) · [Integration example](docs/frappe.md) · [MIT](LICENSE)

A reviewer approves two hours of service at EUR 50 per hour. Someone changes the draft to one hour at EUR 100. The amount due stays at EUR 100. Should the old review still count?

This Python library identifies the exact fields that changed between review and submission of a standard ERPNext Sales Invoice. A caller can use the result to request a second review. Messages contain field paths only.

## Try it locally

From the repository root with Python 3.10 or later, run the synthetic example and tests. They have no third-party dependencies.

```sh
python -m invoice_review
python -m unittest discover -s tests -v
```

```text
Grand total remains EUR 100.00
Review again: items[1].qty, items[1].rate
```

## Use the comparison

```python
from invoice_review import capture
from invoice_review.__main__ import demo_invoice

draft = demo_invoice()
reviewed = capture(draft)
draft["due_date"] = "2026-03-01"
assert reviewed.changes(draft) == ("due_date",)
# reviewed.require_unchanged(draft) would raise ReviewRequired
```

Pass a complete mapping or a Frappe document with an `as_dict()` method. Keep the approved baseline server-side. The snapshot contains the selected values even though its representation hides them.

| Scope | Examples of changes reported |
| --- | --- |
| Header | Company, customer, currency, dates, conversion rate, discounts and totals |
| Items | Quantity, unit, price, description, item code and account allocation |
| Taxes | Charge type, rate, tax amount and account |
| Payment schedule | Installment amounts, dates and terms |

The [field lists](invoice_review/__init__.py) define the exact coverage. Supply the items, taxes and payment_schedule arrays, including empty arrays when appropriate. Rows are compared in order, starting at 1. Reordering distinct rows can trigger review. Numbers are compared as decimals without rounding. A changed document name, incomplete required fields, unsupported invoice type or invalid amount raises `ReviewError`.

## Boundaries

This is a comparison library. It has no database, approval endpoint or authority to post invoices. Your app owns permissions, the approval record, concurrency and audit history. There is no comparison of attachments, custom fields, inventory, advances or every possible tax and accounting field. Use synthetic data when evaluating it.

The [disposable integration test](integration/site_test.py) uses a real ERPNext SalesInvoice controller with unsaved child records. Run `bash integration/run.sh` with Docker and OpenSSL to build a temporary site. It uses no existing site, publishes no ports and removes its containers on exit. It does not submit an invoice or test ledger behavior.

## Contributions

Start with two invented drafts and a test for a change that matters to reviewers. Explain why the change warrants a fresh review. Keep real invoices, customer details, screenshots, logs and company documents out of the repository and issue tracker.
