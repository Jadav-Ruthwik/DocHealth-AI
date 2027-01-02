"""Extract lab-report text from embedded PDF text or scanned pages.

PyMuPDF's plain text extraction often emits each table cell on a separate line.
Rebuild rows from word coordinates so the medical parser receives one row per test.
"""
import os
import shutil
import time
from io import BytesIO

import pymupdf
import pytesseract
from PIL import Image, ImageOps


TESSERACT_PATH = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
if not TESSERACT_PATH and os.name == "nt":
    candidate = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(candidate):
        TESSERACT_PATH = candidate

if TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def _extract_table_rows(page):
    """Group positioned PDF words into human-readable rows.

    This preserves associations between a lab test label and the value/unit/
    reference cells that PyMuPDF commonly separates with line breaks.
    """
    words = page.get_text("words")
    if not words:
        return ""

    rows = []
    for word in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        midpoint = (word[1] + word[3]) / 2
        row = next((r for r in rows if abs(r["midpoint"] - midpoint) <= 3.0), None)
        if row is None:
            row = {"midpoint": midpoint, "words": []}
            rows.append(row)
        row["words"].append(word)

    return "\n".join(
        " ".join(str(word[4]) for word in sorted(row["words"], key=lambda w: w[0]))
        for row in sorted(rows, key=lambda row: row["midpoint"])
    )


def extract_text_with_ocr(pdf_content):
    """Return readable report text and whether scanned-page OCR was needed."""
    started = time.monotonic()
    pages = []
    ocr_used = False

    try:
        with pymupdf.open(stream=pdf_content, filetype="pdf") as document:
            for page_number, page in enumerate(document, start=1):
                # Use coordinates for native PDFs containing tables and columns.
                page_text = _extract_table_rows(page).strip()
                if len(page_text) < 30:
                    if not TESSERACT_PATH:
                        raise RuntimeError("Tesseract is required for scanned PDF pages.")
                    print(f"OCR started: page {page_number}")
                    pixmap = page.get_pixmap(
                        dpi=200, colorspace=pymupdf.csGRAY, alpha=False,
                    )
                    with Image.open(BytesIO(pixmap.tobytes("png"))) as source:
                        image = ImageOps.autocontrast(source.convert("L"))
                        page_text = pytesseract.image_to_string(
                            image, lang="eng", config="--oem 1 --psm 6",
                            timeout=90,
                        ).strip()
                    ocr_used = True
                    print(f"OCR completed: page {page_number}")
                pages.append(page_text)
    except Exception as exc:
        print(f"PDF text extraction failed: {type(exc).__name__}")
        raise RuntimeError("Unable to extract text from this PDF.") from exc

    print(f"PDF extraction completed in {time.monotonic() - started:.2f}s")
    return "\n\n".join(pages), ocr_used
