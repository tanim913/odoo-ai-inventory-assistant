# Demo dataset

Loaded automatically at install, and re-loadable from
**AI Assistant → Configuration → Load Demo Data** (safe to run twice).

## Products

| Code | Product | On hand | Cost | Sale price | Note |
| --- | --- | --- | --- | --- | --- |
| NT-100 | NTech Ceramic Mug | 240 | 3.20 | 9.90 | high volume, cheap |
| NT-200 | NTech Bluetooth Speaker | 35 | 34.00 | 79.00 | medium |
| NT-300 | NTech Office Chair | 8 | 120.00 | 249.00 | low stock + reordering rule (min 10 / max 40) |
| NT-400 | NTech USB-C Cable 2m | 900 | 1.80 | 6.50 | large quantity, small value |

## Sales

Customer **NTech Demo Customer**, three confirmed orders dated 3, 12 and 25
days ago, with growing quantities. This gives the *units sold* and
*days of stock left* tools something to compute.

## Expected answers (offline mode, right after install)

| Product | Question | Answer |
| --- | --- | --- |
| NT-300 | how many in stock? | 8 Units |
| NT-300 | what is my stock worth? | 960.00 |
| NT-300 | should I reorder? | days of stock left, flagged against the min quantity of 10 |
| NT-100 | how many did we sell in 30 days? | units from the demo orders |
| NT-400 | where is it stored? | WH/Stock |

Numbers move as soon as you validate a delivery or add a new order — which is
exactly what makes a good demo: ask, change something in Inventory, ask again.
