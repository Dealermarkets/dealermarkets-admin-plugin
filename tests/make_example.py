"""Build the made-up reference guide and its digital rate card, then test the skill's scripts on them.

usage: python tests/make_example.py      (needs PyMuPDF: pip install pymupdf)

Writes skills/create-digital-rate-card/reference/example-guide.pdf and example-card.json from the same data, so the
card always matches the PDF. Every provider, product and price here is invented. The guide has a blacked-out area
with old prices still in its text layer, like real guides, so the test checks that strip_hidden.py removes them and
check_card.py passes the card and fails a pass that took them.
"""
import copy
import json
import os
import subprocess
import sys
import tempfile

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "create-digital-rate-card")
REF = os.path.join(SKILL, "reference")

PROVIDER, PRODUCT = "Example Warranty Co.", "Example Shield VSC"
CLASSES = ["1", "2", "3"]
NEW_TERMS = [(36, 36000), (48, 60000), (60, 100000)]
NEW_PLATINUM = {(36, 36000): [610, 745, 980], (48, 60000): [790, 965, 1270], (60, 100000): [1040, 1275, 1690]}
USED_TERMS = [(24, 36000), (36, 48000)]
USED_BANDS = [(12001, 60000), (60001, 100000)]
USED_GOLD = {
    (24, 36000): {(12001, 60000): [720, 880, 1190], (60001, 100000): [905, 1110, 1495]},
    (36, 48000): {(12001, 60000): [940, 1150, 1555], (60001, 100000): [1185, 1450, 1960]},
}
HIDDEN_ROW = {(24, 36000): [1240, 1525, 2050], (36, 48000): [1610, 1975, 2670]}  # 100,001-150K: blacked out
SURCHARGES = [  # code, label, amount, kind, classes, page text, triggers, deductible
    ("A", "4WD/AWD", 100, "mandatory", ["1", "2"], "4WD/AWD (Class 1-2)              ADD    $100", ["4wd"], None),
    ("A", "4WD/AWD", 150, "mandatory", ["3"], "4WD/AWD (Class 3)                ADD    $150", ["4wd"], None),
    ("B", "Turbo / Supercharged", 75, "mandatory", None, "Turbo / Supercharged             ADD     $75", ["turbo", "supercharger"], None),
    ("C", "Commercial use", 225, "optional", None, "Commercial use (optional)        ADD    $225", ["commercial"], None),
    ("D", "$0 Deductible", 120, "optional", None, "$0 DEDUCTIBLE                    ADD    $120", ["deductible"], 0),
    ("E", "$250 Deductible", -60, "discount", None, "$250 DEDUCTIBLE              SUBTRACT    $60", ["deductible"], 250),
]
CHART = [  # make, models, condition, class
    ("BMW", "ALL", None, "3"), ("FORD", "F150", None, "2"), ("FORD", "F150 RAPTOR", None, "3"),
    ("FORD", "ALL OTHERS", None, "1"), ("HONDA", "ALL", None, "1"), ("RAM", "1500", None, "2"),
    ("RAM", "1500", "Diesel", "3"), ("TOYOTA", "ALL", None, "1"),
]
INELIGIBLE = ["FERRARI", "LAMBORGHINI", "Vehicles used for rideshare or delivery"]


def draw_table(page, x, y, header, rows, col_w, row_h=16, first_w=110):
    """A simple ruled table. Returns {(row, col): cell rect} for the body cells."""
    cells = {}
    widths = [first_w] + [col_w] * (len(header) - 1)
    for ri, row in enumerate([header] + rows):
        cx = x
        for ci, text in enumerate(row):
            r = pymupdf.Rect(cx, y + ri * row_h, cx + widths[ci], y + (ri + 1) * row_h)
            page.draw_rect(r, color=(0, 0, 0), width=0.5, fill=(0.85, 0.85, 0.85) if ri == 0 else None)
            text = str(text)
            tx = r.x0 + 3 if ci == 0 else r.x1 - 4 - pymupdf.get_text_length(text, fontname="helv", fontsize=8)
            page.insert_text((tx, r.y1 - 5), text, fontsize=8, fontname="helv")
            if ri:
                cells[(ri - 1, ci)] = r
            cx += widths[ci]
    return cells, y + (len(rows) + 1) * row_h


def money(v):
    return f"{v:,}"


