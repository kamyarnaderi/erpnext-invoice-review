"""Compare selected terms on two versions of an ERPNext Sales Invoice."""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation


class ReviewError(ValueError):
    """The input cannot be compared safely."""


class ReviewRequired(ReviewError):
    def __init__(self, paths):
        self.paths = paths
        super().__init__("Review required for " + ", ".join(paths))


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ReviewError("Expected text.")
    return value


def _date(value):
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ReviewError("Expected an ISO date.")


def _number(value):
    if type(value) not in (int, float, str, Decimal):
        raise ReviewError("Expected a decimal amount.")
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ReviewError("Expected a decimal amount.") from None
    if not result.is_finite():
        raise ReviewError("Amount must be finite.")
    return result


# A fixed allowlist prevents arbitrary field names from appearing in a diff.
_HEADER = {
    "doctype": _text,
    "name": _text,
    "company": _text,
    "customer": _text,
    "currency": _text,
    "posting_date": _date,
    "due_date": _date,
    "grand_total": _number,
}
_HEADER_OPTIONAL = {
    "conversion_rate": _number,
    "discount_amount": _number,
    "rounded_total": _number,
    "payment_terms_template": _text,
    "terms": _text,
    "total_taxes_and_charges": _number,
    "debit_to": _text,
}
_TABLES = {
    "items": (
        {
            "item_code": _text,
            "qty": _number,
            "uom": _text,
            "rate": _number,
            "amount": _number,
        },
        {
            "description": _text,
            "discount_percentage": _number,
            "discount_amount": _number,
            "income_account": _text,
            "cost_center": _text,
            "net_amount": _number,
        },
    ),
    "taxes": (
        {"charge_type": _text, "account_head": _text, "tax_amount": _number},
        {
            "rate": _number,
            "included_in_print_rate": _number,
            "tax_amount_after_discount_amount": _number,
        },
    ),
    "payment_schedule": (
        {"due_date": _date, "payment_amount": _number},
        {"payment_term": _text, "invoice_portion": _number, "mode_of_payment": _text},
    ),
}


def _mapping(obj):
    if isinstance(obj, Mapping):
        return obj
    if callable(getattr(obj, "as_dict", None)):
        result = obj.as_dict()
        if isinstance(result, Mapping):
            return result
    raise ReviewError("Expected a document or mapping.")


def _terms(row, required, optional, prefix=""):
    for key, convert in (required | optional).items():
        value = row.get(key)
        if key in optional and (value is None or value == ""):
            continue
        try:
            yield prefix + key, convert(value)
        except ReviewError:
            raise ReviewError("Invalid or missing " + prefix + key) from None


@dataclass(frozen=True)
class Snapshot:
    """Immutable projection. Treat its contents as confidential even though repr omits them."""

    _values: tuple = field(repr=False)

    def changes(self, current) -> tuple[str, ...]:
        previous = dict(self._values)
        latest = dict(capture(current)._values)
        if previous.get("name") != latest["name"]:
            raise ReviewError("Invoice identity mismatch.")
        return tuple(
            sorted(
                k
                for k in previous.keys() | latest.keys()
                if previous.get(k) != latest.get(k)
            )
        )

    def require_unchanged(self, current) -> None:
        paths = self.changes(current)
        if paths:
            raise ReviewRequired(paths)


def capture(document) -> Snapshot:
    """Capture a complete, standard non-POS invoice. No I/O or database writes."""
    data = _mapping(document)
    if data.get("doctype") != "Sales Invoice":
        raise ReviewError("Expected Sales Invoice.")
    for key in ("is_pos", "is_return", "is_debit_note"):
        if data.get(key) not in (None, 0, "0", ""):
            raise ReviewError("Unsupported invoice type.")
    values = list(_terms(data, _HEADER, _HEADER_OPTIONAL))
    for table, (required, optional) in _TABLES.items():
        rows = data.get(table)
        if not isinstance(rows, (list, tuple)) or (table == "items" and not rows):
            raise ReviewError("Invalid or missing " + table)
        values.append((table + ".count", len(rows)))
        for index, row in enumerate(rows, start=1):
            values.extend(
                _terms(_mapping(row), required, optional, f"{table}[{index}].")
            )
    return Snapshot(tuple(values))
