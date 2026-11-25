---
name: create-digital-rate-card
description: Turn a provider's pricing guide PDF (a vehicle service contract rate card) into a DealerMarkets digital rate card, the structured data prices are computed from. Use when an App Admin asks to create, extract, rebuild or check a digital rate card or pricing guide, or after a product's pricing guide is added or replaced. Runs in Claude Code or Codex (needs Python and the ability to run subagents or a second fresh pass).
---

# Creating a digital rate card

A **digital rate card** is a provider's pricing guide turned into structured data: every printed price cell, class chart row, surcharge and exclusion, each citing its page. DealerMarkets computes prices from it in code, never by reading the PDF at question time, so a wrong or missing cell becomes a wrong price for a dealer. Accuracy beats speed.

The process: remove hidden text, extract the guide **twice, independently**, compare the two passes, merge them into one card, check the card against the page, and hand back what a person has to decide.

## What you need

- The guide PDF (a local path).
- An **output folder outside any git repository** (provider rates are confidential; never write them into this plugin).
- Python 3.10+ with PyMuPDF. If `python -c "import pymupdf"` fails, make a virtual environment in the output folder and `pip install pymupdf`.
- This skill's files: `scripts/` (run them, don't rewrite them) and `reference/` (`schema.md`, and a complete made-up example: `example-guide.pdf` with its card `example-card.json`). Read `reference/schema.md` and the example before you start.

## Steps

### 1. Remove hidden text

```
python <skill>/scripts/strip_hidden.py GUIDE.pdf OUT/clean
```

Providers black out old prices with filled boxes and leave the numbers in the PDF's text layer underneath. A parser reading the text sees them as real prices. This script deletes every word that can't be seen on the rendered page and writes:
- `OUT/clean/guide.pdf`: the guide without hidden text, looking the same,
- `OUT/clean/guide-layout.txt`: its text laid out like the page (pages separated by form feeds),
- `OUT/clean/pages/page-NN.png`: each page as an image,
- `OUT/clean/hidden.json`: where text was removed (counts and boxes, not the values).

**From here on, use only the files in `OUT/clean/`.** Never read the original PDF's text again, and never put a number from under a black box in the card. Each blacked-out area becomes a heads-up (step 4).

### 2. Extract twice, independently

Run two passes, A and B, that each build a complete card from `OUT/clean/` alone, following `reference/schema.md`. They must not see each other's output or code: the comparison in step 3 only catches mistakes the two passes don't share.

- **With subagents** (Claude Code's Task tool, or your host's equivalent): give each pass its own subagent with the brief below. If you can choose models, use two different ones (for example Opus for A and Sonnet for B).
- **Without subagents:** do pass A, save it, then do pass B from scratch without reading pass A's file or code.
- **Headless runs** (`claude -p`, for example the one-time setup of many guides): the passes take 10–60 minutes, and headless Claude Code stops background subagents 10 minutes after the main agent goes quiet. Set `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` before starting, or run the passes in the foreground.

Brief for each pass (fill in the paths and the letter):

> Build a digital rate card from the pricing guide in `OUT/clean/` (use only `guide.pdf`, `guide-layout.txt` and `pages/`). Follow `<skill>/reference/schema.md` exactly; `<skill>/reference/example-guide.pdf` and `example-card.json` show a complete guide and its card. Write `OUT/pass-X.json`.
> - Write a Python parser; don't type numbers out yourself. Pass A: parse `guide-layout.txt`. Pass B: parse word positions from `guide.pdf` with PyMuPDF (`page.get_text("words")`), so the two passes don't share a method.
> - One `rates` row per printed price cell. Never compute, infer or copy a price. Blank, shaded or "N/A" cells get no row.
> - Discounts (SUBTRACT, CREDIT, LESS, brackets, minus) are negative amounts with `kind: "discount"`.
> - Tag every surcharge with `triggers` from the schema's code list (deductible lines also get `deductible`, odometer lines `odo_min`/`odo_max`).
> - Look at every rate page's image: count the cells in each table and compare with your rows; note shaded cells, footnotes, watermarks ("SAMPLE") and anything printed in a box next to a table.
> - Run `python <skill>/scripts/check_card.py OUT/pass-X.json OUT/clean/guide.pdf` and fix every error. Read each warning about unused printed numbers: a missed cell, or a number that isn't a price.
> - Put anything unclear in `questions`. Never guess.
> - Finish with: counts per table, how you checked, and anything you couldn't extract.

