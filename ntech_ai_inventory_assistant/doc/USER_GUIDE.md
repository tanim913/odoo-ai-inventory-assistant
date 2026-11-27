# User Guide — AI Inventory Assistant

For people who have never used Odoo before. Follow it top to bottom and you
will have a working chatbot in about five minutes.

---

## 1. Open Odoo

1. Start the server (your trainer may have done this already):
   `./run_masterclass.sh start`
2. Open `http://localhost:8020` in the browser.
3. Log in with **admin / admin**.

## 2. Find the assistant

In the top-left menu, open **AI Assistant → Ask a Product**.
You see four demo products:

| Code | Product | On hand | Cost |
| --- | --- | --- | --- |
| NT-100 | NTech Ceramic Mug | 240 | 3.20 |
| NT-200 | NTech Bluetooth Speaker | 35 | 34.00 |
| NT-300 | NTech Office Chair | 8 | 120.00 |
| NT-400 | NTech USB-C Cable 2m | 900 | 1.80 |

Click any product, then open the **AI Assistant** tab on the product form.

## 3. Ask a question

Type a question and press **Enter** (or click **Ask**).
The grey chips under the thread are ready-made questions — click one if you do
not know what to ask.

Questions the assistant understands well:

| What you want to know | Type something like |
| --- | --- |
| Current stock | *How many units do we have in stock?* |
| Stock after pending moves | *What is the forecast with incoming and outgoing?* |
| Sales | *How many did we sell in the last 30 days?* |
| Money tied up in stock | *What is my stock worth?* |
| Purchasing decision | *Should I reorder this product?* |
| Storage | *Where is this product stored?* |

You can change the period: *"how many did we sell in the last **90** days?"*

Small talk works too. "hi", "who are you?", "thanks" or a question in your own
language get a normal written reply plus a few example questions - no figure is
computed and the AI Value field keeps its last real value.

With an API key configured, the answer sentence is written by the model from the
figures Odoo computed ("We sold 12 units in the last 90 days, generating
$2,988 in revenue."). Switch **Let the model phrase the answer** off in Settings
for the fastest possible reply; the computed sentence is then used.

## 4. Read the answer

Every answer card has the same four parts:

```
Stock on hand                <- which tool answered
8 Units                      <- the key figure
8.00 Units of NTech Office Chair are in stock right now.
On hand ................ 8.00     <- the detail rows
How it was computed: sum of qty_available (stock.quant)
```

Scroll up in the same tab: the fields **AI Value**, **AI Value Meaning** and
**Tool Used** now hold the same figure. That is the point of the demo — the
chat did not only print text, it wrote data into Odoo fields you can use in
filters, reports and automations.

## 5. See the history

* On the product form, the **AI Questions** button (top right) opens every
  question asked about that product.
* **AI Assistant → Question Log** lists all questions, and can be grouped by
  tool, product or user. Try *Group By → Tool* to see which question type your
  team asks the most.

## 6. Offline mode vs LLM mode

Look at the badge in the top right corner of the chat box.

* **Offline mode** — no API key configured. Questions are matched by keywords.
  Everything still works, it just understands simpler phrasing.
* **LLM: gpt-4o-mini** (green) — a real model reads your sentence and chooses
  the tool. Phrasing can be as free as *"do we risk running out before the end
  of the month?"*

To switch on the LLM: **AI Assistant → Configuration → Settings**, choose
*OpenAI compatible API*, paste the API key, then press **Test connection**.

## 7. Tips for a good demo

* Ask about **NT-300 (Office Chair)** — only 8 in stock with a reordering rule,
  so the reorder question gives a red, dramatic answer.
* Ask about **NT-400 (USB-C Cable)** — 900 units, the value question shows a
  big number.
* Ask something nonsense ("what is the weather?"). The assistant still answers
  with a stock figure: a good moment to explain that the model is only allowed
  to choose among six safe database queries, and can never invent numbers.

## 8. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| "Save the product first" | The product form is a new unsaved record | Save it, then ask |
| Every answer is 0 | No stock in the database | **Configuration → Load Demo Data** |
| Badge stays on *Offline mode* | Key missing or provider not switched | Settings → provider *OpenAI compatible API* + key |
| "You do not have access to Sales data" | The user lacks the Sales access right | Give the user a Sales role, or ask a stock question instead |
| Nothing happens on Enter | The browser cached the old assets | Hard refresh (Ctrl+Shift+R) |
