# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Upwork portfolio demo: an invoice-PDF extraction pipeline (Python) plus a static
showcase site with a live trial, deployed to here.now at
https://unfold-prism-99sa.here.now/. There are no tests or linters configured.

## Commands

All Python runs through the project venv (`.venv\Scripts\python` on Windows;
there is no activated global env you can rely on).

```bash
.venv/Scripts/python -m pip install -r requirements.txt   # deps
.venv/Scripts/python run.py samples/<name>.pdf --format all   # run pipeline (json|csv|xlsx|all), writes to output/
.venv/Scripts/python samples/make_samples.py               # regenerate the 3 fictional sample PDFs
.venv/Scripts/python build_site.py                         # regenerate site/index.html from output/*.json
bash ~/.agents/skills/here-now/scripts/publish.sh site --slug unfold-prism-99sa   # deploy (from repo root)
```

`OPENAI_API_KEY` is read from the environment or `.env` (git-ignored, loaded by
python-dotenv in `src/parse.py`). Only the parse step needs it.

## Architecture

Pipeline (`run.py` orchestrates, one stage per module in `src/`):
extract (pdfplumber, PyMuPDF fallback) → parse (OpenAI structured outputs
constrained to the Pydantic `Invoice` schema in `src/schemas.py`; model name is
`DEFAULT_MODEL` in `src/parse.py`) → validate (deterministic math/date/presence
checks in `src/validate.py`; failures are flagged in the output, never dropped)
→ export (json/csv/xlsx).

The demo site is **generated, never hand-edited**: `build_site.py` holds the
whole HTML/CSS/JS template and injects the *real* files from `output/` — edit
the template and rerun it; any direct change to `site/index.html` will be
overwritten. Rasterized previews in `site/img/` come from
`src/extract.render_page_image`.

### The extraction logic exists twice — keep them in sync

The site's "Try it live" section reimplements the pipeline client-side in the
JS inside `build_site.py`: pdf.js (bundled in `site/vendor/`, PDFs never leave
the visitor's browser) replaces extract.py, a hand-written JSON schema
(`INVOICE_SCHEMA`) mirrors `src/schemas.py`, `validateInvoice()` mirrors
`src/validate.py` (same 0.011 money tolerance), and `SYSTEM_PROMPT` mirrors
`_SYSTEM_PROMPT` in `src/parse.py`. If you change the schema, prompt, or a
validation rule in Python, make the same change in the JS block, rebuild, and
redeploy.

### Trial backend (no server of our own)

`site/.herenow/proxy.json` defines `/api/parse` as a here.now proxy route to
the OpenAI chat-completions API. The key is injected server-side from the
here.now account service variable `OPENAI_API_KEY` (locked to upstream
api.openai.com); the rate limit `5/hour/ip` in that file is the public-abuse
cap and was verified live. The key therefore lives in two places — local
`.env` and the here.now service variable
(`PUT /api/v1/me/variables/OPENAI_API_KEY`) — rotate both together.

## here.now gotchas (learned the hard way)

- publish.sh can report anonymous sites as "permanent, saved to your account"
  when they are not. After any publish that matters, verify with
  `GET https://here.now/api/v1/publishes` (Bearer key from
  `~/.herenow/credentials`).
- `--slug` only updates existing sites; creating with a chosen slug fails
  ("Not found").
- publish.sh prints `publish_result.*` lines to **stderr** — pipe with `2>&1`
  before grepping.
- `.herenow/` (repo root) holds publish state/claim tokens and is git-ignored;
  don't commit it and don't trust it as source of truth.

## Content constraints

- Sample invoices are deliberately fictional (reportlab) and varied: US
  SaaS/USD/letter, French consultancy/EUR/A4 with DD/MM dates, Brazilian
  hardware/BRL/dense Courier table. Their printed numbers reconcile exactly —
  keep it that way, since the site advertises the validation checks passing.
- The site must only show real pipeline output (a selling point) — never
  hand-type results into the template.
- Footer GitHub/Upwork links are placeholders pending Murilo's real profile URLs.
