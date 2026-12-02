"""Check a digital rate card (or one extraction pass) against its pricing guide.

usage: python check_card.py CARD.json GUIDE.pdf [--json OUT.json]

GUIDE.pdf can be the original or the copy from strip_hidden.py: visibility is measured on the rendered page either way.

Errors (exit code 1):
  - a rate is missing a required field, or its cost isn't a whole number
  - a rate's cost isn't printed visibly on the page it cites (misread, invented, or taken from under a black box)
  - a surcharge amount isn't printed visibly on its page
  - a surcharge's triggers are missing or not in the vocabulary (reference/schema.md), a "deductible" trigger
    without the numeric `deductible` it switches to, or a "mileage" trigger without odo_min/odo_max
Warnings:
  - a page has more rate cells with a value than visible prints of it (a cell entered twice?)
  - numbers of 100 or more printed on a rate page that no rate or surcharge uses (missed cells?)
"""
import collections
import json
import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfvis  # noqa: E402

# Surcharge trigger codes (reference/schema.md): what makes a surcharge apply. Keep in step with the pricer.
TRIGGERS = {
    "4wd", "turbo", "supercharger", "diesel", "hybrid", "1ton", "drw", "10cyl", "12cyl", "lifted",
    "oversized_wheels", "commercial", "snowplow", "gray_market", "branded_title", "named_vehicle",
    "mileage", "deductible", "option",
}
RATE_FIELDS = ["program", "coverage", "class", "odo_min", "odo_max", "term_months", "term_miles", "deductible", "cost", "page"]


def check(card, pdf):
    doc = pymupdf.open(pdf)
    visible, hidden = {}, {}
    for page in doc:
        v, h = collections.Counter(), collections.Counter()
        for _, t, c in pdfvis.page_words(page):
            n = pdfvis.number(t)
            if n is not None:
                (h if pdfvis.is_hidden(c) else v)[abs(n)] += 1
        visible[page.number + 1], hidden[page.number + 1] = v, h

    errors, warnings = [], []
    used = collections.defaultdict(collections.Counter)
    for i, r in enumerate(card.get("rates", [])):
        missing = [f for f in RATE_FIELDS if f not in r]
        if missing:
            errors.append(f"rate {i}: missing {', '.join(missing)}")
            continue
        if not isinstance(r["cost"], int) or isinstance(r["cost"], bool):
            errors.append(f"rate {i}: cost {r['cost']!r} isn't a whole number")
            continue
        p = r["page"]
        if p not in visible:
            errors.append(f"rate {i}: page {p} isn't in the guide")
            continue
        used[p][r["cost"]] += 1
    for p, costs in sorted(used.items()):
        for cost, n in sorted(costs.items()):
            shown = visible[p][cost]
            if shown == 0:
                where = "only under a black box (hidden)" if hidden[p][cost] else "not on the page"
                errors.append(f"page {p}: {n} rate(s) cost {cost}, which is {where}")
            elif n > shown:
                warnings.append(f"page {p}: {n} rates cost {cost} but it's printed {shown} time(s)")

    sur_used = collections.defaultdict(collections.Counter)
    for i, s in enumerate(card.get("surcharges", [])):
        p, amt = s.get("page"), s.get("amount")
        tr = s.get("triggers")
        if not isinstance(tr, list) or not tr:
            errors.append(f"surcharge {i} ({s.get('label')}): no triggers")
        else:
            unknown = [t for t in tr if t not in TRIGGERS]
            if unknown:
                errors.append(f"surcharge {i} ({s.get('label')}): unknown triggers {unknown}")
            if "deductible" in tr and not isinstance(s.get("deductible"), int):
                errors.append(f"surcharge {i} ({s.get('label')}): deductible trigger without the deductible it switches to")
            if "mileage" in tr and s.get("odo_min") is None and s.get("odo_max") is None:
                errors.append(f"surcharge {i} ({s.get('label')}): mileage trigger without odo_min/odo_max")
        if s.get("available") is False and amt is None and p in visible:
            continue  # printed "N/A": not offered, no amount
        if p not in visible or not isinstance(amt, (int, float)):
            errors.append(f"surcharge {i} ({s.get('label')}): missing or bad page/amount")
            continue
        sur_used[p][abs(amt)] += 1
        if visible[p][abs(amt)] == 0:
            where = "only under a black box (hidden)" if hidden[p][abs(amt)] else "not on the page"
            errors.append(f"surcharge {i} ({s.get('label')}): {amt} on page {p} is {where}")

    # numbers that are bounds or labels, not prices: odometer bands, terms, deductibles, model years
    labels = {v for r in card.get("rates", []) for f in ("odo_min", "odo_max", "term_months", "term_miles", "deductible")
              if isinstance(v := r.get(f), int)}
    labels |= {v + 1 for v in labels} | set(range(1990, 2036)) | {9999}
    for p in sorted(used):
        left = visible[p] - used[p] - sur_used[p]
        missed = sorted(v for v in left.elements() if isinstance(v, int) and v >= 100 and v not in labels)
        if missed:
            warnings.append(f"page {p}: {len(missed)} printed numbers >= 100 unused (missed cells?): {missed[:15]}")

    summary = {"rates": len(card.get("rates", [])), "surcharges": len(card.get("surcharges", [])),
               "class_rules": len(card.get("class_rules", [])), "errors": len(errors), "warnings": len(warnings)}
    return summary, errors, warnings


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    summary, errors, warnings = check(json.load(open(sys.argv[1])), sys.argv[2])
    print(json.dumps(summary))
    for e in errors[:40]:
        print("ERROR", e)
    if len(errors) > 40:
        print(f"... {len(errors) - 40} more errors")
    for w in warnings[:20]:
        print("WARN ", w)
    if len(warnings) > 20:
        print(f"... {len(warnings) - 20} more warnings")
    if "--json" in sys.argv:
        json.dump({"summary": summary, "errors": errors, "warnings": warnings},
                  open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    sys.exit(1 if errors else 0)
