import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from invoice_review import ReviewError, ReviewRequired, capture
from invoice_review.__main__ import demo_invoice


class TestReview(unittest.TestCase):
    def setUp(self):
        self.invoice = demo_invoice()
        self.snapshot = capture(self.invoice)

    def test_equal_totals_changed_terms(self):
        self.invoice["items"][0].update(qty=1, rate=100)
        with self.assertRaises(ReviewRequired) as exc:
            self.snapshot.require_unchanged(self.invoice)
        self.assertEqual(exc.exception.paths, ("items[1].qty", "items[1].rate"))

    def test_unchanged_after_roundtrip(self):
        self.invoice.update(due_date=date(2026, 2, 1), grand_total=Decimal(100))
        self.invoice["items"][0].update(qty=2.0, rate="50.0000")
        self.snapshot.require_unchanged(SimpleNamespace(as_dict=lambda: self.invoice))

    def test_no_rounding(self):
        self.invoice["items"][0]["rate"] = "50.0000000000000001"
        self.assertEqual(self.snapshot.changes(self.invoice), ("items[1].rate",))

    def test_change_in_customer_and_currency(self):
        self.invoice.update(customer="Other", currency="USD")
        self.assertEqual(self.snapshot.changes(self.invoice), ("currency", "customer"))

    def test_due_date(self):
        self.invoice["due_date"] = "2026-03-01"
        self.assertEqual(self.snapshot.changes(self.invoice), ("due_date",))

    def test_extra_and_removed_row(self):
        self.invoice["items"].append(self.invoice["items"][0].copy())
        self.assertIn("items.count", self.snapshot.changes(self.invoice))
        self.assertIn("items[2].rate", capture(self.invoice).changes(demo_invoice()))

    def test_tax_reallocation(self):
        self.invoice["taxes"] = [
            {"charge_type": "Actual", "account_head": "Tax A", "tax_amount": 10}
        ]
        baseline = capture(self.invoice)
        self.invoice["taxes"][0]["account_head"] = "Tax B"
        self.assertEqual(baseline.changes(self.invoice), ("taxes[1].account_head",))

    def test_installment_change(self):
        self.invoice["payment_schedule"] = [
            {"due_date": "2026-01-10", "payment_amount": 100}
        ]
        baseline = capture(self.invoice)
        self.invoice["payment_schedule"][0]["due_date"] = "2026-01-11"
        self.assertEqual(
            baseline.changes(self.invoice), ("payment_schedule[1].due_date",)
        )

    def test_optional_field_removal(self):
        self.invoice["discount_amount"] = "0.00"
        self.assertEqual(
            capture(self.invoice).changes(demo_invoice()), ("discount_amount",)
        )

    def test_metadata_ignored(self):
        self.invoice.update(modified="later", owner="different", docstatus=1)
        self.snapshot.require_unchanged(self.invoice)

    def test_reject_partial_documents(self):
        for key in (
            "items",
            "taxes",
            "payment_schedule",
            "company",
            "name",
            "customer",
        ):
            bad = self.invoice.copy()
            del bad[key]
            with self.subTest(key=key), self.assertRaises(ReviewError):
                capture(bad)

    def test_wrong_document(self):
        for change in (
            {"doctype": "Quotation"},
            {"name": "DEMO-2"},
            {"is_pos": 1},
            {"is_return": "1"},
            {"items": []},
        ):
            with self.subTest(change=change), self.assertRaises(ReviewError):
                self.snapshot.changes(self.invoice | change)

    def test_malformed_amounts(self):
        for amount in (True, None, "NaN", "Infinity", "bad", float("inf"), []):
            with self.subTest(amount=amount), self.assertRaises(ReviewError):
                capture(self.invoice | {"grand_total": amount})

    def test_invalid_date(self):
        with self.assertRaises(ReviewError):
            capture(self.invoice | {"due_date": "2026-02-31"})

    def test_no_field_values_in_output(self):
        self.assertNotIn("Demo Customer", repr(self.snapshot))
        with self.assertRaises(ReviewRequired) as exc:
            self.snapshot.require_unchanged(self.invoice | {"customer": "DO-NOT-ECHO"})
        self.assertNotIn("DO-NOT-ECHO", str(exc.exception))
