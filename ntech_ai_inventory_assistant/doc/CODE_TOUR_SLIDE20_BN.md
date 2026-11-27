# Slide 20 — Code Tour Script (Banglish)

**কখন:** স্লাইড ২০ শেষ করার পরে, স্ক্রিন শেয়ার করে
**সময়:** ৬ মিনিট (তাড়া থাকলে ৩ মিনিটের ছোট ভার্সন সবার নিচে)
**Root:** `ntech_ai_inventory_assistant/`

> স্লাইডের চারটা বাক্স = কোডের চারটা জায়গা। এক বাক্স, এক ফাইল, এক লাইন — এই ছন্দে যান।
> এডিটরে লাইনে যেতে: VS Code / PyCharm → `Ctrl+G`, তারপর নম্বর।
> স্ক্রিপ্টের মতোই — **বোল্ড লাইনগুলো বললেই মেসেজটা পৌঁছে যাবে**, বাকিটা আপনার ভাষায়।

---

## শুরুর লাইন · [0:20]

স্লাইডে চারটা বাক্স দেখলেন। এখন কোডটা খুলি — **দেখবেন, চারটা বাক্সের পেছনে চারটা জায়গা, আর প্রতিটাই
সাধারণ Odoo কোড। জাদু নেই কোথাও।**

আমি ফাইলগুলো একটা একটা করে খুলব, আপনারা শুধু খেয়াল করবেন কোন বাক্সটা এখন দেখাচ্ছি।

> কেন: শুরুতেই ম্যাপটা দিয়ে দিলে দর্শক কোডে হারায় না।

---

## Box 1 — "You ask in plain words" · [1:10]

**খুলুন:** `views/product_template_views.xml` → **লাইন ৩২**

```xml
<field name="ntech_ai_answer" widget="ntech_ai_chat" nolabel="1"/>
```

এই এক লাইন। **একটা সাধারণ Html field, কিন্তু `widget` নামটা বদলে দেওয়ায় Odoo ওখানে আমাদের নিজের
চ্যাট বক্স বসিয়ে দিয়েছে। Odoo-র form engine-এ এক লাইন, আর পুরো UI-টা আমাদের হাতে।**

**খুলুন:** `static/src/js/ntech_ai_chat_field.js` → **লাইন ৮৫–১৩১** (`send()`)

লাইন ১০১-এ দেখুন — `rpc("/ntech_ai/ask", ...)`। ব্রাউজার থেকে সার্ভারে যাচ্ছে শুধু দুইটা জিনিস:
প্রোডাক্টের id আর প্রশ্নের টেক্সট।

আর নিচে লাইন **১৪৫** — এক লাইনে widget-টা Odoo-র registry-তে রেজিস্টার করা।
**এটাই Odoo 19-এর front-end framework, নাম OWL। React জানলে এক দিনেই ধরে ফেলবেন।**

**খুলুন:** `controllers/main.py` → **লাইন ২৫**

```python
product.check_access('read')
```

**এই লাইনটা সবার আগে চলে — AI-এর কিছু হওয়ার আগেই। Odoo যাচাই করে নিচ্ছে, এই ইউজারের এই প্রোডাক্ট
দেখার অনুমতি আছে কিনা। না থাকলে গল্প এখানেই শেষ, AI পর্যন্ত পৌঁছায়ই না।**

> কেন: security-টা গল্পের শুরুতেই দেখালে পরে আলাদা করে defend করতে হয় না।

---

## Box 2 — "The AI understands" · [1:40]

**খুলুন:** `models/ntech_ai_assistant.py` → **লাইন ৪৫–৯৭** (`_get_tools()`)

ছয়টা entry। প্রতিটার একটা নাম, একটা description, আর কিছু keyword।
**এই ছয়টাই AI-এর পুরো পৃথিবী। এর বাইরে ও কিছু চাইতেই পারে না — চাইলেও আমরা সেটা ফেলে দিই।**

**খুলুন:** একই ফাইল → **লাইন ১৭২–১৮৬** (payload)

এই জায়গাটা একটু থেমে দেখান। **`messages`-এ শুধু ইউজারের বাক্য, আর `tools`-এ ছয়টা নাম।
স্টকের সংখ্যা নেই, কাস্টমারের নাম নেই, দাম নেই। স্লাইডে যে বলেছিলাম "AI আপনার ডেটা দেখে না" —
প্রমাণটা এই কয়েকটা লাইন। কথা না, কোড।**

**খুলুন:** একই ফাইল → **লাইন ১০৯–১২৭** (`route()`)

```python
if settings['provider'] == 'openai' and settings['api_key']:
    try:
        tool, args, reply = self._route_with_llm(question, settings)
        ...
    except Exception as err:  # network, quota, bad key... never break the demo
        _logger.warning('NTech AI: LLM routing failed (%s), falling back offline', err)
tool, args = self._route_with_keywords(question)
```

