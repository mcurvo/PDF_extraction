"""Generate three fictional invoice PDFs with deliberately varied layouts.

All companies, people and numbers are fictional. Run once:
    python samples/make_samples.py
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

SAMPLES_DIR = Path(__file__).parent


def _table(
    c: Canvas,
    x: float,
    y: float,
    widths: list[float],
    rows: list[list[str]],
    header_bg: colors.Color,
    row_h: float = 18,
    font: str = "Helvetica",
    size: int = 9,
) -> float:
    """Draw a simple table; returns the y coordinate below the last row."""
    for r, row in enumerate(rows):
        cy = y - r * row_h
        if r == 0:
            c.setFillColor(header_bg)
            c.rect(x, cy - 5, sum(widths), row_h, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont(font + "-Bold", size)
        else:
            c.setFillColor(colors.black)
            c.setFont(font, size)
        cx = x + 6
        for w, cell in zip(widths, row):
            c.drawString(cx, cy, cell)
            cx += w
    return y - len(rows) * row_h


def invoice_1() -> None:
    """Modern SaaS invoice: blue banner, USD, 8.5% tax."""
    path = SAMPLES_DIR / "invoice_northwind_cloud.pdf"
    c = Canvas(str(path), pagesize=letter)
    w, h = letter

    blue = colors.HexColor("#1d4ed8")
    c.setFillColor(blue)
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(40, h - 55, "Northwind Cloud Services LLC")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 75, "2200 Harbor Blvd, Suite 410, Austin, TX 78701  ·  billing@northwindcloud.example")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 130, "INVOICE")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 150, "Invoice #: NW-2026-0347")
    c.drawString(40, h - 165, "Date: 2026-06-12")
    c.drawString(40, h - 180, "Due: 2026-07-12 (Net 30)")

    c.drawString(360, h - 150, "Bill To:")
    c.setFont("Helvetica-Bold", 10)
    c.drawString(360, h - 165, "Beltran Logistics Inc.")
    c.setFont("Helvetica", 10)
    c.drawString(360, h - 180, "88 Commerce Way, Denver, CO 80202")

    rows = [
        ["Description", "Qty", "Unit Price", "Amount"],
        ["Cloud compute — standard instances (June)", "640", "$0.12", "$76.80"],
        ["Managed PostgreSQL — production tier", "1", "$290.00", "$290.00"],
        ["Object storage (per TB-month)", "14", "$21.50", "$301.00"],
        ["Priority support plan", "1", "$450.00", "$450.00"],
    ]
    y = _table(c, 40, h - 230, [300, 60, 80, 80], rows, blue)

    c.setFont("Helvetica", 10)
    c.drawRightString(480, y - 20, "Subtotal:")
    c.drawRightString(560, y - 20, "$1,117.80")
    c.drawRightString(480, y - 36, "Sales Tax (8.5%):")
    c.drawRightString(560, y - 36, "$95.01")
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(480, y - 56, "Total Due (USD):")
    c.drawRightString(560, y - 56, "$1,212.81")

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(40, 60, "Payment via ACH to account ending 4417. Late payments accrue 1.5% monthly interest.")
    c.save()
    print(f"wrote {path.name}")


def invoice_2() -> None:
    """Minimal European consultancy invoice: A4, EUR, 21% VAT, right-aligned header."""
    path = SAMPLES_DIR / "invoice_atelier_verne.pdf"
    c = Canvas(str(path), pagesize=A4)
    w, h = A4

    c.setFont("Helvetica-Bold", 20)
    c.drawRightString(w - 25 * mm, h - 30 * mm, "Atelier Verne SARL")
    c.setFont("Helvetica", 9)
    c.drawRightString(w - 25 * mm, h - 36 * mm, "14 Rue des Ateliers, 69002 Lyon, France")
    c.drawRightString(w - 25 * mm, h - 41 * mm, "SIRET 512 384 776 00021 · TVA FR 42 512384776")

    c.setStrokeColor(colors.HexColor("#111111"))
    c.setLineWidth(2)
    c.line(25 * mm, h - 50 * mm, w - 25 * mm, h - 50 * mm)

    c.setFont("Helvetica", 10)
    c.drawString(25 * mm, h - 60 * mm, "Facture / Invoice: AV-1189")
    c.drawString(25 * mm, h - 66 * mm, "Date d'émission: 28/05/2026")
    c.drawString(25 * mm, h - 72 * mm, "Client: Meridian Studio GmbH, Torstraße 98, 10119 Berlin")

    rows = [
        ["Prestation / Service", "Jours", "Taux/jour", "Montant"],
        ["UX research & discovery workshop", "3", "€780.00", "€2,340.00"],
        ["Design system — component library", "6", "€780.00", "€4,680.00"],
        ["Handoff & documentation", "1.5", "€780.00", "€1,170.00"],
    ]
    dark = colors.HexColor("#111111")
    y = _table(c, 25 * mm, h - 85 * mm, [220, 60, 80, 90], rows, dark)

    c.setFont("Helvetica", 10)
    c.drawRightString(w - 60 * mm, y - 20, "Sous-total HT:")
    c.drawRightString(w - 25 * mm, y - 20, "€8,190.00")
    c.drawRightString(w - 60 * mm, y - 36, "TVA (21%):")
    c.drawRightString(w - 25 * mm, y - 36, "€1,719.90")
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(w - 60 * mm, y - 56, "Total TTC (EUR):")
    c.drawRightString(w - 25 * mm, y - 56, "€9,909.90")

    c.setFont("Helvetica", 8)
    c.drawString(25 * mm, 25 * mm, "Paiement à 45 jours par virement — IBAN FR76 3000 4028 3798 7654 3210 907")
    c.save()
    print(f"wrote {path.name}")


def invoice_3() -> None:
    """Dense hardware supplier invoice: many line items, BRL, no tax line styling frills."""
    path = SAMPLES_DIR / "invoice_ferragem_ipiranga.pdf"
    c = Canvas(str(path), pagesize=letter)
    w, h = letter

    green = colors.HexColor("#166534")
    c.setFont("Courier-Bold", 18)
    c.setFillColor(green)
    c.drawCentredString(w / 2, h - 50, "FERRAGEM IPIRANGA LTDA")
    c.setFillColor(colors.black)
    c.setFont("Courier", 9)
    c.drawCentredString(w / 2, h - 65, "Av. Industrial 1520 - Cuiabá/MT - CNPJ 08.774.312/0001-55")
    c.drawCentredString(w / 2, h - 78, "NOTA / INVOICE No. FI-88231   *   Emissão: 03/06/2026   *   Moeda: BRL")

    c.setLineWidth(1)
    c.line(40, h - 90, w - 40, h - 90)
    c.setFont("Courier", 9)
    c.drawString(40, h - 108, "CLIENTE: Construtora Vale Alto S.A. - Obra 17, Rondonópolis/MT")

    rows = [
        ["Item", "Qtd", "Preço Unit.", "Total"],
        ["Cimento CP-II 50kg", "120", "R$ 34.90", "R$ 4,188.00"],
        ["Vergalhão de aço 10mm (barra 12m)", "85", "R$ 52.75", "R$ 4,483.75"],
        ["Areia média lavada (m³)", "18", "R$ 145.00", "R$ 2,610.00"],
        ["Brita 1 (m³)", "12", "R$ 138.50", "R$ 1,662.00"],
        ["Tábua de pinus 30cm x 3m", "60", "R$ 28.40", "R$ 1,704.00"],
        ["Prego 18x27 (kg)", "25", "R$ 16.80", "R$ 420.00"],
        ["Arame recozido BWG 18 (kg)", "30", "R$ 19.90", "R$ 597.00"],
    ]
    y = _table(c, 40, h - 135, [260, 60, 90, 90], rows, green, font="Courier")

    c.setFont("Courier", 10)
    c.drawRightString(470, y - 20, "SUBTOTAL:")
    c.drawRightString(560, y - 20, "R$ 15,664.75")
    c.drawRightString(470, y - 36, "ICMS (17%):")
    c.drawRightString(560, y - 36, "R$ 2,663.01")
    c.setFont("Courier-Bold", 12)
    c.drawRightString(470, y - 56, "TOTAL GERAL:")
    c.drawRightString(560, y - 56, "R$ 18,327.76")

    c.setFont("Courier", 8)
    c.drawString(40, 60, "Pagamento: boleto bancário em 28 dias. Entrega FOB - frete por conta do cliente.")
    c.save()
    print(f"wrote {path.name}")


if __name__ == "__main__":
    invoice_1()
    invoice_2()
    invoice_3()
