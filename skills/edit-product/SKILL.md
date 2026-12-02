---
name: edit-product
description: Change an existing DealerMarkets product - its details, plans, page, documents or pricing guide - and then redo what the change affects (page blocks, search facts, digital rate card). Use when an App Admin asks to update, fix, change, add a plan or document to, replace a brochure or pricing guide on, or refresh an existing product.
---

# Editing a product

Make the change the admin asked for, then work out what else it affects and offer to redo it. This skill is the checklist: for follow-ups that have their own skill, follow that skill.

## 1. Find the product and read it

1. `catalog_find_products` to get its ID. If several match, ask which.
2. `catalog_get_product` for its details and plans, or `catalog_get_page` for its page. These show the review card.

## 2. Make the change

| The admin wants to change | Use |
| --- | --- |
| Name, fields, eligibility, states, plans, pricing options, surcharges | `catalog_update_product` |
| One or more page blocks | The **write-product-page** skill |
| A document: add, replace, remove, or change its visibility | The document tools, as the server instructions describe for this host |
| The pricing guide | `catalog_document_upload_link` with `pricingGuide: true` (and `planId` for a plan's own guide). It replaces the current one |

**Live products are edited in place:** the change is on the marketplace at once. Confirm with the admin before deleting plans, pricing rows or page blocks on a live product. The connector asks for confirmation before removing blocks on a live product; show the admin the list it returns.

## 3. Redo what the change affects

Check each row that applies and **offer** each follow-up to the admin before running it; they take time.

| What changed | Then |
| --- | --- |
| A document was added, replaced or removed, or its visibility changed | Re-extract the search facts: the **extract-product-facts** skill (it re-reads every document) |
| A plan was added, renamed or removed | Re-extract the facts (their plan tags use plan names), and update the plan blocks on the page: **write-product-page** |
| Eligibility, states, exclusions or coverage details changed | Update the page blocks that show them: **write-product-page** |
| The pricing guide was added or replaced | Rebuild the digital rate card, if the product is priced by vehicle class: the **create-digital-rate-card** skill (Claude Code or Codex only; elsewhere, tell the admin it's still to do and where to run it) |
| Only plan pricing options changed (term-priced products such as GAP) | Nothing else: the AI reads them from the product as dealers see them |

`catalog_get_documents` reports whether the product's facts are current or out of date, and why. Use it when you're not sure.

## 4. Report

Tell the admin what changed, what you redid, and anything still to do (facts not re-extracted, a rate card to rebuild in Claude Code or Codex).
