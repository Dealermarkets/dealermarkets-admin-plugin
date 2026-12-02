---
name: write-product-page
description: Write, regenerate or edit a DealerMarkets product's dynamic page (its page blocks and Overview photo) from the product's documents and data. Use when an App Admin asks to write, rewrite, regenerate, shorten or fix a product page or one of its blocks, and as a step of creating or editing a product.
---

# Writing a product page

A product's dynamic page is a set of blocks (Overview, eligibility, plans, resources and so on) that dealers and logged-out visitors read on DealerMarkets. You write them from the product's documents and data.

## Sources and guide

- **The block guide** says what each block is for and how to write it. It comes from the connector, because it belongs with the block format: `catalog_get_schema` (`pageBlocks`) or `catalog_get_page` (`guide`). Read it before writing, every time.
- **The facts** come from the product's documents and its data (`catalog_get_page` returns the product's plans, eligibility, exclusions, excluded vehicles and states). If the documents aren't in this chat, read the stored ones with `catalog_get_documents`. Ask the admin to attach them only if you can't read them.

## Rules

1. **Never write pricing.** No dealer cost, rates, premiums or markups, on any block. Pages of public products can be read logged out.
2. **Only what the sources say.** Leave a block out rather than guess.
3. **Write it as the product's own copy.** State facts directly ("Available in all states except Florida and New York"), never "the brochure says" or anything about the documents or the extraction.
4. **Specific beats general.** Numbers, limits, named lenders and states. No marketing filler.

## Writing a whole page

1. `catalog_get_page` (an existing product) or the `pageBlocks` guide from `catalog_get_schema` (a new one).
2. Write the blocks with `catalog_set_page_blocks`, a few per call: the connector limits how many blocks one call takes, so a full page is two or three calls. To regenerate a whole page, pass `replaceAll: true` on the first call only.
3. Set the **Overview photo**, as the connector's server instructions describe for this host: a real photo of the product or a vehicle, never a logo, text, a table or a chart.
4. Check the page in the review card's Page tab and fix any page issues it lists.

## Changing part of a page

- To regenerate a block, re-read the sources and the guide, then write it again with `catalog_set_page_blocks`, following the admin's steer ("shorter", "lead with the deductible").
- For a small fix inside a block, use `catalog_update_page_blocks`.
- To take blocks off, use `catalog_remove_page_blocks`.
- **On a live product**, changes are on the marketplace at once. Confirm before regenerating or removing blocks. When the connector returns the list of blocks a call would remove, show it to the admin and only resend with `confirmRemoval: true` if they agree.
