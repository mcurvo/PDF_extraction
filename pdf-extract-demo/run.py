"""CLI entrypoint for the invoice extraction pipeline.

Usage:
    python run.py samples/invoice.pdf --format json
    python run.py samples/invoice.pdf --format csv --output-dir output
    python run.py samples/*.pdf --format xlsx

Pipeline: extract (PDF -> text) -> parse (LLM -> Invoice) ->
validate (deterministic checks) -> export (json/csv/xlsx).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.export import to_csv, to_json, to_xlsx
from src.extract import extract_text
from src.parse import DEFAULT_MODEL, ParseError, parse_invoice
from src.validate import validate_invoice


def process_pdf(pdf_path: Path, output_dir: Path, fmt: str, model: str) -> bool:
    """Run the full pipeline on one PDF. Returns True on success."""
    stem = pdf_path.stem
    print(f"\n=== {pdf_path.name} ===")

    print("  [1/4] extracting text...")
    text = extract_text(pdf_path)

    print(f"  [2/4] parsing with {model}...")
    invoice = parse_invoice(text, model=model)

    print("  [3/4] validating...")
    report = validate_invoice(invoice)
    if report.ok:
        print(f"        all {len(report.passed)} checks passed (confidence: high)")
    else:
        print(f"        {len(report.issues)} issue(s) flagged (confidence: {report.confidence}):")
        for issue in report.issues:
            print(f"        - {issue}")

    print("  [4/4] exporting...")
    written: list[Path] = []
    if fmt in ("json", "all"):
        written.append(to_json(invoice, report, output_dir / f"{stem}.json"))
    if fmt in ("csv", "all"):
        written.append(to_csv(invoice, output_dir / f"{stem}.csv"))
    if fmt in ("xlsx", "all"):
        written.append(to_xlsx(invoice, output_dir / f"{stem}.xlsx"))
    for path in written:
        print(f"        wrote {path}")
    return True


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run the pipeline on each input PDF."""
    parser = argparse.ArgumentParser(
        description="Extract structured data from invoice PDFs using an LLM."
    )
    parser.add_argument("pdfs", nargs="+", type=Path, help="Input PDF file(s)")
    parser.add_argument(
        "--format",
        choices=["json", "csv", "xlsx", "all"],
        default="all",
        help="Output format (default: all)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("output"), help="Output directory"
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, help=f"OpenAI model (default: {DEFAULT_MODEL})"
    )
    args = parser.parse_args(argv)

    failures = 0
    for pdf_path in args.pdfs:
        try:
            process_pdf(pdf_path, args.output_dir, args.format, args.model)
        except (FileNotFoundError, RuntimeError, ParseError) as exc:
            failures += 1
            print(f"  ERROR: {exc}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
