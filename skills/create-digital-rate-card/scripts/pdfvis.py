"""Which words on a PDF page can actually be seen.

A word counts as visible only if its spot on the rendered page shows ink against a background. A word under a
black box (or white text on white) renders as one flat colour, so it's hidden, even though it's in the text layer.
Shared by strip_hidden.py and check_card.py. Needs PyMuPDF (`pip install pymupdf`).
"""
import re

import pymupdf

ZOOM = 2  # render at 144 dpi: enough to see small print, fast enough for 40-page guides
CONTRAST = 40  # max-min grey level inside a word's box; hidden words measure ~0, printed words 100+


def page_words(page):
    """[(rect, text, contrast)] for every word on the page, with how much ink its box shows."""
    pix = page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), colorspace=pymupdf.csGRAY, alpha=False, annots=False)
    w, h, stride, px = pix.width, pix.height, pix.stride, pix.samples
    out = []
    for x0, y0, x1, y1, text, *_ in page.get_text("words"):
        r = pymupdf.Rect(x0, y0, x1, y1)
        # inset the box a little so cell borders next to the word don't count as ink
        dx, dy = r.width * 0.05, r.height * 0.2
        a0, a1 = max(0, int((x0 + dx) * ZOOM)), min(w, int((x1 - dx) * ZOOM) + 1)
        b0, b1 = max(0, int((y0 + dy) * ZOOM)), min(h, int((y1 - dy) * ZOOM) + 1)
        lo, hi = 255, 0
        for y in range(b0, b1):
            seg = px[y * stride + a0 : y * stride + a1]
            if seg:
                lo, hi = min(lo, min(seg)), max(hi, max(seg))
        out.append((r, text, hi - lo if hi >= lo else 0))
    return out


def is_hidden(contrast):
    return contrast < CONTRAST


NUM = re.compile(r"^\(?-?\$?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?\)?[*%]?$")


def number(text):
    """The number a printed word stands for ("$1,034" -> 1034, "(150)" -> -150), or None."""
    t = text.strip().rstrip(".,;:")
    if not NUM.match(t):
        return None
    neg = t.startswith("(") or t.startswith("-")
    v = float(re.sub(r"[^\d.]", "", t))
    v = int(v) if v.is_integer() else v
    return -v if neg else v
