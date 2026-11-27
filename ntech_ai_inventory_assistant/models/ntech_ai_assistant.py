"""The "brain" of the assistant.

This is an AbstractModel: it has no table of its own, it is only a place to
group business logic that other models can call with
``self.env['ntech.ai.assistant']``.

The flow of one question is deliberately kept in three small steps so it can be
explained on a slide:

    question  ->  1. ROUTE     pick one tool (LLM, or keywords when offline)
                  2. RUN       execute that tool with the Odoo ORM
                  3. RENDER    turn the numbers into HTML + one key figure
"""
import json
import logging
from datetime import timedelta

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

_logger = logging.getLogger(__name__)

# Default values used when nothing is configured in Settings.
DEFAULT_BASE_URL = 'https://api.openai.com/v1'
DEFAULT_MODEL = 'gpt-4o-mini'
DEFAULT_TIMEOUT = 20


class NtechAiAssistant(models.AbstractModel):
    _name = 'ntech.ai.assistant'
    _description = 'NTech AI Inventory Assistant'

    # The only argument any tool accepts. Anything else the model invents is
    # dropped before a tool ever sees it.
    TOOL_ARGUMENTS = ('days',)

    # ------------------------------------------------------------------
    # 0. The toolbox
    # ------------------------------------------------------------------
    # Every tool is one Python method on this model. The dictionary below is
    # the single source of truth: it feeds the LLM (as JSON function specs),
    # the offline keyword router and the help message shown in the chat box.
    def _get_tools(self):
        return {
            'stock_on_hand': {
                'area': _('Inventory'),
                'label': _('Stock on hand'),
                'description': 'Quantity of the product physically available in internal stock locations right now.',
                'strong': ['on hand', 'how many', 'available', 'in stock'],
                'weak': ['stock', 'quantity', 'qty', 'have', 'left'],
                'sample': _('How many units do we have in stock?'),
            },
            'stock_forecast': {
                'area': _('Inventory'),
                'label': _('Forecasted stock'),
                'description': 'Forecasted quantity: on hand + confirmed incoming receipts - confirmed outgoing deliveries.',
                'strong': ['forecast', 'incoming', 'outgoing', 'receipt', 'delivery'],
                'weak': ['expected', 'coming', 'future', 'pending'],
                'sample': _('What is the forecast with incoming and outgoing moves?'),
            },
            'sales_volume': {
                'takes_days': True,
                'area': _('Sales'),
                'label': _('Units sold'),
                'description': 'Quantity and revenue sold over a period. Accepts an integer argument "days" (default 30).',
                'strong': ['sold', 'sell', 'sales', 'revenue', 'turnover'],
                'weak': ['order', 'customer', 'month', 'week'],
                'sample': _('How many units did we sell in the last 30 days?'),
            },
            'inventory_value': {
                'area': _('Inventory'),
                'label': _('Inventory value'),
                'description': 'Value of the stock on hand: cost price multiplied by the quantity on hand.',
                'strong': ['worth', 'valuation', 'value', 'cost'],
                'weak': ['money', 'capital', 'price'],
                'sample': _('What is my stock worth?'),
            },
            'reorder_advice': {
                'takes_days': True,
                'area': _('Sales and Inventory'),
                'label': _('Days of stock left'),
                'description': 'Compares the forecast with the average daily sales and tells whether the product must be reordered.',
                'strong': ['reorder', 'run out', 'replenish', 'stockout', 'days left'],
                'weak': ['buy', 'purchase', 'enough', 'risk'],
                'sample': _('Should I reorder this product?'),
            },
            'warehouse_breakdown': {
                'area': _('Inventory'),
                'label': _('Locations holding stock'),
                'description': 'Where the stock is: quantity per internal stock location.',
                'strong': ['where', 'stored', 'location', 'warehouse'],
                'weak': ['shelf', 'breakdown', 'split'],
                'sample': _('Where is this product stored?'),
            },
        }

    def get_suggestions(self):
        """Sample questions displayed as clickable chips in the chat box."""
        return [
            {'tool': name, 'label': spec['label'], 'question': spec['sample']}
            for name, spec in self._get_tools().items()
        ]

    # ------------------------------------------------------------------
    # 1. ROUTE - which tool answers this question?
    # ------------------------------------------------------------------
    def route(self, question):
        """Return ``(tool_name, arguments, provider, reply)``.

        ``tool_name`` is ``None`` when the sentence is not a data question
        ("hi", "thanks", "what can you do?"). ``reply`` then holds the words to
        show. Tries the configured LLM first; falls back to keyword matching so
        the module keeps working with no API key and no internet.
        """
        settings = self._get_settings()
        if settings['provider'] == 'openai' and settings['api_key']:
            try:
                tool, args, reply = self._route_with_llm(question, settings)
                if tool is None or tool in self._get_tools():
                    return tool, args, 'openai', reply
                _logger.warning('LLM returned unknown tool %r, falling back', tool)
            except Exception as err:  # network, quota, bad key... never break the demo
                _logger.warning('NTech AI: LLM routing failed (%s), falling back offline', err)
        tool, args = self._route_with_keywords(question)
        return tool, args, 'offline', None

    def _route_with_llm(self, question, settings):
        """Ask the LLM to pick a tool. It receives no business data at all."""
        import requests  # imported late: the module must install without it

        # Only the tools that work on a period advertise a "days" argument.
        # Declaring it everywhere makes some providers send "days": null on the
        # other tools, which their own schema validator then rejects.
        def parameters(spec):
            if not spec.get('takes_days'):
                return {'type': 'object', 'properties': {}, 'required': []}
            return {
                'type': 'object',
                'properties': {
                    'days': {
                        'type': 'integer',
                        'description': 'Number of past days to analyse, default 30.',
                    },
                },
                'required': [],
            }

        functions = [{
            'type': 'function',
            'function': {
                'name': name,
                'description': spec['description'],
                'parameters': parameters(spec),
            },
        } for name, spec in self._get_tools().items()]

        system_prompt = (
            'You are the inventory assistant of one product inside Odoo ERP. The product '
            'is already known from the screen the user is on, so never ask which product '
            'is meant.\n'
            'If the message asks about that product (stock, forecast, sales, value, '
            'location, reordering), call exactly one tool. The tools read the real '
            'database, so never invent numbers yourself.\n'
            'If the message is not a question about the product - a greeting, thanks, '
            'small talk, or a question about you and what you can do - do NOT call any '
            'tool. Reply in one or two friendly sentences, written in the same language as '
            'the user message (English message means English answer), '
            'and mention that you can report stock, forecast, sales, value, location and '
            'reordering advice for this product.'
        )
        payload = {
            'model': settings['model'],
            'temperature': 0,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': question},
            ],
            'tools': functions,
            # "auto", not "required": the model may also answer with words when
            # the sentence is not a data question.
            'tool_choice': 'auto',
        }

        message = self._call_llm(settings, payload)
        if not message.get('tool_calls'):
            # No tool: the model chose to talk. Its own words are the answer.
            return None, {}, (message.get('content') or '').strip()
        call = message['tool_calls'][0]['function']
        arguments = json.loads(call.get('arguments') or '{}')
        # Small models sometimes add empty or null arguments. Keep only what the
        # tools actually understand, so they fall back on their own defaults.
        arguments = {key: value for key, value in arguments.items()
                     if key in self.TOOL_ARGUMENTS and value not in (None, '')}
        return call['name'], arguments, None

    def _call_llm(self, settings, payload):
        """One HTTP call to an OpenAI compatible endpoint. Returns the message."""
        import requests

        response = requests.post(
            settings['base_url'].rstrip('/') + '/chat/completions',
            headers={
                'Authorization': 'Bearer %s' % settings['api_key'],
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=settings['timeout'],
        )
        if response.status_code != 200:
            # Providers put the useful part in the body, not in the status line.
            raise UserError(_('HTTP %(code)s - %(body)s',
                              code=response.status_code, body=response.text[:300]))
        return response.json()['choices'][0]['message']

    def narrate(self, question, tool, result, settings):
        """Let the model turn the computed figures into one natural sentence.

        Only the numbers already computed by Odoo are sent, so the model still
        cannot invent anything: it rephrases, it does not calculate.
        """
        facts = {
            'question': question,
            'measure': result.get('label'),
            'value': result.get('value'),
            'unit': result.get('unit'),
            'details': dict(result.get('rows') or []),
        }
        message = self._call_llm(settings, {
            'model': settings['model'],
            'temperature': 0.2,
            # Generous: reasoning models spend part of this budget thinking, and
            # an empty answer is what a too small budget looks like.
            'max_tokens': 400,
            'messages': [
                {'role': 'system', 'content': (
                    'You are an inventory assistant inside Odoo ERP. Answer the question in '
                    'one or two short sentences, stating the figure and what it means for the '
                    'business. Reply in the same language as the question. Use only the figures '
                    'given to you, never add new numbers, never add a greeting.'
                )},
                {'role': 'user', 'content': json.dumps(facts, default=str)},
            ],
        })
        return (message.get('content') or '').strip()

    def _route_with_keywords(self, question):
        """Offline router: score every tool on the words it recognises."""
        text = (question or '').lower()
        best_tool, best_score = None, 0
        for name, spec in self._get_tools().items():
            # A word from "strong" is a clear signal, a word from "weak" only
            # a hint, so they do not weigh the same.
            score = 2 * sum(1 for keyword in spec['strong'] if keyword in text)
            score += sum(1 for keyword in spec['weak'] if keyword in text)
            if score > best_score:
                best_tool, best_score = name, score
        arguments = {}
        # "last 7 days", "in 90 days"... grab the first number of the sentence.
        for word in text.replace('-', ' ').split():
            if word.isdigit():
                arguments['days'] = int(word)
                break
        return best_tool, arguments

    # ------------------------------------------------------------------
    # 2. RUN - execute the chosen tool on real ORM data
    # ------------------------------------------------------------------
    def run_tool(self, product, tool, arguments=None):
        """Execute ``tool`` for ``product`` (a product.template recordset)."""
        product.ensure_one()
        arguments = arguments or {}
        handler = getattr(self, '_tool_%s' % tool, None)
        if handler is None:
            raise UserError(_('Unknown assistant tool: %s', tool))
        try:
            return handler(product, arguments)
        except AccessError:
            # The tools run with the rights of the current user. When a user
            # may not read stock or sales data, the assistant says so instead
            # of crashing - and it still does not reveal the figure.
            return self._no_access_result(self._get_tools()[tool]['area'])

    def _tool_stock_on_hand(self, product, arguments):
        variants = product.product_variant_ids
        quantity = sum(variants.mapped('qty_available'))
        rows = [(variant.display_name, '%.2f %s' % (variant.qty_available, product.uom_name))
                for variant in variants] if len(variants) > 1 else []
        return {
            'value': quantity,
            'label': _('Units on hand'),
            'unit': product.uom_name,
            'headline': _('%(qty).2f %(uom)s of %(name)s are in stock right now.',
                          qty=quantity, uom=product.uom_name, name=product.display_name),
            'rows': rows,
            'explanation': _('Sum of product.product.qty_available (built from stock.quant).'),
        }

    def _tool_stock_forecast(self, product, arguments):
        variants = product.product_variant_ids
        on_hand = sum(variants.mapped('qty_available'))
        forecast = sum(variants.mapped('virtual_available'))
        incoming = sum(variants.mapped('incoming_qty'))
        outgoing = sum(variants.mapped('outgoing_qty'))
        return {
            'value': forecast,
            'label': _('Forecasted quantity'),
            'unit': product.uom_name,
            'headline': _('Forecast is %(fc).2f %(uom)s (%(oh).2f on hand, +%(inc).2f incoming, -%(out).2f outgoing).',
                          fc=forecast, uom=product.uom_name, oh=on_hand, inc=incoming, out=outgoing),
            'rows': [
                (_('On hand'), '%.2f' % on_hand),
                (_('Incoming (confirmed receipts)'), '+%.2f' % incoming),
                (_('Outgoing (confirmed deliveries)'), '-%.2f' % outgoing),
                (_('Forecast'), '%.2f' % forecast),
            ],
            'explanation': _('virtual_available = qty_available + incoming_qty - outgoing_qty.'),
        }

    def _tool_sales_volume(self, product, arguments):
        days = int(arguments.get('days') or 30)
        start = fields.Datetime.now() - timedelta(days=days)
        domain = [
            ('product_id', 'in', product.product_variant_ids.ids),
            ('order_id.state', '=', 'sale'),
            ('order_id.date_order', '>=', start),
        ]
        # _read_group aggregates in SQL - much faster than looping in Python.
        groups = self.env['sale.order.line']._read_group(
            domain, [], ['product_uom_qty:sum', 'price_subtotal:sum'])
        quantity, revenue = groups[0] if groups else (0.0, 0.0)
        currency = self.env.company.currency_id
        per_day = quantity / days if days else 0.0
        return {
            'value': quantity or 0.0,
            'label': _('Units sold (%s days)', days),
            'unit': product.uom_name,
            'headline': _('%(qty).2f %(uom)s sold in the last %(days)s days for %(rev)s.',
                          qty=quantity or 0.0, uom=product.uom_name, days=days,
                          rev=self._money(revenue or 0.0, currency)),
            'rows': [
                (_('Units sold'), '%.2f' % (quantity or 0.0)),
                (_('Revenue'), self._money(revenue or 0.0, currency)),
                (_('Average per day'), '%.2f' % per_day),
            ],
            'explanation': _('sale.order.line grouped in SQL, confirmed orders only.'),
        }

    def _tool_inventory_value(self, product, arguments):
        quantity = sum(product.product_variant_ids.mapped('qty_available'))
        cost = product.standard_price
        currency = product.currency_id or self.env.company.currency_id
        value = quantity * cost
        return {
            'value': value,
            'label': _('Stock value'),
            'unit': currency.name,
            'headline': _('%(qty).2f %(uom)s x %(cost)s = %(value)s of stock value.',
                          qty=quantity, uom=product.uom_name,
                          cost=self._money(cost, currency), value=self._money(value, currency)),
            'rows': [
                (_('Quantity on hand'), '%.2f' % quantity),
                (_('Cost price'), self._money(cost, currency)),
                (_('Sales price'), self._money(product.list_price, currency)),
                (_('Stock value'), self._money(value, currency)),
            ],
            'explanation': _('qty_available x standard_price (no accounting valuation layer needed).'),
        }

    def _tool_reorder_advice(self, product, arguments):
        days = int(arguments.get('days') or 30)
        try:
            sales = self._tool_sales_volume(product, {'days': days})
        except AccessError:
            sales = {'value': 0.0}
        forecast = sum(product.product_variant_ids.mapped('virtual_available'))
        per_day = (sales['value'] or 0.0) / days if days else 0.0
        days_left = forecast / per_day if per_day else 0.0
        orderpoints = self.env['stock.warehouse.orderpoint'].search(
            [('product_id', 'in', product.product_variant_ids.ids)])
        minimum = max(orderpoints.mapped('product_min_qty')) if orderpoints else 0.0

        if per_day <= 0:
            state, advice = 'info', _('No sales in the period, so no consumption rate can be computed.')
        elif days_left < 7:
            state, advice = 'danger', _('Reorder now: less than a week of stock left.')
        elif days_left < 21:
            state, advice = 'warning', _('Plan a purchase: about %.0f days of stock left.', days_left)
        else:
            state, advice = 'success', _('No action needed: about %.0f days of stock left.', days_left)
        if orderpoints and forecast <= minimum:
            state, advice = 'danger', _('Forecast %(fc).2f is at or below the reorder point %(min).2f.',
                                        fc=forecast, min=minimum)
        return {
            'value': days_left,
            'label': _('Days of stock left'),
            'unit': _('days'),
            'headline': advice,
            'state': state,
            'rows': [
                (_('Forecasted quantity'), '%.2f' % forecast),
                (_('Average sales per day (%s days)', days), '%.2f' % per_day),
                (_('Days of stock left'), '%.1f' % days_left),
                (_('Reorder point'), '%.2f' % minimum if orderpoints else _('not configured')),
            ],
            'explanation': _('forecast / average daily sales, compared with stock.warehouse.orderpoint.'),
        }

    def _tool_warehouse_breakdown(self, product, arguments):
        groups = self.env['stock.quant']._read_group(
            [('product_id', 'in', product.product_variant_ids.ids),
             ('location_id.usage', '=', 'internal')],
            ['location_id'], ['quantity:sum'])
        rows = [(location.complete_name, '%.2f %s' % (quantity, product.uom_name))
                for location, quantity in groups]
        total = sum(quantity for _location, quantity in groups)
        return {
            'value': total,
            'label': _('Units in internal locations'),
            'unit': product.uom_name,
            'headline': (_('%(qty).2f %(uom)s spread over %(count)s location(s).',
                           qty=total, uom=product.uom_name, count=len(rows))
                         if rows else _('This product is not stored in any internal location.')),
            'rows': rows,
            'explanation': _('stock.quant grouped by location_id.'),
        }

    def _no_access_result(self, area):
        return {
            'value': 0.0,
            'label': _('Not available'),
            'unit': '',
            'state': 'warning',
            'headline': _('You do not have access to %s data, so this figure cannot be computed.', area),
            'rows': [],
            'explanation': _('Odoo access rights are always enforced: the assistant never uses sudo().'),
        }

    # ------------------------------------------------------------------
    # 3. RENDER - numbers to HTML
    # ------------------------------------------------------------------
    def render(self, product, tool, result):
        """Build the answer HTML. Every dynamic value is escaped."""
        spec = self._get_tools().get(tool, {})
        state = result.get('state') or 'info'
        html = Markup('<div class="ntech_ai_answer ntech_ai_answer_%s">') % Markup(escape(state))
        html += Markup('<div class="ntech_ai_answer_head">%s</div>') % escape(spec.get('label') or tool)
        html += Markup('<div class="ntech_ai_answer_value"><span>%s</span><small>%s</small></div>') % (
            self._format_value(result), escape(result.get('label') or ''))
        html += Markup('<p class="ntech_ai_answer_headline">%s</p>') % escape(result.get('headline') or '')
        if result.get('rows'):
            html += Markup('<table class="ntech_ai_answer_table">')
            for key, value in result['rows']:
                html += Markup('<tr><td>%s</td><td>%s</td></tr>') % (escape(key), escape(value))
            html += Markup('</table>')
        if result.get('explanation'):
            html += Markup('<div class="ntech_ai_answer_explain">%s %s</div>') % (
                _('How it was computed:'), escape(result['explanation']))
        html += Markup('</div>')
        return html

    def _format_value(self, result):
        value = result.get('value') or 0.0
        unit = result.get('unit') or ''
        number = ('%.2f' % value).rstrip('0').rstrip('.') or '0'
        return escape(('%s %s' % (number, unit)).strip())

    def _money(self, amount, currency):
        return '%s %s' % (currency.symbol or currency.name, '{:,.2f}'.format(amount or 0.0))

    # ------------------------------------------------------------------
    # Full pipeline
    # ------------------------------------------------------------------
    def ask(self, product, question):
        """Answer one question about one product. Returns a plain dict."""
        started = fields.Datetime.now()
        settings = self._get_settings()
        tool, arguments, provider, reply = self.route(question)

        if tool is None:
            # Small talk: no figure, no field update, just an answer in words.
            payload = self._chat_payload(reply, provider)
            payload['response_ms'] = int((fields.Datetime.now() - started).total_seconds() * 1000)
            return payload

        result = self.run_tool(product, tool, arguments)
        if provider == 'openai' and settings.get('narrate'):
            try:
                sentence = self.narrate(question, tool, result, settings)
                if sentence:
                    result = dict(result, headline=sentence)
            except Exception as err:
                _logger.info('NTech AI: narration failed (%s), keeping the computed sentence', err)
        answer = self.render(product, tool, result)
        duration = (fields.Datetime.now() - started).total_seconds() * 1000
        return {
            'tool': tool,
            'tool_label': self._get_tools()[tool]['label'],
            'arguments': arguments,
            'provider': provider,
            'value': result.get('value') or 0.0,
            'value_label': result.get('label') or '',
            'unit': result.get('unit') or '',
            'headline': result.get('headline') or '',
            'answer': answer,
            'response_ms': int(duration),
            'is_chat': False,
        }

    def _chat_payload(self, reply, provider):
        """Answer for a sentence that is not a data question."""
        if not reply:
            reply = _('I am the inventory assistant of this product. Ask me about stock, '
                      'forecast, sales, value, where it is stored, or whether to reorder.')
        html = Markup('<div class="ntech_ai_answer ntech_ai_answer_chat">'
                      '<p class="ntech_ai_answer_talk">%s</p>%s</div>') % (
            escape(reply), self._suggestion_chips_html())
        return {
            'tool': 'chat',
            'tool_label': _('Chat'),
            'arguments': {},
            'provider': provider,
            'value': 0.0,
            'value_label': '',
            'unit': '',
            'headline': reply,
            'answer': html,
            'is_chat': True,
        }

    def _suggestion_chips_html(self):
        html = Markup('<div class="ntech_ai_answer_examples">%s</div>') % _('For example:')
        items = Markup('')
        for spec in self._get_tools().values():
            items += Markup('<li>%s</li>') % escape(spec['sample'])
        return html + Markup('<ul class="ntech_ai_answer_samples">%s</ul>') % items

    # ------------------------------------------------------------------
    # Settings helpers
    # ------------------------------------------------------------------
    @api.model
    def _get_settings(self):
        params = self.env['ir.config_parameter'].sudo()
        return {
            'provider': params.get_param('ntech_ai.provider', 'offline'),
            'api_key': params.get_param('ntech_ai.api_key', ''),
            'base_url': params.get_param('ntech_ai.base_url', DEFAULT_BASE_URL),
            'model': params.get_param('ntech_ai.model', DEFAULT_MODEL),
            'timeout': int(params.get_param('ntech_ai.timeout', DEFAULT_TIMEOUT)),
            'narrate': params.get_param('ntech_ai.narrate', 'True') in ('True', 'true', '1'),
        }

    @api.model
    def get_status(self):
        """Small payload used by the chat widget header."""
        settings = self._get_settings()
        online = settings['provider'] == 'openai' and bool(settings['api_key'])
        return {
            'provider': 'openai' if online else 'offline',
            'model': settings['model'] if online else _('keyword router'),
            'suggestions': self.get_suggestions(),
        }
