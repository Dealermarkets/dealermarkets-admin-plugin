"""Remove hidden text from a pricing guide before anyone extracts it.

Providers often black out old prices with a filled box, leaving the numbers in the PDF's text layer underneath.
A parser reading the text sees them as real prices. This script finds every word that can't be seen on the
rendered page (pdfvis.py) and deletes it from the text layer, so the extraction never sees it. The pages look the same.

usage: python strip_hidden.py GUIDE.pdf OUTDIR

Writes to OUTDIR:
  guide.pdf          the guide with hidden text removed. Extract from this file only.
  guide-layout.txt   its text, laid out like the page (pages separated by form feeds)
  pages/page-NN.png  each page as an image, to look at
  hidden.json        where text was removed, per page: word counts and boxes, never the hidden values

Exits with an error if removing hidden text would also remove any visible word.
"""
import json
import os
import statistics
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfvis  # noqa: E402


def merge_boxes(rects, gap=4):
    """Join the hidden words' boxes into the areas a person would see as one black box."""
    boxes = []
    for r in sorted(rects, key=lambda r: (r.y0, r.x0)):
        r = pymupdf.Rect(r)
        for b in boxes:
            if pymupdf.Rect(b.x0 - gap, b.y0 - gap, b.x1 + gap, b.y1 + gap).intersects(r):
                b |= r
                break
        else:
            boxes.append(r)
    changed = True
    while changed:  # boxes can grow into each other
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if pymupdf.Rect(a.x0 - gap, a.y0 - gap, a.x1 + gap, a.y1 + gap).intersects(b):
                    boxes[i] = a | b
                    del boxes[j]
                    changed = True
                    break
            if changed:
                break
    return boxes


def layout_text(page):
    """The page's words placed on a character grid, one text line per printed line, like `pdftotext -layout`."""
    words = page.get_text("words")
    if not words:
        return ""
    cw = statistics.median((w[2] - w[0]) / max(1, len(w[4])) for w in words)  # typical character width
    lh = statistics.median(w[3] - w[1] for w in words)
    lines = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        mid = (w[1] + w[3]) / 2
        if lines and abs(lines[-1][0] - mid) < lh * 0.45:
            lines[-1][1].append(w)
        else:
            lines.append([mid, [w]])
    out = []
    for _, ws in lines:
        s = ""
        for w in sorted(ws, key=lambda w: w[0]):
            col = int(round(w[0] / cw))
            s += " " * max(1 if s else 0, col - len(s)) + w[4]
        out.append(s.rstrip())
    return "\n".join(out)


def main(src, outdir):
    os.makedirs(os.path.join(outdir, "pages"), exist_ok=True)
    doc = pymupdf.open(src)
    report = {"source": os.path.basename(src), "pages": len(doc), "hidden_words": 0, "hidden_numbers": 0, "by_page": []}
    for page in doc:
        words = pdfvis.page_words(page)
        hidden = [(r, t) for r, t, c in words if pdfvis.is_hidden(c)]
        visible = sorted(t for r, t, c in words if not pdfvis.is_hidden(c))
        if hidden:
            for r, _ in hidden:
                # inset so a redaction can't clip a visible neighbour's characters (less on tiny words like "-")
                ix, iy = min(0.5, r.width * 0.2), min(0.5, r.height * 0.2)
                page.add_redact_annot(pymupdf.Rect(r.x0 + ix, r.y0 + iy, r.x1 - ix, r.y1 - iy))
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                                  text=pymupdf.PDF_REDACT_TEXT_REMOVE)
            after = sorted(w[4] for w in page.get_text("words"))
            if after != visible:
                sys.exit(f"page {page.number + 1}: removing hidden text changed the visible words; not writing output")
            areas = merge_boxes([r for r, _ in hidden])
            nums = sum(1 for _, t in hidden if pdfvis.number(t) is not None)
            report["hidden_words"] += len(hidden)
            report["hidden_numbers"] += nums
            report["by_page"].append({"page": page.number + 1, "hidden_words": len(hidden), "hidden_numbers": nums,
                                      "areas": [[round(v) for v in (a.x0, a.y0, a.x1, a.y1)] for a in areas]})
    doc.save(os.path.join(outdir, "guide.pdf"), garbage=3, deflate=True)
    clean = pymupdf.open(os.path.join(outdir, "guide.pdf"))
    with open(os.path.join(outdir, "guide-layout.txt"), "w") as f:
        f.write("\f".join(layout_text(p) for p in clean))
    for p in clean:
        p.get_pixmap(dpi=110).save(os.path.join(outdir, "pages", f"page-{p.number + 1:02d}.png"))
    with open(os.path.join(outdir, "hidden.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(f"{report['pages']} pages; removed {report['hidden_words']} hidden words ({report['hidden_numbers']} numbers) "
          f"on {len(report['by_page'])} pages: " + ", ".join(f"p{p['page']} {p['hidden_words']}" for p in report["by_page"]))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
