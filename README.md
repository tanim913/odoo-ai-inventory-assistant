# AI Inventory Assistant for Odoo 19

Ask a product a question in plain English, get the answer from your own
database, and see the number land in a real Odoo field. Works with open-source
models (Groq, OpenRouter, a local Ollama) or any other OpenAI-compatible API,
and runs fully offline without one.

I built this module for an AI-integration workshop in my Odoo 19 developer
course at NTech Academy, and presented it live to show students how to connect
an LLM to Odoo without handing the model your business data. The presenter
scripts (English and Bangla), user guide and demo-data notes are in
[`ntech_ai_inventory_assistant/doc/`](ntech_ai_inventory_assistant/doc/).

```
You: "Should I reorder this chair?"
Odoo: 75 days of stock left — no action needed.
       (forecast 30 units ÷ 0.4 units sold per day)
```

## Why this module exists

It is a teaching module. In roughly 700 lines of
Python and JavaScript it touches almost everything a junior Odoo developer has
to know:

| Odoo concept | Where to look |
| --- | --- |
| Model inheritance (`_inherit`) | `models/product_template.py` |
| A new model + ACL + record rules | `models/ntech_ai_message.py`, `security/` |
| `AbstractModel` used as a service | `models/ntech_ai_assistant.py` |
| ORM aggregation (`_read_group`) | `_tool_sales_volume`, `_tool_warehouse_breakdown` |
| Stock API (`qty_available`, `virtual_available`, quants, orderpoints) | the tools |
| `ir.config_parameter` + `res.config.settings` | `models/res_config_settings.py` |
| JSON-RPC controller with access checks | `controllers/main.py` |
| OWL field widget + SCSS | `static/src/js`, `static/src/xml`, `static/src/scss` |
| Escaping / XSS safety with `markupsafe` | `NtechAiAssistant.render()` |
| Unit tests and a browser tour | `tests/`, `static/tests/tours/` |

## How the assistant works

Three steps, always the same:

1. **Route** — the question (and *only* the question) is sent to an LLM, which
   either picks one of six tools or, for small talk, answers in words. With no
   API key, a keyword router picks the tool instead, so the demo also works
   offline.
2. **Run** — the chosen tool queries the database with the normal ORM. Access
   rights apply: the assistant never calls `sudo()` to read business data.
3. **Render** — the numbers become an HTML answer card, the key figure is
   written to `ntech_ai_value` on the product, and the exchange is logged in
   `ntech.ai.message`. With an API key, one extra call lets the model phrase
   the sentence from those figures (toggle: *Let the model phrase the answer*).
   A small-talk reply computes no figure and leaves the fields untouched.

The model never sees your data. It only sees the question and the list of tool
names, so it cannot invent a stock level.

## The six tools

| Tool | Question that triggers it | Field value returned |
| --- | --- | --- |
| `stock_on_hand` | "how many do we have?" | units on hand |
| `stock_forecast` | "what is the forecast?" | forecasted units |
| `sales_volume` | "how much did we sell in 60 days?" | units sold |
| `inventory_value` | "what is my stock worth?" | stock value |
| `reorder_advice` | "should I reorder?" | days of stock left |
| `warehouse_breakdown` | "where is it stored?" | units per location |

## Install

Requirements: Odoo 19 (Community is enough) with the Inventory and Sales apps,
and the Python package `requests`.

```bash
git clone https://github.com/tanim913/odoo-ai-inventory-assistant.git
cd odoo-ai-inventory-assistant
# add this folder to addons_path in your Odoo config file, then:
export ODOO_BIN=/path/to/odoo/odoo-bin ODOO_CONF=/path/to/odoo.conf
./run_masterclass.sh install     # creates the ntech_mclass_19 database
./run_masterclass.sh start       # open Odoo, log in, go to Inventory → Products
```

Or install it like any other addon: Apps → search for "AI Inventory Assistant".

The install hook loads four demo products (NT-100 … NT-400) with stock,
a reordering rule and three confirmed sale orders, so every question returns a
real number immediately.

## Turning the real LLM on

Settings → **AI Assistant** → Settings:

* Provider: *OpenAI compatible API*
* API key: your key
* Base URL and Model: any OpenAI-compatible endpoint whose model supports
  tool calling, for example:

| Where the model runs | Base URL | Model (example) |
| --- | --- | --- |
| Groq (hosted open models) | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` |
| OpenRouter (hosted open models) | `https://openrouter.ai/api/v1` | `meta-llama/llama-3.3-70b-instruct` |
| Your own machine (Ollama) | `http://localhost:11434/v1` | `llama3.1` (any key text) |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |

Press **Test connection**. If anything fails — no key, no internet, quota
exhausted — the assistant silently falls back to the offline router, so a live
demo can never break.

## Tests

```bash
./run_masterclass.sh test        # needs Chrome or Chromium for the tour
```

Fourteen unit tests plus one browser tour (`ntech_ai_chat_tour`), covering the
router, every tool, HTML escaping, and what a user without inventory or sales
access is allowed to see.

## License

[LGPL-3](LICENSE).