def build_pdf(path):
    doc = pymupdf.open()
    # page 1: programs, rates, surcharges
    p = doc.new_page(width=612, height=792)
    p.insert_text((40, 50), f"{PROVIDER.upper()}  -  {PRODUCT.upper()}", fontsize=13, fontname="hebo")
    p.insert_text((40, 68), "Dealer cost.  Effective Date: 01/01/2027.  $100 deductible unless noted.", fontsize=9)
    p.insert_text((40, 84), "NEW: current model year and 1 prior, up to 12,000 miles.   USED: up to 10 model years, "
                  "12,001 to 150,000 miles.", fontsize=8)
    p.insert_text((40, 110), "NEW VEHICLE - PLATINUM COVERAGE (0 - 12,000 miles)", fontsize=10, fontname="hebo")
    rows = [[f"{m} / {mi // 1000}K"] + [money(v) for v in NEW_PLATINUM[(m, mi)]] for m, mi in NEW_TERMS]
    _, y = draw_table(p, 40, 118, ["TERM", "CLASS 1", "CLASS 2", "CLASS 3"], rows, 70)

    p.insert_text((40, y + 26), "USED VEHICLE - GOLD COVERAGE", fontsize=10, fontname="hebo")
    rows = []
    for m, mi in USED_TERMS:
        for lo, hi in USED_BANDS:
            rows.append([f"{m} / {mi // 1000}K   {money(lo)}-{money(hi)}"] + [money(v) for v in USED_GOLD[(m, mi)][(lo, hi)]])
        rows.append([f"{m} / {mi // 1000}K   100,001-150,000"] + [money(v) for v in HIDDEN_ROW[(m, mi)]])
    cells, y = draw_table(p, 40, y + 34, ["TERM / MILEAGE", "CLASS 1", "CLASS 2", "CLASS 3"], rows, 70, first_w=150)
    for ri in (2, 5):  # black out the 100,001-150,000 rows' prices, leaving the old numbers underneath
        p.draw_rect(cells[(ri, 1)] | cells[(ri, 3)], color=(0, 0, 0), fill=(0, 0, 0))

    p.insert_text((40, y + 26), "SURCHARGES AND DEDUCTIBLES (all programs)", fontsize=10, fontname="hebo")
    for i, s in enumerate(SURCHARGES):
        p.insert_text((48, y + 44 + i * 13), s[5], fontsize=8, fontname="cour")

    # page 2: class chart
    p = doc.new_page(width=612, height=792)
    p.insert_text((40, 50), "VEHICLE CLASSIFICATION CHART", fontsize=12, fontname="hebo")
    rows = [[mk, md + (f" ({c})" if c else ""), cl] for mk, md, c, cl in CHART]
    _, y = draw_table(p, 40, 62, ["MAKE", "MODEL", "CLASS"], rows, 140, first_w=100)
    p.insert_text((48, y + 14), "FORD: HYBRID MODELS +1 CLASS", fontsize=8, fontname="hebo")
    p.insert_text((40, y + 40), "INELIGIBLE VEHICLES", fontsize=10, fontname="hebo")
    for i, t in enumerate(INELIGIBLE):
        p.insert_text((48, y + 56 + i * 12), f"- {t}", fontsize=8)
    doc.save(path, garbage=3, deflate=True)


