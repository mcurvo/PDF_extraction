"""Export extracted invoices to JSON, CSV and Excel."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.schemas import Invoice
from src.validate import ValidationReport

_CSV_COLUMNS = [
    "vendor",
    "invoice_number",
    "date",
    "currency",
    "line_description",
    "quantity",
    "unit_price",
    "amount",
    "subtotal",
    "tax",
    "total",
]


def to_json(invoice: Invoice, report: ValidationReport, output_path: str | Path) -> Path:
    """Write the invoice plus its validation report as a JSON file.

    Args:
        invoice: Extracted invoice.
        report: Validation outcome to embed alongside the data.
        output_path: Destination .json path.

    Returns:
        Path to the written file.
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "invoice": invoice.model_dump(),
        "validation": {
            "ok": report.ok,
            "confidence": report.confidence,
            "checks_passed": len(report.passed),
            "issues": report.issues,
        },
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def to_csv(invoice: Invoice, output_path: str | Path) -> Path:
    """Write the invoice as a flat CSV, one row per line item.

    Invoice-level fields are repeated on every row so the file is
    directly usable in spreadsheets and BI tools.

    Args:
        invoice: Extracted invoice.
        output_path: Destination .csv path.

    Returns:
        Path to the written file.
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_CSV_COLUMNS)
        writer.writeheader()
        for item in invoice.line_items:
            writer.writerow(
                {
                    "vendor": invoice.vendor,
                    "invoice_number": invoice.invoice_number,
                    "date": invoice.date,
                    "currency": invoice.currency,
                    "line_description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "amount": item.amount,
                    "subtotal": invoice.subtotal,
                    "tax": invoice.tax,
                    "total": invoice.total,
                }
            )
    return out


def to_xlsx(invoice: Invoice, output_path: str | Path) -> Path:
    """Write the invoice as a formatted Excel workbook.

    Args:
        invoice: Extracted invoice.
        output_path: Destination .xlsx path.

    Returns:
        Path to the written file.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"

    header_font = Font(bold=True)
    meta_rows = [
        ("Vendor", invoice.vendor),
        ("Invoice #", invoice.invoice_number),
        ("Date", invoice.date),
        ("Currency", invoice.currency),
    ]
    for label, value in meta_rows:
        row = ws.max_row + 1 if ws.max_row > 1 or ws["A1"].value else 1
        ws.cell(row=row, column=1, value=label).font = header_font
        ws.cell(row=row, column=2, value=value)

    ws.append([])
    header_row = ["Description", "Quantity", "Unit Price", "Amount"]
    ws.append(header_row)
    for cell in ws[ws.max_row]:
        cell.font = header_font

    for item in invoice.line_items:
        ws.append([item.description, item.quantity, item.unit_price, item.amount])

    ws.append([])
    for label, value in (
        ("Subtotal", invoice.subtotal),
        ("Tax", invoice.tax),
        ("Total", invoice.total),
    ):
        ws.append(["", "", label, value])
        ws.cell(row=ws.max_row, column=3).font = header_font

    ws.column_dimensions["A"].width = 44
    for col in ("B", "C", "D"):
        ws.column_dimensions[col].width = 14

    wb.save(out)
    return out
