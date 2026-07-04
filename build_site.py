"""Build the static demo page from REAL pipeline outputs.

Reads output/*.json (produced by run.py) and site/img/*.png (rasterized
page previews) and renders site/index.html. No results are hand-typed.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"

SAMPLES = [
    ("invoice_northwind_cloud", "SaaS invoice — banner layout, USD, sales tax"),
    ("invoice_atelier_verne", "Consultancy invoice — French/A4, EUR, VAT, DD/MM date"),
    ("invoice_ferragem_ipiranga", "Hardware supplier — dense monospace table, BRL, 7 items"),
]

CURRENCY_SYMBOL = {"USD": "$", "EUR": "€", "BRL": "R$"}


def fmt_money(value: float, currency: str) -> str:
    """Format a number as money with its currency symbol."""
    sym = CURRENCY_SYMBOL.get(currency, currency + " ")
    return f"{sym}{value:,.2f}"


def fmt_qty(value: float) -> str:
    """Format a quantity, dropping a trailing .0."""
    return f"{value:g}"


def highlight_json(payload: dict) -> str:
    """Pretty-print JSON with span-based syntax highlighting."""
    raw = json.dumps(payload, indent=2, ensure_ascii=False)
    out: list[str] = []
    token = re.compile(
        r'("(?:[^"\\]|\\.)*")(\s*:)?|(-?\d+\.?\d*)|(true|false|null)'
    )
    pos = 0
    for m in token.finditer(raw):
        out.append(html.escape(raw[pos : m.start()]))
        if m.group(1):
            cls = "jk" if m.group(2) else "js"
            out.append(f'<span class="{cls}">{html.escape(m.group(1))}</span>')
            if m.group(2):
                out.append(html.escape(m.group(2)))
        elif m.group(3):
            out.append(f'<span class="jn">{m.group(3)}</span>')
        else:
            out.append(f'<span class="jb">{m.group(4)}</span>')
        pos = m.end()
    out.append(html.escape(raw[pos:]))
    return "".join(out)


def sample_card(stem: str, blurb: str, index: int) -> str:
    """Render one sample's side-by-side card from its real JSON output."""
    data = json.loads((ROOT / "output" / f"{stem}.json").read_text(encoding="utf-8"))
    inv = data["invoice"]
    val = data["validation"]
    cur = inv["currency"]

    rows = "".join(
        f"<tr><td>{html.escape(li['description'])}</td>"
        f"<td class='num'>{fmt_qty(li['quantity'])}</td>"
        f"<td class='num'>{fmt_money(li['unit_price'], cur)}</td>"
        f"<td class='num'>{fmt_money(li['amount'], cur)}</td></tr>"
        for li in inv["line_items"]
    )

    badge = (
        f"<span class='badge ok'>&#10003; {val['checks_passed']} validation checks passed "
        f"&middot; confidence: {val['confidence']}</span>"
        if val["ok"]
        else f"<span class='badge warn'>&#9888; {len(val['issues'])} issue(s) flagged</span>"
    )

    return f"""
    <article class="sample">
      <div class="sample-head">
        <span class="sample-num">Sample {index}</span>
        <h3>{html.escape(inv['vendor'])}</h3>
        <p class="blurb">{html.escape(blurb)}</p>
      </div>
      <div class="split">
        <figure class="pdf-side">
          <img src="img/{stem}.png" alt="Rendered first page of {html.escape(inv['vendor'])} invoice PDF" loading="lazy">
          <figcaption>Input: invoice PDF (page 1)</figcaption>
        </figure>
        <div class="data-side">
          <div class="meta-row">
            <div class="meta"><span>Invoice #</span><strong>{html.escape(inv['invoice_number'])}</strong></div>
            <div class="meta"><span>Date</span><strong>{inv['date']}</strong></div>
            <div class="meta"><span>Currency</span><strong>{cur}</strong></div>
            <div class="meta"><span>Total</span><strong>{fmt_money(inv['total'], cur)}</strong></div>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Description</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Amount</th></tr></thead>
              <tbody>{rows}</tbody>
              <tfoot>
                <tr><td colspan="3">Subtotal</td><td class="num">{fmt_money(inv['subtotal'], cur)}</td></tr>
                <tr><td colspan="3">Tax</td><td class="num">{fmt_money(inv['tax'], cur)}</td></tr>
                <tr class="grand"><td colspan="3">Total</td><td class="num">{fmt_money(inv['total'], cur)}</td></tr>
              </tfoot>
            </table>
          </div>
          {badge}
          <details>
            <summary>View raw extracted JSON</summary>
            <pre><code>{highlight_json(data)}</code></pre>
          </details>
        </div>
      </div>
    </article>"""


