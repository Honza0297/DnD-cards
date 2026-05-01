"""PDF export for cards.

Supports two modes:
  - Individual: one PDF per card at physical card size (63x88 mm).
  - A4 sheet:   cards tiled on A4 pages, scaled to 63x88 mm each.
"""

import os
import tempfile
from pathlib import Path
from typing import List

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdf_canvas

from PyQt5.QtGui import QPixmap

CARD_WIDTH_MM = 63
CARD_HEIGHT_MM = 88


def export_individual(pixmaps: List[QPixmap], names: List[str], out_dir: Path) -> int:
    """Export each card as its own single-page PDF.

    Returns the number of files written.
    """
    for pixmap, name in zip(pixmaps, names):
        pdf_path = out_dir / f"{name}.pdf"
        _single_card_pdf(pixmap, pdf_path)
    return len(pixmaps)


def export_a4_sheet(pixmaps: List[QPixmap], pdf_path: Path) -> int:
    """Tile cards onto A4 pages and write a single PDF.

    Returns the number of cards placed.
    """
    card_w = CARD_WIDTH_MM * mm
    card_h = CARD_HEIGHT_MM * mm
    page_w, page_h = A4

    cols = int(page_w // card_w)
    rows = int(page_h // card_h)
    cards_per_page = cols * rows

    margin_x = (page_w - cols * card_w) / 2
    margin_y = (page_h - rows * card_h) / 2

    c = pdf_canvas.Canvas(str(pdf_path), pagesize=A4)
    tmp_files: List[str] = []

    for i, pixmap in enumerate(pixmaps):
        if i > 0 and i % cards_per_page == 0:
            c.showPage()

        idx = i % cards_per_page
        col = idx % cols
        row = idx // cols

        x = margin_x + col * card_w
        y = page_h - margin_y - (row + 1) * card_h

        tmp = _save_tmp_png(pixmap, f"card_{i}")
        tmp_files.append(tmp)
        c.drawImage(tmp, x, y, card_w, card_h, preserveAspectRatio=True)

    c.save()
    for tmp in tmp_files:
        os.remove(tmp)
    return len(pixmaps)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _single_card_pdf(pixmap: QPixmap, pdf_path: Path) -> None:
    w = CARD_WIDTH_MM * mm
    h = CARD_HEIGHT_MM * mm
    c = pdf_canvas.Canvas(str(pdf_path), pagesize=(w, h))
    tmp = _save_tmp_png(pixmap, "card_single")
    c.drawImage(tmp, 0, 0, w, h, preserveAspectRatio=True)
    c.save()
    os.remove(tmp)


def _save_tmp_png(pixmap: QPixmap, prefix: str) -> str:
    fd, path = tempfile.mkstemp(prefix=prefix, suffix=".png")
    os.close(fd)
    pixmap.save(path, "PNG")
    return path
