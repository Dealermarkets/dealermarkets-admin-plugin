# Digital rate card format

One JSON file per pricing guide version. Prices are computed from it in code, so it must hold every printed price cell exactly as printed, and every rule code needs to pick the right cell. `example-card.json` is a complete card for the made-up guide `example-guide.pdf`: read both before you start.

Version 1 covers vehicle service contract (VSC) guides: vehicle classes, odometer bands, terms in months and miles. Other products priced by vehicle class and term use the same shape: tire and wheel, road hazard bundles and limited warranties have been built with it (a coverage per printed plan or tier, no odometer bands, term miles null when none are printed).

## Fields

```jsonc
{
  "guide": "short key, e.g. example_shield",
  "provider": "as printed (reference only: dealers see the provider's name from DealerMarkets)", "product": "as printed",
  "effective_date": "as printed, or null",
  "revision": "form code or version footer when no date is printed, or null",
  "flags": ["anything saying this isn't a final dealer card: 'SAMPLE', 'Effective Date: Pending', 'WEST RATES'"],

  "programs": [{"id": "new", "label": "as printed", "condition": "new|used|wrap|certified|other",
                "max_age": "as printed, e.g. 'current model year + 4 back', or null",
                "max_odometer": 12000, "page": 1,
                "eligibility": [{"coverages": null, "fuel": null, "makes": null, "condition": null,
                                 "max_age": 4, "max_odometer": 12000, "min_odometer": null,
                                 "printed": "as printed", "page": 1}]}],
  "model_year_rule": {"calendar_year": false, "printed": "as printed, or null", "page": null},
  "coverages": [{"id": "platinum", "program": "new", "label": "as printed", "page": 3}],

  "class_rules": [{"make": "FORD", "models": "as printed: 'F150 RAPTOR', 'ALL OTHERS', 'ALL'",
                   "condition": "as printed: '4X4 Equipped', 'Hybrid', '10 cylinder', or null",
                   "program": "program id, or null when the chart applies to every program",
                   "class": "as printed; 'N/A' or 'NE' when printed as not eligible",
                   "page": 2, "note": null}],
  "class_notes": [{"text": "chart-wide notes that change a class, e.g. 'NEW VEH - 1 CLASS REDUCTION', and where it's printed", "page": 2}],

  "rates": [{"program": "new", "coverage": "platinum", "class": "3", "fuel": "ICE|EV|Hybrid|null",
             "odo_min": 0, "odo_max": 12000, "term_months": 60, "term_miles": 100000,
             "deductible": 100, "cost": 1000, "page": 6}],

  "surcharges": [{"code": "as printed or null", "label": "as printed", "amount": 150,
                  "kind": "mandatory|optional|discount",
                  "applies_to": "as printed (vehicle type, engine, drivetrain, use...)",
                  "triggers": ["4wd"], "deductible": null,
                  "programs": ["new"], "coverages": null, "classes": ["1", "2"], "term_months": null,
                  "scope": "anything else about when it applies, as printed",
                  "page": 1}],
  "exclusions": [{"text": "as printed", "page": 2}],

  "card": {"version": 1, "built": "YYYY-MM-DD", "pdf": "file name of the original guide", "pages": 11,
           "passes": ["pass-a.json", "pass-b.json"], "base": "a|b (whose ids and row splits the card keeps)",
           "counts": {"rates": 0, "class_rules": 0, "surcharges": 0, "exclusions": 0},
           "hidden": {"words": 0, "pages": [3, 4]},
           "schema_notes": ["any field added or used differently from this file, and why"]},
  "resolved": [{"item": "what differed", "page": 3, "a": "...", "b": "...", "chosen": "...", "how": "page 3 image shows 1,245"}],
  "reading_differences": [{"item": "...", "page": 3, "a": "...", "b": "...", "why_open": "..."}],
  "encoding_decisions": [{"item": "...", "page": 3, "readings": ["reading 1", "reading 2"], "card_now": "what the card does today", "affects": "which prices or vehicles"}],
  "heads_ups": [{"item": "...", "page": 3, "why": "..."}]
}
```

## Rules

- **One `rates` row per printed price cell.** Never compute, infer or copy a price that isn't printed in that cell. A blank, shaded or "N/A" cell has no row.
- **Costs are dealer cost in whole dollars as printed** (no `$`, no commas). A printed price with cents or a decimal is a heads-up, not a rounded number.
- **Odometer and term miles are whole miles.** Store the printed bounds: a band "12-40K" is `odo_min` 12000, `odo_max` 40000; "0-12K" is 0 and 12000. An open band ("150K+") has `odo_max` null. No odometer bands printed: `odo_min` and `odo_max` null. No term miles printed, or unlimited ("UnLtd", "Unlimited Mileage"): `term_miles` null (keep `term_printed` when the page prints a term like "72 / UnLtd").
- **`deductible`:** the deductible the printed cell is for. When the page prints one deductible for the whole table ("$100 deductible"), use it on every row. When nothing says, null, and add an encoding decision.
- **Surcharges and discounts:** store each printed amount once. A discount (printed SUBTRACT, CREDIT, LESS, in brackets or with a minus) has a **negative** `amount` and `kind: "discount"`. Use `programs`, `coverages`, `classes` and `term_months` (lists, or null for "all") for the scope the page prints; put the rest in `scope`. A surcharge printed "N/A" for some classes or terms: `amount` null and `"available": false` for that scope.
- **Surcharge triggers:** every surcharge gets `triggers`, a list of codes saying what makes it apply; prices are computed from these, never from the label's wording. A surcharge applies when the vehicle or the dealer's choice has **any** of its codes, and is added once even if several match ("Turbo / Supercharged" is `["turbo", "supercharger"]`). Codes:
  - Vehicle: `4wd` (4WD, AWD, 4x4), `turbo`, `supercharger`, `diesel`, `hybrid`, `1ton` (1 ton and over), `drw` (dual rear wheels), `10cyl`, `12cyl`, `lifted` (lifted or lowered), `oversized_wheels` (oversized rims or tires), `commercial` (commercial use), `snowplow`, `gray_market`, `branded_title` (salvage, rebuilt, branded title), `named_vehicle` (the label names particular makes, models or engines, e.g. "Cadillac Northstar"; applied when the vehicle is matched to that label).
  - `mileage`: charged by the vehicle's odometer; set `odo_min`/`odo_max`.
  - `deductible`: switches the contract from the table's deductible to another; set `deductible` to that amount (the "$0 DEDUCTIBLE" line is `"deductible": 0`).
  - `option`: the dealer chooses it (optional coverages, disappearing or reducing deductibles, extra term miles).
  - A line covering several things gets every code that applies ("Commercial, Snow Plows" is `["commercial", "snowplow"]`). A line that applies only when two things are both true ("1 Ton 4x4") gets the narrower code (`1ton`) and an encoding decision. If nothing fits, use the closest code and add an encoding decision; never leave `triggers` empty.