def build_card():
    rates = []
    for m, mi in NEW_TERMS:
        for c, v in zip(CLASSES, NEW_PLATINUM[(m, mi)]):
            rates.append({"program": "new", "coverage": "platinum", "class": c, "fuel": None, "odo_min": 0,
                          "odo_max": 12000, "term_months": m, "term_miles": mi, "deductible": 100, "cost": v, "page": 1})
    for m, mi in USED_TERMS:
        for lo, hi in USED_BANDS:
            for c, v in zip(CLASSES, USED_GOLD[(m, mi)][(lo, hi)]):
                rates.append({"program": "used", "coverage": "gold", "class": c, "fuel": None, "odo_min": lo,
                              "odo_max": hi, "term_months": m, "term_miles": mi, "deductible": 100, "cost": v, "page": 1})
    surcharges = [{"code": code, "label": label, "amount": amt, "kind": kind, "applies_to": label,
                   "triggers": trig, **({"deductible": ded} if ded is not None else {}),
                   "programs": None, "coverages": None, "classes": cls, "term_months": None,
                   "scope": "All programs" + (f", class {'-'.join(cls)}" if cls else ""), "page": 1}
                  for code, label, amt, kind, cls, _, trig, ded in SURCHARGES]
    rules = [{"make": mk, "models": md, "condition": c, "program": None, "class": cl, "page": 2, "note": None}
             for mk, md, c, cl in CHART]
    rules += [{"make": t, "models": "ALL", "condition": None, "program": None, "class": "N/A", "page": 2, "note": "Ineligible"}
              for t in INELIGIBLE[:2]]
    return {
        "guide": "example_shield", "provider": PROVIDER, "product": PRODUCT, "effective_date": "01/01/2027",
        "revision": None, "flags": [],
        "programs": [
            {"id": "new", "label": "NEW", "condition": "new", "max_age": "current model year and 1 prior",
             "max_odometer": 12000, "page": 1},
            {"id": "used", "label": "USED", "condition": "used", "max_age": "up to 10 model years",
             "max_odometer": 150000, "page": 1}],
        "coverages": [{"id": "platinum", "program": "new", "label": "PLATINUM COVERAGE", "page": 1},
                      {"id": "gold", "program": "used", "label": "GOLD COVERAGE", "page": 1}],
        "class_rules": rules,
        "class_notes": [{"text": "FORD: HYBRID MODELS +1 CLASS (printed under the Ford rows)", "page": 2}],
        "rates": rates, "surcharges": surcharges,
        "exclusions": [{"text": t, "page": 2} for t in INELIGIBLE],
        "card": {"version": 1, "built": "2027-01-05", "pdf": "example-guide.pdf", "pages": 2,
                 "passes": ["pass-a.json", "pass-b.json"], "base": "a",
                 "counts": {"rates": len(rates), "class_rules": len(rules), "surcharges": len(surcharges), "exclusions": len(INELIGIBLE)},
                 "hidden": {"words": 6, "pages": [1]}, "schema_notes": []},
        "resolved": [
            {"item": "Coverage ids: pass A 'platinum'/'gold', pass B 'new_platinum'/'used_gold'", "page": 1,
             "a": "platinum, gold", "b": "new_platinum, used_gold", "chosen": "platinum, gold", "how": "naming only; kept the base's ids"},
            {"item": "$250 deductible amount", "page": 1, "a": "-60 (discount)", "b": "60 (mandatory)",
             "chosen": "-60, discount", "how": "page 1 prints SUBTRACT"}],
        "reading_differences": [],
        "encoding_decisions": [
            {"item": "'FORD: HYBRID MODELS +1 CLASS' is printed under the Ford rows", "page": 2,
             "readings": ["Ford hybrids only", "every make's hybrids"], "card_now": "a class note only; code applies it to Ford",
             "affects": "every hybrid's class, so its price"},
            {"item": "Turbo surcharge has no class limit printed", "page": 1,
             "readings": ["every class", "classes 1-2 only, like 4WD/AWD"], "card_now": "every class",
             "affects": "turbo vehicles in class 3"}],
        "heads_ups": [
            {"item": "Used Gold 100,001-150,000 rows are blacked out", "page": 1,
             "why": "The program rules say used vehicles up to 150,000 miles, but those rows have no visible prices. "
                    "The card treats them as not offered; ask the provider to confirm."}],
    }


def run(*args):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    os.makedirs(REF, exist_ok=True)
    pdf, card_path = os.path.join(REF, "example-guide.pdf"), os.path.join(REF, "example-card.json")
    build_pdf(pdf)
    card = build_card()
    json.dump(card, open(card_path, "w"), indent=1)
    scripts = os.path.join(SKILL, "scripts")
    with tempfile.TemporaryDirectory() as tmp:
        code, out = run(os.path.join(scripts, "strip_hidden.py"), pdf, tmp)
        assert code == 0, out
        hidden = json.load(open(os.path.join(tmp, "hidden.json")))
        assert hidden["hidden_numbers"] == 6, hidden
        text = open(os.path.join(tmp, "guide-layout.txt")).read()
        assert all(money(v) not in text for row in HIDDEN_ROW.values() for v in row), "hidden prices left in the text"
        assert all(money(v) in text for row in NEW_PLATINUM.values() for v in row), "visible prices missing"
        code, out = run(os.path.join(scripts, "check_card.py"), card_path, pdf)
        assert code == 0, out
        bad = copy.deepcopy(card)  # a pass that took the blacked-out row
        bad["rates"].append(dict(card["rates"][-1], odo_min=100001, odo_max=150000, cost=HIDDEN_ROW[(36, 48000)][2]))
        json.dump(bad, open(os.path.join(tmp, "bad.json"), "w"))
        code, out = run(os.path.join(scripts, "check_card.py"), os.path.join(tmp, "bad.json"), pdf)
        assert code == 1 and "hidden" in out, out
        bad = copy.deepcopy(card)  # surcharges without triggers, or with a code outside the vocabulary
        del bad["surcharges"][0]["triggers"]
        bad["surcharges"][1]["triggers"] = ["four_wheel_drive"]
        json.dump(bad, open(os.path.join(tmp, "bad.json"), "w"))
        code, out = run(os.path.join(scripts, "check_card.py"), os.path.join(tmp, "bad.json"), pdf)
        assert code == 1 and "no triggers" in out and "unknown triggers" in out, out
    print(f"ok: wrote {os.path.relpath(pdf, ROOT)} and {os.path.relpath(card_path, ROOT)} "
          f"({len(card['rates'])} rates); strip_hidden removed 6 hidden prices; check_card passes the card and fails a hidden cell and bad triggers")


if __name__ == "__main__":
    main()