`try/except`-টা দেখান। **AI সার্ভিস ডাউন, key শেষ, ইন্টারনেট নেই — যা-ই হোক, ERP থামে না।
নিচের keyword router কাজটা চালিয়ে নেয়। Production-এ AI বসানোর সময় এই একটা সিদ্ধান্তই
"demo" আর "product"-এর পার্থক্য গড়ে দেয়।**

**খুলুন:** একই ফাইল → **লাইন ২৪৮–২৬৫** (`_route_with_keywords()`)

ছয়টা tool-এর keyword মিলিয়ে স্কোর, সবচেয়ে বেশি স্কোর যার — সেটাই।
**২০ লাইনের সাধারণ Python। AI না থাকলেও module-টা চলে। এটা আমি ইচ্ছে করে রেখেছি,
কারণ ক্লায়েন্টের ইন্টারনেট বা বাজেট — কোনোটার উপরেই ভরসা করা যায় না।**

> কেন: এই দুইটা জায়গা (payload + fallback) দেখালে "AI মানেই ঝুঁকি" ধারণাটা ভেঙে যায়।

---

## Box 3 — "Odoo does the maths" · [1:40]

**খুলুন:** `models/ntech_ai_assistant.py` → **লাইন ২৭৪**

```python
handler = getattr(self, '_tool_%s' % tool, None)
```

**AI বলল `stock_on_hand`, Python খুঁজে নিল `_tool_stock_on_hand` method। ব্যস — পুরো "AI integration"
এই এক লাইন। বাকি সব সাধারণ Odoo কোড, যা আপনি প্রতিদিন লেখেন।**

**খুলুন:** একই ফাইল → **লাইন ২৮৫–২৯৮** (`_tool_stock_on_hand()`)

```python
variants = product.product_variant_ids
quantity = sum(variants.mapped('qty_available'))
```

দুই লাইনের হিসাব। **`qty_available` Odoo-র নিজের computed field — মানে Inventory-তে একটা ডেলিভারি
ভ্যালিডেট করলেই সংখ্যাটা বদলে যাবে, আমাদের কিছু করতে হবে না। এটাই ERP-র ভেতরে কাজ করার সুবিধা:
ডেটা আগে থেকেই জীবন্ত।**

**খুলুন:** একই ফাইল → **লাইন ৩৩০** (`_tool_sales_volume()`)

```python
groups = self.env['sale.order.line']._read_group(
    domain, [], ['product_uom_qty:sum', 'price_subtotal:sum'])
```

স্লাইড ১০-এ `read_group()`-এর কথা বলেছিলাম — এইখানে সেটার আসল ব্যবহার।
**"গত ৯০ দিনে কত বিক্রি হয়েছে" — একটা query, যোগটা PostgreSQL করছে, Python-এ একটাও loop নেই।
১০টা sale order হোক বা ১০ লাখ, সময় প্রায় একই। এই একটা অভ্যাস আপনাকে জুনিয়র থেকে আলাদা করে দেবে।**

**খুলুন:** একই ফাইল → **লাইন ৩৭১–৪০৮** (`_tool_reorder_advice()`)

forecast, দৈনিক গড় বিক্রি, কয়দিনের স্টক বাকি, reordering rule আছে কিনা —
**এটাই আসল business logic, আর এটা একজন ডেভেলপারের লেখা। AI শুধু ঠিক করেছে যে এই method-টা চালাতে হবে।
হিসাবের এক পয়সাও AI করেনি।**

**খুলুন:** একই ফাইল → **লাইন ৪২৯–৪৪০** (`_no_access_result()`)

**যার Inventory দেখার অনুমতি নেই, সে চ্যাটবট দিয়েও সংখ্যাটা বের করতে পারবে না — বট ভদ্রভাবে বলে দেয়
"আপনার অনুমতি নেই"। AI দিয়ে permission ফাঁকি দেওয়ার রাস্তা এখানে নেই।**

> কেন: এই বাক্সটাই সবচেয়ে বেশি "developer value" বিক্রি করে — ORM + business logic।

---

## Box 4 — "You get the answer" · [1:20]

**খুলুন:** `models/ntech_ai_assistant.py` → **লাইন ৪৭৫–৫০৯** (`ask()`)

এটা দিয়েই শুরু করুন — **স্লাইডের চারটা বাক্স এই একটা method-এ পরপর সাজানো:
`route()`, তারপর `run_tool()`, তারপর `narrate()`, তারপর `render()`। পুরো গল্পটা এক স্ক্রিনে।**

