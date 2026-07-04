"""Post-extraction validation.

LLM extraction is probabilistic, so every Invoice is audited with
deterministic checks before it is trusted:

- arithmetic: each line amount ~= quantity * unit_price
- arithmetic: line amounts sum to the printed subtotal
- arithmetic: subtotal + tax ~= total
- format: date parses as a real calendar date
- presence: required identity fields are non-empty

Failures are flagged, never silently passed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from src.schemas import Invoice

# Money comparisons tolerate one cent of rounding.
_TOLERANCE = 0.011


@dataclass
class ValidationReport:
    """Outcome of all validation checks for one invoice."""

    passed: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when every check passed."""
        return not self.issues

    @property
    def confidence(self) -> str:
        """Coarse confidence label derived from the number of issues."""
        if not self.issues:
            return "high"
        return "medium" if len(self.issues) == 1 else "low"


def validate_invoice(invoice: Invoice) -> ValidationReport:
    """Run all deterministic checks against an extracted Invoice.

    Args:
        invoice: The invoice produced by the LLM parser.

    Returns:
        A ValidationReport listing passed checks and flagged issues.
    """
    report = ValidationReport()

    _check_required_fields(invoice, report)
    _check_date(invoice, report)
    _check_line_item_math(invoice, report)
    _check_totals(invoice, report)

    return report


def _record(report: ValidationReport, ok: bool, name: str, detail: str) -> None:
    """File a check result under passed or issues."""
    if ok:
        report.passed.append(name)
    else:
        report.issues.append(f"{name}: {detail}")


def _check_required_fields(invoice: Invoice, report: ValidationReport) -> None:
    """Vendor, invoice number and currency must be non-empty."""
    for field_name in ("vendor", "invoice_number", "currency"):
        value = getattr(invoice, field_name)
        _record(
            report,
            bool(value and str(value).strip()),
            f"required field '{field_name}'",
            "missing or empty",
        )


def _check_date(invoice: Invoice, report: ValidationReport) -> None:
    """Date must be a real ISO calendar date."""
    try:
        datetime.strptime(invoice.date, "%Y-%m-%d")
        _record(report, True, "date format", "")
    except (ValueError, TypeError):
        _record(report, False, "date format", f"'{invoice.date}' is not a valid YYYY-MM-DD date")


def _check_line_item_math(invoice: Invoice, report: ValidationReport) -> None:
    """Each line's amount must equal quantity * unit_price."""
    if not invoice.line_items:
        _record(report, False, "line items", "no line items extracted")
        return
    for i, item in enumerate(invoice.line_items, start=1):
        expected = item.quantity * item.unit_price
        _record(
            report,
            abs(expected - item.amount) <= _TOLERANCE,
            f"line {i} amount",
            f"{item.quantity} x {item.unit_price} = {expected:.2f}, "
            f"but amount is {item.amount:.2f}",
        )


def _check_totals(invoice: Invoice, report: ValidationReport) -> None:
    """Line items must sum to subtotal, and subtotal + tax must equal total."""
    line_sum = sum(item.amount for item in invoice.line_items)
    _record(
        report,
        abs(line_sum - invoice.subtotal) <= _TOLERANCE,
        "subtotal reconciliation",
        f"line items sum to {line_sum:.2f} but subtotal is {invoice.subtotal:.2f}",
    )
    expected_total = invoice.subtotal + invoice.tax
    _record(
        report,
        abs(expected_total - invoice.total) <= _TOLERANCE,
        "total reconciliation",
        f"subtotal + tax = {expected_total:.2f} but total is {invoice.total:.2f}",
    )