- **Eligibility limits** (`programs[].eligibility`): the vehicle age and odometer limits as numbers, so code can check them. `max_age` and `max_odometer` stay on the program as printed text; `eligibility` turns them into numbers. One entry per distinct printed limit; `coverages` (coverage ids), `fuel` (`ICE|EV|Hybrid`), `makes` (make names only, as printed), `condition` (`new|used`) and `codes` (vehicle trigger codes, e.g. `["diesel"]` for "5 years old on Diesel Wrap") narrow it, null for all. A vehicle must meet every entry that applies to it. Write an entry even when nothing is printed (all limits null, `printed` "none printed").
  - `max_age`: the oldest eligible vehicle, in model years back from the current model year. "Current Model Year and 4 Model Years Back", "up to 4 years old" and "Current +4MY" are all 4; "up to 1 year old" is 1; current model year only is 0. null when none is printed.
  - `max_odometer` / `min_odometer`: whole miles at the time of sale ("12,000 miles or fewer" is `max_odometer` 12000). When a table's odometer bands start or stop short of these, the bands decide the price; the limits here are only what's printed as eligibility.
  - A limit that depends on something the schema can't express (e.g. "varies by make" with no list): the closest entry plus an encoding decision.
- **`model_year_rule`:** how the guide defines the current model year. `calendar_year: true` when it prints that the model year changes on January 1 ("MODEL YEAR CHANGE EFFECTIVE EACH JANUARY 1ST"): the current model year is the calendar year. Otherwise `false` and `printed` null: DealerMarkets then checks the age both ways (from the calendar year, and from the newest model year on sale) and shows both readings when they disagree.
- **Class chart rows:** one `class_rules` row per printed make/model row (keep the printed model text whole, don't split it into models). `program` is one program id, or null for every program: when a row applies to some programs and not others, write one row per program, with `class` "NE" for the programs a footnote or mark makes it ineligible for. A printed ineligible-vehicles list also gets one row per make (or make and model) with `class` "N/A".
- **Exclusions:** one `exclusions` row per printed item (each numbered or bulleted line, each make in an excluded-makes list), not one row per list.
- **Every row carries its page** (1-based page of the PDF).
- **Hidden text never goes in.** Extract only from the copy `strip_hidden.py` made. A blacked-out area is a heads-up ("not offered here; confirm with the provider"), never cells.
- **Extensions seen in real guides** (add them when a guide needs them, and list them in `card.schema_notes`):
  - `rates.make_group`, `class_rules.make_group`: a table priced by make or make group as well as class (wrap programs, or a table with one row per make, each with its own term and limits). Every class chart row whose make has rates gets the `make_group` of that make's rate rows, exactly as the rates spell it, so the class chart lookup hands it to pricing. Never add a separate `rates.make`: pricing only reads `make_group`. Per-make age or mileage limits go in `programs[].eligibility` with `makes` (as the chart spells them).
  - `rates.gvwr_min`, `gvwr_max`: classes defined by weight rating (commercial guides).
  - `rates.rate_class`: a printed class like "A3" when `class` holds the chart class ("3").
  - `rates.deductibles_not_available`: deductibles a shaded cell says can't be sold with it.
  - `rates.term_printed`: the term as printed when it can't be split into months and miles ("10/100").

## The three review lists

Everything the passes or the merge couldn't settle goes in exactly one of these. Be specific: page, table, vehicles or cells affected. Plain words.

- **`reading_differences`:** the two passes read the page differently and the page doesn't settle it (blurred, cut off, overlapping text). Ours to fix: the admin picks the value. Expect none.
- **`encoding_decisions`:** what's printed is clear, but it can be applied two ways and DealerMarkets must choose how the card encodes it. Examples: a class note printed inside one make's box (that make only, or the whole chart?); a surcharge the page doesn't mark mandatory or optional; the same model printed in two classes; which band a vehicle on a shared band edge (exactly 12,000 miles) falls in. Say what the card does today.
- **`heads_ups`:** problems the card can't fix: the provider has to send a different or corrected guide, or confirm something. "SAMPLE", "Effective Date: Pending", a region card ("WEST RATES"), missing pages or a missing class chart, blacked-out areas, tables that look wrong (a longer term cheaper than a shorter one), a make both classed and listed ineligible.