def build() -> Path:
    """Assemble index.html and return its path."""
    cards = "".join(
        sample_card(stem, blurb, i + 1) for i, (stem, blurb) in enumerate(SAMPLES)
    )
    total_checks = sum(
        json.loads((ROOT / "output" / f"{stem}.json").read_text(encoding="utf-8"))[
            "validation"
        ]["checks_passed"]
        for stem, _ in SAMPLES
    )

    page = TEMPLATE.replace("{{CARDS}}", cards).replace(
        "{{TOTAL_CHECKS}}", str(total_checks)
    )
    out = SITE / "index.html"
    out.write_text(page, encoding="utf-8")
    return out


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PDF &rarr; Structured Data in Seconds &mdash; AI Invoice Extraction Demo</title>
<meta name="description" content="AI document-extraction pipeline: invoice PDFs to validated JSON, CSV and Excel. Built by Murilo C.">
<style>
:root{
  --bg:#f6f7fb; --card:#ffffff; --ink:#16192b; --muted:#5b6178;
  --accent:#3b4fd8; --accent-soft:#e8ebfb; --ok:#0f7b4d; --ok-soft:#e2f5ec;
  --warn:#9a5b00; --warn-soft:#fdf0dc; --line:#e4e6f0; --code-bg:#151829;
  --radius:14px;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:ui-sans-serif,system-ui,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  background:var(--bg);color:var(--ink);line-height:1.55}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}

