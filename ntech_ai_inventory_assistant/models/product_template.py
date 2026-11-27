"""Product form integration: the chat box and the fields it fills in."""
import logging

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

_logger = logging.getLogger(__name__)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # --- Fields written by the assistant --------------------------------
    # This is the part attendees usually ask about: a question typed in plain
    # English ends up as a real, queryable number in a real Odoo field.
    # sanitize stays on: the answer HTML is built with markupsafe on the server,
    # and the field is still cleaned before storage. Defence in depth, not trust.
    ntech_ai_answer = fields.Html(
        string='Last AI Answer', readonly=True, copy=False)
    ntech_ai_headline = fields.Char(
        string='AI Summary', readonly=True, copy=False)
    ntech_ai_value = fields.Float(
        string='AI Value', readonly=True, copy=False, digits=(16, 2),
        help='The figure computed by the last question, e.g. units on hand or days of stock left.')
    ntech_ai_value_label = fields.Char(
        string='AI Value Meaning', readonly=True, copy=False)
    ntech_ai_unit = fields.Char(string='AI Unit', readonly=True, copy=False)
    ntech_ai_last_question = fields.Char(
        string='Last Question', readonly=True, copy=False)
    ntech_ai_last_tool = fields.Char(
        string='Tool Used', readonly=True, copy=False)
    ntech_ai_message_ids = fields.One2many(
        'ntech.ai.message', 'product_tmpl_id', string='AI Conversation', copy=False)
    ntech_ai_message_count = fields.Integer(
        string='AI Questions', compute='_compute_ntech_ai_message_count')

    @api.depends('ntech_ai_message_ids')
    def _compute_ntech_ai_message_count(self):
        counts = dict(self.env['ntech.ai.message']._read_group(
            [('product_tmpl_id', 'in', self.ids)], ['product_tmpl_id'], ['__count']))
        for product in self:
            product.ntech_ai_message_count = counts.get(product, 0)

    # --- The entry point called by the chat widget ----------------------
    def action_ntech_ai_ask(self, question):
        """Answer ``question`` about this product, store the result, return it."""
        self.ensure_one()
        question = (question or '').strip()
        if not question:
            raise UserError(_('Please type a question first.'))
        if len(question) > 500:
            question = question[:500]

        payload = self.env['ntech.ai.assistant'].ask(self, question)

        is_chat = payload.get('is_chat')
        message = self.env['ntech.ai.message'].create({
            'product_tmpl_id': self.id,
            'question': question,
            'answer': payload['answer'],
            'headline': payload['headline'],
            'value': payload['value'],
            'value_label': payload['value_label'],
            'unit': payload['unit'],
            'tool': payload['tool'],
            'tool_label': payload['tool_label'],
            'provider': payload['provider'],
            'response_ms': payload['response_ms'],
        })

        # A chat reply carries no figure, so the fields keep the last real one.
        if not is_chat:
            self._ntech_ai_store_answer(question, payload)

        payload['message_id'] = message.id
        payload['create_date'] = fields.Datetime.to_string(message.create_date)
        return payload

    def _ntech_ai_store_answer(self, question, payload):
        """Copy the answer into the product fields.

        These fields are pure output of the assistant, never user input, so a
        user who may only *read* the product still gets them updated. The
        elevated write is therefore restricted to that fixed list of fields and
        is only used as a fallback, after the normal write was refused.
        """
        values = {
            'ntech_ai_answer': payload['answer'],
            'ntech_ai_headline': payload['headline'],
            'ntech_ai_value': payload['value'],
            'ntech_ai_value_label': payload['value_label'],
            'ntech_ai_unit': payload['unit'],
            'ntech_ai_last_question': question,
            'ntech_ai_last_tool': payload['tool_label'],
        }
        try:
            self.check_access('write')
            target = self
        except AccessError:
            _logger.info('NTech AI: user %s cannot write on %s, storing the answer with elevated rights',
                         self.env.user.login, self.display_name)
            target = self.sudo()
        target.write(values)

    def action_open_ntech_ai_messages(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('AI Conversation'),
            'res_model': 'ntech.ai.message',
            'view_mode': 'list,form',
            'domain': [('product_tmpl_id', '=', self.id)],
            'context': {'default_product_tmpl_id': self.id},
        }
