# pdf-extract-demo

**AI invoice extraction pipeline: PDF in, validated structured data out.**

🔗 **[Live demo](https://unfold-prism-99sa.here.now/)** — pre-computed sample results, plus a live trial you can drop your own invoice into.

Finance and ops teams burn hours retyping invoice data into spreadsheets and ERPs.
This pipeline reads an invoice PDF, uses an LLM constrained to a strict schema to
pull out the fields, **audits the result with deterministic math checks**, and
exports clean JSON / CSV / Excel — flagging anything that doesn't reconcile
instead of silently passing it through.

## Architecture

```
             ┌────────────┐   ┌───────────────┐   ┌──────────────┐   ┌─────────────┐
  PDF  ───▶  │  extract   │──▶│    parse      │──▶│   validate   │──▶│   export    │
             │ pdfplumber │   │ OpenAI        │   │ totals check │   │ JSON / CSV  │
             │ (PyMuPDF   │   │ structured    │   │ date check   │   │ / XLSX      │
             │  fallback) │   │ outputs →     │   │ field check  │   │             │
             └────────────┘   │ Pydantic      │   │ ⚠ flags, not │   └─────────────┘
                              │ Invoice model │   │   silence    │
                              └───────────────┘   └──────────────┘
```

- **extract.py** — PDF → text via pdfplumber, with a PyMuPDF fallback; also
  rasterizes page previews.
- **parse.py** — text → `Invoice` via OpenAI structured outputs
  (`client.beta.chat.completions.parse`), so the model *cannot* return anything
  outside the schema. Default model: `gpt-4o-mini` (one constant to change).
- **schemas.py** — Pydantic models: `Invoice` (vendor, invoice_number, date,
  line_items[], subtotal, tax, total, currency) and `LineItem`.
- **validate.py** — the trust layer. Every extraction is audited:
  - each line amount = quantity × unit price
  - line items sum to the printed subtotal
  - subtotal + tax = total
  - date parses as a real ISO date; required fields are non-empty
  Failures are attached to the output as flagged issues with a confidence label.
- **export.py** — JSON (with embedded validation report), flat CSV, formatted XLSX.

## Live demo

The [live demo](https://unfold-prism-99sa.here.now/) shows pre-computed results
for three sample invoices, plus a **live trial**: drop your own text-based
invoice PDF and get the extracted data back as JSON/CSV. The trial runs the
same schema-constrained extraction through a [here.now](https://here.now) proxy
route, so the OpenAI key is injected server-side (never exposed to the browser)
and usage is rate-limited to **5 extractions per hour per IP**, enforced
server-side. PDF text extraction for the trial happens client-side with a
bundled pdf.js; only the extracted text leaves the visitor's browser.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows  (source .venv/bin/activate on Unix)
pip install -r requirements.txt
cp .env.example .env          # then put your OPENAI_API_KEY in .env
```

The key is read from the `OPENAI_API_KEY` environment variable or a local
`.env` file (git-ignored) — never hardcoded.

## Usage

Sample invoices aren't checked into git (see [Notes](#notes)) — generate them
once, then run the pipeline:

```bash
python samples/make_samples.py                     # writes 3 fictional invoices to samples/
python run.py samples/invoice_northwind_cloud.pdf --format json
python run.py samples/*.pdf --format all            # json + csv + xlsx
python run.py input.pdf --format csv --output-dir output --model gpt-4o
```

## Sample output (excerpt)

```json
{
  "invoice": {
    "vendor": "Northwind Cloud Services LLC",
    "invoice_number": "NW-2026-0347",
    "date": "2026-06-12",
    "line_items": [
      {"description": "Cloud compute — standard instances (June)",
       "quantity": 640, "unit_price": 0.12, "amount": 76.8}
    ],
    "subtotal": 1117.8, "tax": 95.01, "total": 1212.81, "currency": "USD"
  },
  "validation": {"ok": true, "confidence": "high", "checks_passed": 11, "issues": []}
}
```

## Notes

- Sample invoices are fictional, generated with reportlab
  (`python samples/make_samples.py`), with deliberately different layouts,
  languages and currencies to exercise the parser.
- Generated artifacts — `samples/*.pdf`, `output/*.{json,csv,xlsx}`,
  `site/img/*.png` — are git-ignored to keep the repo to source code only.
  Regenerate the first two with the commands above; page previews for the
  site come from `extract.render_page_image` (not wired into `run.py` itself):
  ```python
  from src.extract import render_page_image
  render_page_image("samples/invoice_northwind_cloud.pdf", "site/img/invoice_northwind_cloud.png")
  ```
  Or just browse the [live demo](https://unfold-prism-99sa.here.now/) to see
  real results without running anything.
- Scanned/image-only PDFs would need an OCR stage (e.g. Tesseract or a vision
  model) — out of scope for this demo, but the pipeline is built to slot it in
  at the extract step.
- The demo page (`site/index.html`) is generated by `python build_site.py`
  from the real files in `output/` — results on the site are never hand-typed.
  It's deployed with the [here.now](https://here.now) CLI.