### 3. Compare the passes

```
python <skill>/scripts/check_card.py OUT/pass-a.json OUT/clean/guide.pdf
python <skill>/scripts/check_card.py OUT/pass-b.json OUT/clean/guide.pdf
python <skill>/scripts/diff_cards.py OUT/pass-a.json OUT/pass-b.json --out OUT/diff.json
```

`diff_cards.py` matches rate cells on what's printed (page, coverage, term, odometer band, class, fuel, deductible), so the two passes' different names don't matter. It lists cells that agree, cells that differ, and cells in one pass only. Class rules, surcharges and exclusions are compared loosely: read both passes yourself.

### 4. Merge into one card

Write `OUT/card.json`: the schema's fields plus `card`, `resolved` and the three review lists.

1. **Pick a base pass** (the more complete, more consistently labelled one) and keep its ids and row splits. Bring in anything the other pass has that the base lacks, renamed to the base's ids, after checking it on the page.
2. **Settle every difference against the page image**, not by majority: cells that differ, cells in one pass only, class chart rows that differ. Record each in `resolved` (group identical cases into one entry with a count).
3. **Read the agreed parts too.** Both passes can make the same mistake: in testing, both read a "$200 DEDUCTIBLE SUBTRACT" as a charge. Check every surcharge's sign, scope and `triggers` (the codes that make it apply, `reference/schema.md`), every class note, and the deductible on each table against the page. A wrong or missing trigger means a surcharge is silently left off or wrongly added.
4. **Count cells per table against the page grid.** In testing, a pass skipped hundreds of cells while reporting that its checks passed.
5. **Fill `eligibility` and `model_year_rule`** on every program from the printed age and mileage lines (reference/schema.md), and check them against the page.
6. **Sort everything still open into exactly one list** (definitions in `reference/schema.md`): `reading_differences` (the passes read the page differently and the image doesn't settle it), `encoding_decisions` (the page is clear but can be applied two ways; say what the card does today), `heads_ups` (needs a different or corrected guide, or the provider's confirmation; include every blacked-out area from `hidden.json`, with the table and rows it covers). Merge the passes' `questions` into these; drop anything that isn't a real issue.
7. Don't decide anything that's really a question for the provider: list it.

### 5. Check the card

```
python <skill>/scripts/check_card.py OUT/card.json OUT/clean/guide.pdf
python <skill>/scripts/diff_cards.py OUT/pass-a.json OUT/card.json
python <skill>/scripts/diff_cards.py OUT/pass-b.json OUT/card.json
```

The card must have no errors. Every cell the card has that neither pass had, or that both had and the card dropped, must be in `resolved`.

### 6. Report

Short, for the admin:
- Counts (rates, class rules, surcharges, exclusions) and the blacked-out areas removed.
- How the passes compared (agree / differ / one pass only) and how many differences the merge settled.
- The three lists, one line each.
- Status: **ready** (no reading differences, no encoding decision that blocks common prices, no heads-up that makes the prices untrustworthy), **needs decisions**, or **needs a new guide** (SAMPLE, effective date pending, wrong region, missing pages).

### 7. Upload the card

Only when the admin says to (a card that **needs a new guide** or has open decisions prices wrongly for dealers). The card is several MB, too big for a tool argument, so it goes through a one-time link:

1. Find the product with `catalog_find_products`. If the guide is one plan's own pricing guide (`catalog_get_documents` shows it under a plan), note the plan id.
2. Call `catalog_rate_card_upload_link` with `productId` (and `planId` for a plan's guide).
3. Send the file: `curl -sS -X PUT --data-binary @OUT/card.json -H "Content-Type: application/json" "<link>"`.
4. It answers with JSON. `ok: false` lists the problems (for example a program without `eligibility`): fix the card, run `check_card.py` again, and resend to the same link. `ok: true` says what was stored; a card with the same `guide` key replaces the product's earlier one.

Dealers who can open the product's pricing guide on DealerMarkets can then price it in the chat. The card file stays in the output folder; never copy it anywhere else.
