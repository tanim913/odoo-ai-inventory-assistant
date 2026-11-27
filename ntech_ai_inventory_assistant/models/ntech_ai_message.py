"""One row per question asked. Gives the class a normal Odoo model to inspect."""
from odoo import api, fields, models


class NtechAiMessage(models.Model):
    _name = 'ntech.ai.message'
    _description = 'AI Assistant Message'
    _order = 'create_date desc, id desc'
    _rec_name = 'question'

    product_tmpl_id = fields.Many2one(
        'product.template', string='Product', required=True, ondelete='cascade', index=True)
    user_id = fields.Many2one(
        'res.users', string='Asked by', required=True, default=lambda self: self.env.user, index=True)
    question = fields.Char(required=True)
    answer = fields.Html(readonly=True)
    headline = fields.Char(readonly=True, help='One line summary of the answer.')
    value = fields.Float(readonly=True, digits=(16, 2), help='The number the assistant computed.')
    value_label = fields.Char(readonly=True)
    unit = fields.Char(readonly=True)
    tool = fields.Char(readonly=True, help='Technical name of the Odoo tool that produced the figure.')
    tool_label = fields.Char(readonly=True)
    provider = fields.Selection(
        [('openai', 'LLM (OpenAI compatible)'), ('offline', 'Offline keyword router')],
        readonly=True, default='offline')
    response_ms = fields.Integer(string='Time (ms)', readonly=True)
    company_id = fields.Many2one(
        'res.company', related='product_tmpl_id.company_id', store=True, readonly=True)

    @api.autovacuum
    def _gc_messages(self):
        """Keep the demo database tidy: drop messages older than 30 days."""
        limit_date = fields.Datetime.subtract(fields.Datetime.now(), days=30)
        self.search([('create_date', '<', limit_date)]).unlink()
