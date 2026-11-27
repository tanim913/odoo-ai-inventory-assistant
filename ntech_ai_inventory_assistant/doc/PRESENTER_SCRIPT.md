# Presenter Script — 12 minute live demo

A minute-by-minute plan for showing the module to people who do not know Odoo.

## 0:00 — The hook (1 min)

Open the product **NTech Office Chair**, AI Assistant tab, type:

> should I reorder this chair?

Read the answer out loud. Then scroll up and show the **AI Value** field now
holding `75.00` with the meaning *Days of stock left*.

Say: *"The chat did not just print a sentence. It wrote a number into a real
Odoo field. Anything Odoo can do with a field — filter, group, report, trigger
an automated action — now works on an answer produced from plain English."*

## 2:00 — What just happened (2 min)

Draw or show the three boxes: **Route → Run → Render**.

* The model receives the question and a list of six tool names. Nothing else.
  No product, no quantity, no price.
* Odoo runs the chosen tool with the ORM, under the current user's access
  rights.
* Odoo renders the numbers. The model never produces a figure, so it cannot
  hallucinate a stock level.

## 4:00 — Show the code (4 min)

1. `models/ntech_ai_assistant.py` — `_get_tools()`: the whole vocabulary of the
   bot is one dictionary. Adding a tool = adding one entry and one method.
2. `_tool_stock_on_hand()` — five lines of ORM.
3. `_tool_sales_volume()` — `_read_group`, aggregation done by PostgreSQL.
4. `render()` — `markupsafe` escaping; explain why concatenating raw HTML with
   product names is an XSS bug.

## 8:00 — Offline vs LLM (2 min)

Switch the provider in Settings and ask the same question with sloppy phrasing:

> are we gonna run out of these before month end?

Offline router: picks the reorder tool only if a keyword matches.
LLM router: understands it. Same tool, same number, better understanding.

## 10:00 — Governance (2 min)

Open **AI Assistant → Question Log**, group by Tool.

Say: *"Every AI interaction is a normal Odoo record: who asked, what was asked,
which query ran, what came out, how long it took. That is what makes this
usable in a company, not a toy."*

Close on the security slide: no `sudo()` on business data, ACL + record rules,
API key in `ir.config_parameter`, and a fallback that keeps the ERP working
when the AI provider is down.

## Backup plan

If the internet dies during the session, nothing to do: the assistant is
already designed to fall back to the offline router. Say it out loud, it is a
feature.
