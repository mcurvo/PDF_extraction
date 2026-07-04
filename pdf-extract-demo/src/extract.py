"""PDF content extraction: text and page images.

Primary text extraction uses pdfplumber (best layout fidelity for
digital PDFs). If pdfplumber fails or returns no text, falls back to
PyMuPDF. Page rasterization (for previews) always uses PyMuPDF.
"""

from __future__ import annotations

from pathlib import Path


def extract_text(pdf_path: str | Path) -> str:
    """Extract all text from a PDF.

    Tries pdfplumber first; falls back to PyMuPDF if pdfplumber raises
    or produces an empty result.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Concatenated text of all pages, pages separated by form feeds.

    Raises:
        FileNotFoundError: If the PDF does not exist.
        RuntimeError: If neither backend can extract any text.
    """
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    text = ""
    try:
        text = _extract_with_pdfplumber(path)
    except Exception:
        pass

    if not text.strip():
        text = _extract_with_pymupdf(path)

    if not text.strip():
        raise RuntimeError(
            f"No extractable text in {path.name}. "
            "The PDF may be a scanned image; OCR is out of scope for this demo."
        )
    return text


def _extract_with_pdfplumber(path: Path) -> str:
    """Extract text using pdfplumber."""
    import pdfplumber

    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\f".join(pages)


def _extract_with_pymupdf(path: Path) -> str:
    """Extract text using PyMuPDF (fitz)."""
    import fitz

    pages: list[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            pages.append(page.get_text())
    return "\f".join(pages)


def render_page_image(
    pdf_path: str | Path,
    output_path: str | Path,
    page_number: int = 0,
    dpi: int = 150,
) -> Path:
    """Rasterize one PDF page to a PNG file.

    Args:
        pdf_path: Path to the PDF file.
        output_path: Where to write the PNG.
        page_number: Zero-based page index (default: first page).
        dpi: Render resolution.

    Returns:
        Path to the written PNG.
    """
    import fitz

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with fitz.open(pdf_path) as doc:
        page = doc[page_number]
        pix = page.get_pixmap(dpi=dpi)
        pix.save(out)
    return out
