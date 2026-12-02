# DealerMarkets Admin plugin

For DealerMarkets App Admins only, not for dealers. It isn't listed in Claude's or ChatGPT's plugin directory. The dealer plugin is a separate plugin.

- **Connector:** the DealerMarkets admin connector (`/admin/mcp`), App Admin sign-in only. It creates and updates products and their pages.
- **Skills:** two entry points for admins, and three skills they hand off to (each also works on its own).

## Skills

| Skill | What it does | Runs in |
| --- | --- | --- |
| `create-product` | **Entry point.** A new product end to end: Draft and plans, page, documents, publish, then facts and the digital rate card | Claude, ChatGPT, Claude Code, Codex (the rate card step needs Claude Code or Codex) |
| `edit-product` | **Entry point.** Changes an existing product, then redoes what the change affects (page blocks, facts, rate card) | Same |
| `write-product-page` | Writes or regenerates a product's dynamic page from its documents | Claude, ChatGPT, Claude Code, Codex |
| `extract-product-facts` | Extracts a product's search facts from its stored documents and saves them | Claude, ChatGPT, Claude Code, Codex |
| `create-digital-rate-card` | Turns a pricing guide PDF into a digital rate card, the structured data prices are computed from | Claude Code or Codex, with Python and PyMuPDF |

The entry skills are short checklists. They don't repeat the other skills' rules: at each step they tell the AI to follow the next skill by name. Each specialist skill is the one place its guidance lives, so a change to how facts are extracted, for example, is made once.

**Where guidance lives:**

- **The connector** enforces the hard rules in code (it refuses a save that breaks them: a fact's quote not on the cited page, a card in the wrong format, a required field missing; it decides itself which facts are public) and keeps a short minimum in its server instructions and tool descriptions: how each host uploads files, copy that reads as the product's own, the per-block page guide (`catalog_get_schema`'s `pageBlocks`, `catalog_get_page`'s `guide`), and reminders after publishing or changing documents that the facts are out of date. The same reminder for a missing or out-of-date rate card is still to build.
- **The skills** hold how to do each job well: the order of steps, what to read, how to check the result.

**What each skill needs from the connector:**

| Skill | Connector tools | Where they are (2026-12-02) |
| --- | --- | --- |
| `create-product`, `edit-product`, `write-product-page` | `catalog_*` product, page and document tools | Production |
| `extract-product-facts` | `catalog_get_documents` with `text`, `catalog_set_product_facts`, `catalog_facts_upload_link` | MCP repo `staging` (Phase 2), not yet in production |
| `create-digital-rate-card` | `catalog_rate_card_upload_link` | MCP repo branch `pricing-poc` (Phase 3 proof of concept), not yet merged |

## Install

- **ChatGPT (desktop app):** Plugins › Add › Add a marketplace, enter `https://github.com/Dealermarkets/dealermarkets-marketplace` (leave Git ref and Sparse paths empty), then install DealerMarkets Admin and sign in with your App Admin login. To get a new version, quit ChatGPT and open it again.
- **Claude:** add this repo as a plugin (Customize › Plugins).
- **Claude Code:** `claude plugin install .` (or `claude --plugin-dir .`) from this folder.
- **ChatGPT archive upload (fallback):** `scripts/package-chatgpt.sh`, then upload `dist/dealermarkets-admin-<version>.zip` with Plugins › Add › Upload plugin archive.

## Releasing a version

Bump `version` in both `plugin.json` and `.claude-plugin/plugin.json` and push to `main`. ChatGPT picks it up when the app restarts. To test against another Worker, change the URL in `.mcp.json` and `mcp.json` on a branch, never on `main`.

`main` is what admins install, so merge a skill into `main` only once the connector tools it needs are in production (see the table above). Branches:

- `phase-2`: 0.3.0, `extract-product-facts` restored. Merge with the Phase 2 deploy.
- `phase-3-admin-skills` (this branch, off `phase-2`): 0.4.0, the full structure above. Merge once the rate card tools ship.

## Layout

| Path | What |
| --- | --- |
| `.claude-plugin/plugin.json`, `.mcp.json` | Claude manifest and connector |
| `plugin.json`, `mcp.json` | ChatGPT (Agent Plugins) manifest and connector, at the repo root where ChatGPT reads them |
| `skills/<name>/SKILL.md` | Skills, shared by Claude and ChatGPT |
| `skills/create-digital-rate-card/` | Also `scripts/` (remove hidden text, check a card, compare two passes) and `reference/` (card format and a made-up example guide and card) |
| `tests/make_example.py` | Rebuilds the made-up example guide and card and tests the rate card scripts on them |
| `scripts/package-chatgpt.sh` | Builds the ChatGPT upload ZIP into `dist/` |