**খুলুন:** একই ফাইল → **লাইন ২১৭–২৪৬** (`narrate()`)

**এখানে দ্বিতীয়বার AI-কে ডাকা হয় — কিন্তু এবার শুধু হিসাব করা সংখ্যাগুলো পাঠিয়ে বলা হয়,
"এটাকে সুন্দর একটা বাক্যে লিখে দাও"। সংখ্যা Odoo-র, ভাষাটা AI-এর। উল্টোটা কখনো না।**

**খুলুন:** একই ফাইল → **লাইন ৪৪৩–৪৬১** (`render()`)

```python
html += Markup('<p class="ntech_ai_answer_headline">%s</p>') % escape(result.get('headline') or '')
```

প্রতিটা value `escape()` করা। **প্রোডাক্টের নামে কেউ `<script>` লিখে রাখলে সেটা কোড হয়ে চলবে না,
নিরীহ টেক্সট হয়ে দেখাবে। এটার নাম XSS protection, আর এটার জন্য আলাদা টেস্টও লেখা আছে।**

**খুলুন:** `models/product_template.py` → **লাইন ৫৭** (`ntech.ai.message.create(...)`)

**প্রতিটা প্রশ্ন একটা সাধারণ Odoo রেকর্ড। মানে list view, search, filter, group by — সব ফ্রি পেয়ে গেলাম।
কিছু বানাতে হয়নি, শুধু model-টা লিখেছি।**

**খুলুন:** একই ফাইল → **লাইন ৭৯–১০৩** (`_ntech_ai_store_answer()`)

এখানে `write()` দিয়ে সংখ্যাটা প্রোডাক্টের field-এ বসছে।
**এই লাইনটাই ChatGPT আর ERP-র পার্থক্য। ChatGPT উত্তর দিয়ে ভুলে যায়। এখানে উত্তরটা data হয়ে ERP-তে
থেকে যায় — ওই field দিয়ে আপনি filter করতে পারবেন, রিপোর্টে বসাতে পারবেন, automated rule চালাতে পারবেন।**

> কেন: শেষ বাক্যটাই পুরো ডেমোর punchline — এখানে জোর দিন।

---

## শেষের লাইন · [0:30]

চারটা বাক্স, চারটা জায়গা — একটাও AI-specific কোড না, একটা HTTP request ছাড়া।
**বাকি সব Odoo-র সাধারণ স্কিল: field, widget, controller, ORM, security, test।
মানে আজ যেটা শিখলেন, সেটা আপনার প্রত্যেকটা প্রজেক্টে কাজে লাগবে — AI থাকুক বা না থাকুক।**

আর যারা হাত মেলাতে চান — সপ্তম প্রশ্নটা যোগ করুন। কোথায় করবেন, দেখাই:

**`models/ntech_ai_assistant.py` লাইন ৪৫–৯৭** — `_get_tools()`-এ একটা নতুন entry (নাম, description, keyword)
**`models/ntech_ai_assistant.py` লাইন ২৮৫-এর পাশে** — `_tool_<নাম>()` নামে একটা method, যেটা একটা dict রিটার্ন করে

**ব্যস। রাউটিং, চ্যাট UI, লগ, field আপডেট — কিছু ছুঁতে হবে না, সব এমনিতেই কাজ করবে।
এটাই ভালো architecture-এর মানে: নতুন feature যোগ করতে পুরনো কোড বদলাতে হয় না।**

---

## যদি মাত্র ৩ মিনিট থাকে

চারটা জায়গা, প্রতিটায় ৪৫ সেকেন্ড। আর কিছু খুলবেন না:

**১.** `views/product_template_views.xml` **লাইন ৩২** — "এক লাইনে চ্যাট বক্স।"
**২.** `models/ntech_ai_assistant.py` **লাইন ১৭২–১৮৬** — "AI-এর কাছে শুধু এইটুকু যায়। ডেটা যায় না।"
**৩.** `models/ntech_ai_assistant.py` **লাইন ৩৩০** — "সংখ্যাটা এখান থেকে আসে। PostgreSQL হিসাব করে।"
**৪.** `models/product_template.py` **লাইন ৭৯–১০৩** — "আর এখানে সংখ্যাটা field-এ সেভ হয়। এটাই ERP, চ্যাট না।"

---

## সেশনের আগে একবার মিলিয়ে নিন

কোড বদলে থাকলে লাইন নম্বর বদলে যাবে:

```bash
cd ntech_ai_inventory_assistant
grep -n "def route\|def run_tool\|def render\|def ask\|def narrate\|_read_group" models/ntech_ai_assistant.py
grep -n "def action_ntech_ai_ask\|def _ntech_ai_store_answer" models/product_template.py
grep -n "check_access" controllers/main.py
```
