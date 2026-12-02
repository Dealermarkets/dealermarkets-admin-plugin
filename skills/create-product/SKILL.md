---
name: create-product
description: Add a new product to DealerMarkets end to end from its documents (brochure, contract, rate sheets, pricing guide) - create the Draft and its plans, write its page, store its documents, publish once the admin approves, then extract its search facts and, for products priced by vehicle class, build its digital rate card. Use when an App Admin asks to add, create, onboard, list or set up a product or a provider's new program.
---

# Creating a product

A new product goes through six steps. This skill is the checklist: for steps that have their own skill, follow that skill rather than doing the step from memory. Tell the admin which step you're on as you go.

Before you start, check it isn't already there: `catalog_find_products` with the name and Brand. If it exists, use the `edit-product` skill instead.

## 1. Create the Draft

1. Make sure you have the product's documents in this chat: at least the brochure or product summary, ideally the contract and rate sheets too. Ask for anything missing.
2. Call `catalog_get_schema` with the product type, and use its IDs, keys and option labels. Find the Brand (provider) there too; if it's ambiguous, ask.
3. Call `catalog_create_product` with the product's fields and plans. The connector's server instructions cover the details (plans in spreadsheets, percentages, states, included extras); follow them.
4. Values the server rejects come back under `rejected`: fix them with `catalog_update_product`, or tell the admin why they can't be set.

The Draft isn't visible to dealers.

## 2. Write the page

Follow the **write-product-page** skill, including the Overview photo.

## 3. Store the documents

Store every document the admin gave you on the product, one file at a time, as the server instructions describe for this host. In particular:

- The **pricing guide** goes up as the pricing guide (`catalog_document_upload_link` with `pricingGuide: true`). If a plan has its own pricing guide, pass that plan's `planId`.
- Ask the admin which documents are Consumer Facing and which are Dealer Only if it isn't obvious. Dealer Only documents never reach guests, and the facts from them stay dealer-only.

Facts are extracted from the stored documents (step 5), so this step has to be complete first.

## 4. Review and publish

Ask the admin to review the product in the review card (Details, Page, Plans) and publish it from the card. Only call `catalog_publish` yourself if the admin explicitly asks you to. A contract is required before publishing.

## 5. Extract the search facts

Once the product is published, follow the **extract-product-facts** skill for it.

## 6. Build the digital rate card (if it applies)

A product needs a digital rate card when its pricing guide prices by **vehicle class** (service contracts, bundles, tire and wheel with a class chart): a table of classes against terms, mileage bands and deductibles. Products priced only by term (GAP, key replacement, appearance) don't: dealers are priced from their plan pricing options.

- If it applies and this host can run Python and subagents (Claude Code, Codex), follow the **create-digital-rate-card** skill with the pricing guide.
- If this host can't (Claude or ChatGPT chat), don't attempt it. Tell the admin the card is still to do, and that they (or Airdev) can build it in Claude Code or Codex by asking to "create the digital rate card for <product name>" with the pricing guide.
- Until the card exists, the AI can't price this product.

## 7. Report

Finish with a short summary for the admin:

- The product, its status and its link
- Plans created, and anything the server rejected
- Page blocks written, and whether the Overview photo is set
- Documents stored, with their visibility
- Facts saved (public and dealer-only), or that extraction is still to do
- The rate card: saved, still to do (and where to run it), or not needed
