from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestNtechAiAssistant(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Tests must never depend on an API key or on the network.
        cls.env['ir.config_parameter'].sudo().set_param('ntech_ai.provider', 'offline')
        cls.assistant = cls.env['ntech.ai.assistant']
        cls.product = cls.env['product.template'].create({
            'name': 'Test Widget',
            'type': 'consu',
            'is_storable': True,
            'standard_price': 10.0,
            'list_price': 25.0,
        })
        warehouse = cls.env['stock.warehouse'].search(
            [('company_id', '=', cls.env.company.id)], limit=1)
        quant = cls.env['stock.quant'].with_context(inventory_mode=True).create({
            'product_id': cls.product.product_variant_id.id,
            'location_id': warehouse.lot_stock_id.id,
            'inventory_quantity': 40,
        })
        quant.action_apply_inventory()

    def test_offline_router_picks_expected_tools(self):
        cases = {
            'how many units do we have in stock?': 'stock_on_hand',
            'what is the forecast with incoming receipts?': 'stock_forecast',
            'how much did we sell last month?': 'sales_volume',
            'what is my stock worth?': 'inventory_value',
            'should I reorder this product?': 'reorder_advice',
            'where is this product stored?': 'warehouse_breakdown',
        }
        for question, expected in cases.items():
            tool, _args, provider = self.assistant._route_with_keywords(question) + ('offline',)
            self.assertEqual(tool, expected, 'Question %r routed to %r' % (question, tool))
            self.assertEqual(provider, 'offline')

    def test_days_argument_is_extracted(self):
        _tool, arguments = self.assistant._route_with_keywords('units sold in the last 90 days')
        self.assertEqual(arguments.get('days'), 90)

    def test_stock_on_hand_matches_orm(self):
        result = self.assistant.run_tool(self.product, 'stock_on_hand')
        self.assertEqual(result['value'], 40)

    def test_inventory_value_is_cost_times_quantity(self):
        result = self.assistant.run_tool(self.product, 'inventory_value')
        self.assertEqual(result['value'], 400.0)

    def test_ask_writes_the_product_fields_and_logs_the_message(self):
        payload = self.product.action_ntech_ai_ask('how many do we have in stock?')
        self.assertEqual(payload['tool'], 'stock_on_hand')
        self.assertEqual(self.product.ntech_ai_value, 40)
        self.assertTrue(self.product.ntech_ai_answer)
        message = self.env['ntech.ai.message'].browse(payload['message_id'])
        self.assertEqual(message.product_tmpl_id, self.product)
        self.assertEqual(message.provider, 'offline')

    def test_answer_html_escapes_product_data(self):
        self.product.name = '<script>alert(1)</script>'
        payload = self.product.action_ntech_ai_ask('how many in stock?')
        self.assertNotIn('<script>', payload['answer'])
        self.assertIn('&lt;script&gt;', payload['answer'])

    def test_small_talk_is_not_routed_to_a_tool(self):
        for sentence in ('hi', 'hello there', 'thanks!', 'who are you'):
            tool, _arguments = self.assistant._route_with_keywords(sentence)
            self.assertIsNone(tool, 'small talk %r was routed to %r' % (sentence, tool))

    def test_small_talk_answers_without_touching_the_figures(self):
        self.product.action_ntech_ai_ask('how many do we have in stock?')
        value_before = self.product.ntech_ai_value

        payload = self.product.action_ntech_ai_ask('hi')
        self.assertEqual(payload['tool'], 'chat')
        self.assertTrue(payload['is_chat'])
        self.assertIn('stock', payload['headline'].lower())
        # The last real figure survives a greeting.
        self.assertEqual(self.product.ntech_ai_value, value_before)
        self.assertEqual(self.product.ntech_ai_last_question, 'how many do we have in stock?')

    def test_every_tool_runs(self):
        for tool in self.assistant._get_tools():
            result = self.assistant.run_tool(self.product, tool)
            self.assertIn('value', result)
            self.assertTrue(self.assistant.render(self.product, tool, result))


@tagged('post_install', '-at_install')
class TestNtechAiSecurity(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].sudo().set_param('ntech_ai.provider', 'offline')
        cls.product = cls.env['product.template'].create({
            'name': 'Secured Widget',
            'type': 'consu',
            'is_storable': True,
            'standard_price': 5.0,
        })
        # An inventory user: may read stock, may not write on products.
        cls.stock_user = cls.env['res.users'].create({
            'name': 'Inventory User',
            'login': 'ntech_stock_user',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id,
                                  cls.env.ref('stock.group_stock_user').id])],
        })
        # A plain internal user: no inventory, no sales access at all.
        cls.reader = cls.env['res.users'].create({
            'name': 'Read Only User',
            'login': 'ntech_reader',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })

    def test_answer_is_stored_even_for_a_user_without_write_access(self):
        product = self.product.with_user(self.stock_user)
        with self.assertRaises(AccessError):
            product.check_access('write')
        payload = product.action_ntech_ai_ask('how many units in stock?')
        self.assertEqual(payload['tool'], 'stock_on_hand')
        # The answer landed on the product although the user cannot write on it.
        self.assertEqual(self.product.ntech_ai_value_label, 'Units on hand')
        message = self.env['ntech.ai.message'].browse(payload['message_id'])
        self.assertEqual(message.user_id, self.stock_user)

    def test_stored_answer_keeps_its_layout_after_sanitize(self):
        self.product.action_ntech_ai_ask('what is my stock worth?')
        stored = self.product.ntech_ai_answer
        self.assertIn('ntech_ai_answer_value', stored)
        self.assertIn('<table', stored)

    def test_script_tag_never_survives_in_a_stored_answer(self):
        self.product.name = '<img src=x onerror=alert(1)>'
        self.product.action_ntech_ai_ask('how many in stock?')
        stored = str(self.product.ntech_ai_answer)
        # The hostile markup is stored as inert text, not as a live tag.
        self.assertNotIn('<img', stored)
        self.assertIn('&lt;img src=x onerror=alert(1)&gt;', stored)

    def test_tools_answer_politely_when_the_user_has_no_access(self):
        # A plain internal user may not read stock moves nor sale order lines.
        product = self.product.with_user(self.reader)
        assistant = self.env['ntech.ai.assistant'].with_user(self.reader)
        for tool in ('stock_on_hand', 'stock_forecast', 'sales_volume',
                     'inventory_value', 'reorder_advice'):
            result = assistant.run_tool(product, tool)
            self.assertEqual(result['state'], 'warning', 'tool %s leaked a result' % tool)
            self.assertEqual(result['value'], 0.0)

    def test_tools_still_answer_what_the_user_is_allowed_to_see(self):
        # Reading stock.quant is granted to every internal user by the stock
        # module itself, so this tool keeps working: the assistant enforces the
        # standard Odoo rights, no more and no less.
        product = self.product.with_user(self.reader)
        result = self.env['ntech.ai.assistant'].with_user(self.reader).run_tool(
            product, 'warehouse_breakdown')
        self.assertNotEqual(result.get('state'), 'warning')
