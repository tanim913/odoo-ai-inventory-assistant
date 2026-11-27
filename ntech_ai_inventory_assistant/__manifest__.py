{
    'name': 'NTech Masterclass: AI Inventory Assistant',
    'version': '19.0.1.0.0',
    'summary': 'Ask inventory questions in plain English on a product; the answer and the computed number land in Odoo fields.',
    'description': """
NTech Masterclass: AI Inventory Assistant
=========================================

A teaching module for Odoo 19 Community.

What it does
------------
On every product form there is an **AI Assistant** tab with a small chat box.
Type a question in plain English ("how many do we have?", "what did we sell
last month?", "should I reorder?") and the module:

1. Sends the question to an LLM (OpenAI-compatible API) which only chooses
   *which* Odoo tool to run - it never sees your database.
2. Runs that tool with the normal Odoo ORM (stock.quant, stock.move,
   sale.order.line, stock.warehouse.orderpoint...).
3. Writes the resulting number into the product fields
   ``ntech_ai_value`` / ``ntech_ai_value_label`` and the readable answer into
   ``ntech_ai_answer``.
4. Logs the whole exchange in the ``ntech.ai.message`` model, so the class can
   inspect it in a normal list view.

No API key? The module runs in **Offline** mode: the same tools are picked by
a small keyword router, so the demo always works without internet.

Teaching points covered
-----------------------
model inheritance, computed & stored fields, ORM aggregation (read_group),
an AbstractModel used as a service, ir.config_parameter + res.config.settings,
a JSON-RPC controller, an OWL field widget, SCSS assets, security (ACL +
record rules), demo data and unit tests.
""",
    'author': 'K. M. Azizullah Tanim',
    'website': 'https://github.com/tanim913/odoo-ai-inventory-assistant',
    'category': 'Inventory/Inventory',
    'license': 'LGPL-3',
    'depends': ['stock', 'sale_management'],
    'external_dependencies': {'python': ['requests']},
    'data': [
        'security/ir.model.access.csv',
        'security/ntech_ai_security.xml',
        'data/ntech_ai_config_data.xml',
        'views/ntech_ai_message_views.xml',
        'views/product_template_views.xml',
        'views/res_config_settings_views.xml',
        'views/ntech_ai_menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'ntech_ai_inventory_assistant/static/src/scss/ntech_ai_chat.scss',
            'ntech_ai_inventory_assistant/static/src/js/ntech_ai_chat_field.js',
            'ntech_ai_inventory_assistant/static/src/xml/ntech_ai_chat_field.xml',
        ],
        'web.assets_tests': [
            'ntech_ai_inventory_assistant/static/tests/tours/ntech_ai_chat_tour.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
    'auto_install': False,
}
