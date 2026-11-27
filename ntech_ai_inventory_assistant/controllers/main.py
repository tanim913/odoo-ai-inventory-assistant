"""JSON-RPC endpoint used by the chat widget.

The widget could call the model directly through the ORM service, but going
through a controller is a good teaching moment: it shows where access checks
belong and how the front end talks to Odoo.
"""
import logging

from odoo import _, http
from odoo.exceptions import AccessError, UserError
from odoo.http import request

_logger = logging.getLogger(__name__)


class NtechAiController(http.Controller):

    @http.route('/ntech_ai/ask', type='jsonrpc', auth='user')
    def ask(self, product_tmpl_id, question, **kwargs):
        product = request.env['product.template'].browse(int(product_tmpl_id))
        if not product.exists():
            return {'error': _('This product no longer exists.')}
        try:
            # Access rights are checked explicitly, never bypassed.
            product.check_access('read')
            return {'result': product.action_ntech_ai_ask(question)}
        except AccessError:
            return {'error': _('You are not allowed to read this product.')}
        except UserError as err:
            return {'error': str(err)}
        except Exception:
            _logger.exception('NTech AI: unexpected error while answering a question')
            return {'error': _('Something went wrong on the server. Check the Odoo log for details.')}

    @http.route('/ntech_ai/status', type='jsonrpc', auth='user')
    def status(self, **kwargs):
        return request.env['ntech.ai.assistant'].get_status()

    @http.route('/ntech_ai/history', type='jsonrpc', auth='user')
    def history(self, product_tmpl_id, limit=10, **kwargs):
        messages = request.env['ntech.ai.message'].search_read(
            [('product_tmpl_id', '=', int(product_tmpl_id))],
            ['question', 'answer', 'headline', 'value', 'value_label', 'unit',
             'tool_label', 'provider', 'response_ms', 'create_date'],
            limit=int(limit), order='id desc')
        return list(reversed(messages))