/* hero */
.hero{background:linear-gradient(135deg,#1c2350 0%,#3b4fd8 70%,#5a6ff0 100%);
  color:#fff;padding:72px 0 64px;text-align:center}
.hero h1{font-size:clamp(1.9rem,4.5vw,3rem);letter-spacing:-.02em;margin-bottom:14px}
.hero p{font-size:1.1rem;max-width:640px;margin:0 auto;color:#dbe0ff}
.hero .stats{display:flex;gap:14px;justify-content:center;flex-wrap:wrap;margin-top:28px}
.hero .stat{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);
  border-radius:999px;padding:7px 18px;font-size:.88rem}

/* sections */
section{padding:56px 0}
h2{font-size:1.6rem;letter-spacing:-.01em;margin-bottom:6px}
.section-sub{color:var(--muted);margin-bottom:32px}

/* sample cards */
.sample{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:26px;margin-bottom:34px;box-shadow:0 1px 3px rgba(22,25,43,.06)}
.sample-num{display:inline-block;font-size:.75rem;font-weight:700;letter-spacing:.08em;
  text-transform:uppercase;color:var(--accent);background:var(--accent-soft);
  border-radius:999px;padding:3px 12px;margin-bottom:8px}
.sample h3{font-size:1.25rem}
.blurb{color:var(--muted);font-size:.92rem;margin:2px 0 18px}
.split{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:26px;align-items:start}
@media(max-width:860px){.split{grid-template-columns:1fr}}
.pdf-side img{width:100%;height:auto;border:1px solid var(--line);border-radius:8px;
  box-shadow:0 4px 18px rgba(22,25,43,.12)}
.pdf-side figcaption{font-size:.8rem;color:var(--muted);margin-top:8px;text-align:center}

.meta-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:10px;margin-bottom:16px}
.meta{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.meta span{display:block;font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.meta strong{font-size:.95rem}

.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:.88rem;min-width:430px}
th,td{padding:8px 12px;text-align:left}
th{background:var(--bg);font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
tbody tr{border-top:1px solid var(--line)}
tfoot tr{border-top:1px solid var(--line);color:var(--muted)}
tfoot .grand{color:var(--ink);font-weight:700;background:var(--accent-soft)}
.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}

.badge{display:inline-block;margin-top:14px;font-size:.82rem;font-weight:600;
  border-radius:999px;padding:5px 14px}
.badge.ok{color:var(--ok);background:var(--ok-soft)}
.badge.warn{color:var(--warn);background:var(--warn-soft)}

details{margin-top:14px}
summary{cursor:pointer;font-size:.88rem;font-weight:600;color:var(--accent)}
pre{background:var(--code-bg);color:#d7dcf5;border-radius:8px;padding:16px;
  margin-top:10px;overflow-x:auto;font-size:.78rem;line-height:1.5;max-height:420px;overflow-y:auto}
code{font-family:ui-monospace,"Cascadia Code",Consolas,Menlo,monospace}
.jk{color:#8ab4ff}.js{color:#a5e2b8}.jn{color:#ffc98a}.jb{color:#f2a3c0}

/* how it works */
.how{background:#fff;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}
.step{border:1px solid var(--line);border-radius:var(--radius);padding:20px;background:var(--bg);position:relative}
.step .n{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;
  border-radius:50%;background:var(--ink);color:#fff;font-size:.8rem;font-weight:700;margin-bottom:10px}
.step h3{font-size:1rem;margin-bottom:6px}
.step p{font-size:.86rem;color:var(--muted)}
.step.hot{background:var(--ok-soft);border-color:#bfe6d3}
.step.hot .n{background:var(--ok)}
.step.hot .tag{position:absolute;top:14px;right:14px;font-size:.65rem;font-weight:700;
  letter-spacing:.07em;text-transform:uppercase;color:var(--ok)}

/* hero CTA */
.cta{display:inline-block;margin-top:26px;background:#fff;color:var(--accent);
  font-weight:700;border-radius:999px;padding:12px 30px;text-decoration:none;
  box-shadow:0 4px 16px rgba(10,14,40,.25);transition:transform .12s ease}
.cta:hover{transform:translateY(-2px)}

/* trial */
.trial-card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:26px;box-shadow:0 1px 3px rgba(22,25,43,.06)}
.dropzone{border:2px dashed #b9c0e0;border-radius:var(--radius);padding:44px 20px;
  text-align:center;cursor:pointer;transition:all .15s ease;background:var(--bg)}
.dropzone:hover,.dropzone.drag{border-color:var(--accent);background:var(--accent-soft)}
.dropzone .big{font-size:2rem;display:block;margin-bottom:8px}
.dropzone p{color:var(--muted);font-size:.92rem}
.dropzone strong{color:var(--accent)}
.trial-note{font-size:.8rem;color:var(--muted);margin-top:12px;text-align:center}
.trial-status{display:none;margin-top:18px;font-size:.95rem;font-weight:600}
.trial-status .spin{display:inline-block;width:14px;height:14px;border:2px solid var(--accent-soft);
  border-top-color:var(--accent);border-radius:50%;margin-right:8px;vertical-align:-2px;
  animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.trial-error{display:none;margin-top:18px;background:var(--warn-soft);color:var(--warn);
  border-radius:8px;padding:12px 16px;font-size:.9rem}
#trial-result{display:none;margin-top:22px}
.dl-row{display:flex;gap:12px;flex-wrap:wrap;margin-top:16px}
.dl-btn{background:var(--accent);color:#fff;border:none;border-radius:8px;padding:10px 20px;
  font-size:.9rem;font-weight:600;cursor:pointer}
.dl-btn.ghost{background:var(--accent-soft);color:var(--accent)}
.dl-btn:hover{filter:brightness(1.08)}

/* footer */
footer{padding:40px 0 56px;text-align:center;color:var(--muted);font-size:.92rem}
footer a{color:var(--accent);text-decoration:none;font-weight:600}
footer a:hover{text-decoration:underline}
.foot-links{margin-top:10px;display:flex;gap:22px;justify-content:center}
</style>
</head>
<body>

<header class="hero">
  <div class="wrap">
    <h1>PDF &rarr; Structured Data in Seconds</h1>
    <p>An AI extraction pipeline that turns messy invoice PDFs into validated, spreadsheet-ready data
       &mdash; and flags anything that doesn't add up instead of hiding it.</p>
    <div class="stats">
      <span class="stat">3 layouts &middot; 3 languages &middot; 3 currencies</span>
      <span class="stat">{{TOTAL_CHECKS}} validation checks passed</span>
      <span class="stat">JSON &middot; CSV &middot; Excel output</span>
    </div>
    <a class="cta" href="#try">Try it with your own invoice &darr;</a>
  </div>
</header>

<main>
  <section id="samples">
    <div class="wrap">
      <h2>Real results, not mockups</h2>
      <p class="section-sub">Each card below shows an actual input PDF and the exact JSON the pipeline produced for it
        &mdash; extracted by <code>gpt-4o-mini</code> under a strict schema, then audited by deterministic math checks.
        Sample invoices are fictional.</p>
      {{CARDS}}
    </div>
  </section>

  <section id="try">
    <div class="wrap">
      <h2>Try it live</h2>
      <p class="section-sub">Drop an invoice PDF and get the extracted, validated data back
        &mdash; same pipeline, running against the real model.</p>
      <div class="trial-card">
        <div class="dropzone" id="dropzone" role="button" tabindex="0"
             aria-label="Upload an invoice PDF">
          <span class="big">&#128196;</span>
          <p><strong>Drop an invoice PDF here</strong> or click to browse</p>
          <p>Text-based PDFs only (no scans) &middot; up to 10&nbsp;MB</p>
          <input type="file" id="file-input" accept="application/pdf" hidden>
        </div>
        <p class="trial-note">Free trial &middot; max 5 extractions per hour per IP (enforced server-side)
          &middot; text is processed via the OpenAI API &mdash; please don't upload confidential documents.</p>
        <div class="trial-status" id="trial-status"></div>
        <div class="trial-error" id="trial-error"></div>
        <div id="trial-result">
          <div class="meta-row" id="r-meta"></div>
          <div class="table-wrap"><table id="r-table"></table></div>
          <span class="badge" id="r-badge"></span>
          <div class="dl-row">
            <button class="dl-btn" id="dl-json">Download JSON</button>
            <button class="dl-btn ghost" id="dl-csv">Download CSV</button>
          </div>
          <details><summary>View raw extracted JSON</summary>
            <pre><code id="r-json"></code></pre></details>
        </div>
      </div>
    </div>
  </section>

  <section class="how" id="how">
    <div class="wrap">
      <h2>How it works</h2>
      <p class="section-sub">Four small modules, each replaceable on its own.</p>
      <div class="steps">
        <div class="step">
          <span class="n">1</span>
          <h3>Extract</h3>
          <p>pdfplumber pulls text with layout fidelity; PyMuPDF as automatic fallback. Page previews rasterized for review.</p>
        </div>
        <div class="step">
          <span class="n">2</span>
          <h3>Parse (LLM)</h3>
          <p>OpenAI structured outputs constrain the model to a Pydantic <em>Invoice</em> schema &mdash; it cannot return malformed data.</p>
        </div>
        <div class="step hot">
          <span class="tag">The trust layer</span>
          <span class="n">3</span>
          <h3>Validate</h3>
          <p>Every line: qty &times; unit price = amount. Lines sum to subtotal; subtotal + tax = total; dates must parse.
             Mismatches are <strong>flagged, never silently passed</strong>.</p>
        </div>
        <div class="step">
          <span class="n">4</span>
          <h3>Export</h3>
          <p>JSON with the embedded validation report, flat CSV for BI tools, and a formatted Excel workbook.</p>
        </div>
      </div>
    </div>
  </section>
</main>

<footer>
  <div class="wrap">
    <div>Built by <strong>Murilo C.</strong> &mdash; AI Automation Engineer</div>
    <div class="foot-links">
      <a href="https://github.com/" title="placeholder">GitHub</a>
      <a href="https://www.upwork.com/" title="placeholder">Upwork Profile</a>
    </div>
  </div>
</footer>

<script src="vendor/pdf.min.js"></script>
<script>
"use strict";
pdfjsLib.GlobalWorkerOptions.workerSrc = "vendor/pdf.worker.min.js";

var MODEL = "gpt-4o-mini";
var MAX_FILE_BYTES = 10 * 1024 * 1024;
var MAX_TEXT_CHARS = 15000;
var TOL = 0.011;

var INVOICE_SCHEMA = {
  type: "object", additionalProperties: false,
  properties: {
    vendor: {type: "string"}, invoice_number: {type: "string"},
    date: {type: "string", description: "ISO YYYY-MM-DD"},
    line_items: {type: "array", items: {
      type: "object", additionalProperties: false,
      properties: {description: {type: "string"}, quantity: {type: "number"},
                   unit_price: {type: "number"}, amount: {type: "number"}},
      required: ["description", "quantity", "unit_price", "amount"]}},
    subtotal: {type: "number"}, tax: {type: "number"}, total: {type: "number"},
    currency: {type: "string", description: "ISO 4217 code"},
    notes: {type: ["string", "null"]}
  },
  required: ["vendor", "invoice_number", "date", "line_items",
             "subtotal", "tax", "total", "currency", "notes"]
};

var SYSTEM_PROMPT = "You are a precise invoice-data extraction engine. " +
  "Extract the fields exactly as printed on the invoice text you are given. " +
  "Normalize the date to ISO YYYY-MM-DD and the currency to its ISO 4217 code. " +
  "Do not invent values: if tax is not shown, use 0. Line item amounts, subtotal, " +
  "tax and total must be the numbers printed on the document, not recomputed.";

async function extractPdfText(file) {
  var buf = await file.arrayBuffer();
  var pdf = await pdfjsLib.getDocument({data: buf}).promise;
  var pages = [];
  var maxPages = Math.min(pdf.numPages, 5);
  for (var p = 1; p <= maxPages; p++) {
    var page = await pdf.getPage(p);
    var tc = await page.getTextContent();
    var items = tc.items
      .filter(function (it) { return it.str && it.str.trim(); })
      .map(function (it) { return {str: it.str, x: it.transform[4], y: it.transform[5]}; });
    items.sort(function (a, b) { return (b.y - a.y) || (a.x - b.x); });
    var lines = [], cur = [], curY = null;
    items.forEach(function (it) {
      if (curY === null || Math.abs(it.y - curY) <= 3) {
        cur.push(it.str); if (curY === null) curY = it.y;
      } else { lines.push(cur.join(" ")); cur = [it.str]; curY = it.y; }
    });
    if (cur.length) lines.push(cur.join(" "));
    pages.push(lines.join("\\n"));
  }
  return pages.join("\\f");
}

async function callParser(text) {
  var res = await fetch("/api/parse", {
    method: "POST",
    headers: {"content-type": "application/json"},
    body: JSON.stringify({
      model: MODEL, temperature: 0,
      messages: [
        {role: "system", content: SYSTEM_PROMPT},
        {role: "user", content: "Invoice text:\\n\\n" + text.slice(0, MAX_TEXT_CHARS)}
      ],
      response_format: {type: "json_schema", json_schema:
        {name: "invoice", strict: true, schema: INVOICE_SCHEMA}}
    })
  });
  if (res.status === 429) throw new Error("RATE_LIMIT");
  if (!res.ok) throw new Error("The extraction service returned an error (HTTP " + res.status + "). Please try again.");
  var data = await res.json();
  var msg = data.choices && data.choices[0] && data.choices[0].message;
  if (!msg) throw new Error("Unexpected response from the extraction service.");
  if (msg.refusal) throw new Error("The model declined to process this document.");
  try { return JSON.parse(msg.content); }
  catch (e) { throw new Error("The model returned malformed data. Please try again."); }
}

function validateInvoice(inv) {
  var passed = [], issues = [];
  function rec(ok, name, detail) { if (ok) passed.push(name); else issues.push(name + ": " + detail); }
  ["vendor", "invoice_number", "currency"].forEach(function (f) {
    rec(!!(inv[f] && String(inv[f]).trim()), "required field '" + f + "'", "missing or empty");
  });
  rec(/^\d{4}-\d{2}-\d{2}$/.test(inv.date) && !isNaN(Date.parse(inv.date)),
      "date format", "'" + inv.date + "' is not a valid YYYY-MM-DD date");
  var items = inv.line_items || [];
  if (!items.length) rec(false, "line items", "no line items extracted");
  items.forEach(function (li, i) {
    var exp = li.quantity * li.unit_price;
    rec(Math.abs(exp - li.amount) <= TOL, "line " + (i + 1) + " amount",
        li.quantity + " x " + li.unit_price + " = " + exp.toFixed(2) +
        ", but amount is " + Number(li.amount).toFixed(2));
  });
  var sum = items.reduce(function (a, li) { return a + li.amount; }, 0);
  rec(Math.abs(sum - inv.subtotal) <= TOL, "subtotal reconciliation",
      "line items sum to " + sum.toFixed(2) + " but subtotal is " + Number(inv.subtotal).toFixed(2));
  rec(Math.abs(inv.subtotal + inv.tax - inv.total) <= TOL, "total reconciliation",
      "subtotal + tax = " + (inv.subtotal + inv.tax).toFixed(2) +
      " but total is " + Number(inv.total).toFixed(2));
  return {passed: passed, issues: issues, ok: !issues.length,
          confidence: !issues.length ? "high" : issues.length === 1 ? "medium" : "low"};
}

function money(v, cur) {
  try { return new Intl.NumberFormat(undefined, {style: "currency", currency: cur}).format(v); }
  catch (e) { return cur + " " + Number(v).toFixed(2); }
}
function esc(s) {
  return String(s).replace(/[&<>"']/g, function (c) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
  });
}

function renderResult(inv, val) {
  var cur = inv.currency;
  document.getElementById("r-meta").innerHTML =
    [["Vendor", inv.vendor], ["Invoice #", inv.invoice_number], ["Date", inv.date],
     ["Total", money(inv.total, cur)]].map(function (m) {
      return "<div class='meta'><span>" + m[0] + "</span><strong>" + esc(m[1]) + "</strong></div>";
    }).join("");

  var rows = (inv.line_items || []).map(function (li) {
    return "<tr><td>" + esc(li.description) + "</td><td class='num'>" + li.quantity +
      "</td><td class='num'>" + money(li.unit_price, cur) +
      "</td><td class='num'>" + money(li.amount, cur) + "</td></tr>";
  }).join("");
  document.getElementById("r-table").innerHTML =
    "<thead><tr><th>Description</th><th class='num'>Qty</th><th class='num'>Unit</th>" +
    "<th class='num'>Amount</th></tr></thead><tbody>" + rows + "</tbody><tfoot>" +
    "<tr><td colspan='3'>Subtotal</td><td class='num'>" + money(inv.subtotal, cur) + "</td></tr>" +
    "<tr><td colspan='3'>Tax</td><td class='num'>" + money(inv.tax, cur) + "</td></tr>" +
    "<tr class='grand'><td colspan='3'>Total</td><td class='num'>" + money(inv.total, cur) + "</td></tr></tfoot>";

  var badge = document.getElementById("r-badge");
  if (val.ok) {
    badge.className = "badge ok";
    badge.innerHTML = "&#10003; " + val.passed.length +
      " validation checks passed &middot; confidence: high";
  } else {
    badge.className = "badge warn";
    badge.innerHTML = "&#9888; " + val.issues.length + " issue(s) flagged &middot; confidence: " +
      val.confidence + " &mdash; " + esc(val.issues.join("; "));
  }
  document.getElementById("r-json").textContent = JSON.stringify(payload(inv, val), null, 2);
  document.getElementById("trial-result").style.display = "block";
}

function payload(inv, val) {
  return {invoice: inv, validation: {ok: val.ok, confidence: val.confidence,
          checks_passed: val.passed.length, issues: val.issues}};
}

function download(name, mime, content) {
  var a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], {type: mime}));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}

function toCsv(inv) {
  function cell(v) {
    v = String(v == null ? "" : v);
    return /[",\\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
  }
  var head = ["vendor", "invoice_number", "date", "currency", "line_description",
              "quantity", "unit_price", "amount", "subtotal", "tax", "total"];
  var rows = (inv.line_items || []).map(function (li) {
    return [inv.vendor, inv.invoice_number, inv.date, inv.currency, li.description,
            li.quantity, li.unit_price, li.amount, inv.subtotal, inv.tax, inv.total]
      .map(cell).join(",");
  });
  return [head.join(",")].concat(rows).join("\\r\\n");
}

(function () {
  var dz = document.getElementById("dropzone");
  var input = document.getElementById("file-input");
  var status = document.getElementById("trial-status");
  var errBox = document.getElementById("trial-error");
  var busy = false;
  var lastInv = null, lastVal = null;

  function setStatus(msg) {
    status.style.display = msg ? "block" : "none";
    status.innerHTML = msg ? "<span class='spin'></span>" + esc(msg) : "";
  }
  function setError(msg) {
    errBox.style.display = msg ? "block" : "none";
    errBox.textContent = msg || "";
  }

  async function handle(file) {
    if (busy || !file) return;
    if (file.type !== "application/pdf" && !/\.pdf$/i.test(file.name)) {
      setError("Please drop a PDF file."); return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("File is larger than 10 MB."); return;
    }
    busy = true;
    setError("");
    document.getElementById("trial-result").style.display = "none";
    try {
      setStatus("Extracting text from " + file.name + "...");
      var text = await extractPdfText(file);
      if (!text.trim()) throw new Error(
        "No text found in this PDF — it may be a scanned image. The demo handles text-based PDFs only.");
      setStatus("Parsing with " + MODEL + "...");
      var inv = await callParser(text);
      setStatus("Validating...");
      var val = validateInvoice(inv);
      lastInv = inv; lastVal = val;
      renderResult(inv, val);
      setStatus("");
    } catch (e) {
      setStatus("");
      setError(e.message === "RATE_LIMIT"
        ? "Trial limit reached: 5 extractions per hour per IP. Please try again later."
        : (e.message || "Something went wrong. Please try again."));
    } finally {
      busy = false;
    }
  }

  dz.addEventListener("click", function () { input.click(); });
  dz.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); }
  });
  input.addEventListener("change", function () { handle(input.files[0]); input.value = ""; });
  ["dragenter", "dragover"].forEach(function (ev) {
    dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add("drag"); });
  });
  ["dragleave", "drop"].forEach(function (ev) {
    dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove("drag"); });
  });
  dz.addEventListener("drop", function (e) {
    handle(e.dataTransfer.files && e.dataTransfer.files[0]);
  });

  document.getElementById("dl-json").addEventListener("click", function () {
    if (lastInv) download("invoice_extracted.json", "application/json",
      JSON.stringify(payload(lastInv, lastVal), null, 2));
  });
  document.getElementById("dl-csv").addEventListener("click", function () {
    if (lastInv) download("invoice_extracted.csv", "text/csv", toCsv(lastInv));
  });
})();
</script>

</body>
</html>
"""


if __name__ == "__main__":
    print(f"wrote {build()}")
