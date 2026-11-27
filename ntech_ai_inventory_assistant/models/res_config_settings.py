"""Settings > Inventory > NTech AI Assistant.

Everything is stored in ir.config_parameter, the standard place for
instance-wide technical settings.
"""
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ntech_ai_provider = fields.Selection(
        [('offline', 'Offline (no internet, keyword router)'),
         ('openai', 'OpenAI compatible API')],
        string='AI Provider', default='offline',
        config_parameter='ntech_ai.provider')
    ntech_ai_api_key = fields.Char(
        string='API Key', config_parameter='ntech_ai.api_key')
    ntech_ai_base_url = fields.Char(
        string='API Base URL', default='https://api.openai.com/v1',
        config_parameter='ntech_ai.base_url',
        help='Any OpenAI compatible endpoint works: OpenAI, Groq, OpenRouter, '
             'a local Ollama server (http://localhost:11434/v1), etc.')
    ntech_ai_model = fields.Char(
        string='Model', default='gpt-4o-mini', config_parameter='ntech_ai.model')
    ntech_ai_narrate = fields.Boolean(
        string='Let the model phrase the answer', default=True,
        config_parameter='ntech_ai.narrate',
        help='One extra call: Odoo computes the figures, the model turns them into a sentence. '
             'Switch it off for the fastest possible answer.')
    ntech_ai_timeout = fields.Integer(
        string='Timeout (seconds)', default=20, config_parameter='ntech_ai.timeout')

    def action_ntech_ai_test_connection(self):
        """Ask the LLM a throw-away question and report exactly what happened."""
        self.ensure_one()
        # Save first: settings only reach ir.config_parameter on save, so
        # testing before saving would test the previous configuration.
        self.execute()

        assistant = self.env['ntech.ai.assistant']
        settings = assistant._get_settings()
        if settings['provider'] != 'openai':
            return self._ntech_ai_notify(
                'warning', 'Provider is set to Offline, so no API is called. '
                           'Choose "OpenAI compatible API" to test a model.')
        if not settings['api_key']:
            return self._ntech_ai_notify('warning', 'No API key: the assistant stays in offline mode.')
        try:
            tool, arguments, _reply = assistant._route_with_llm(
                'how many units do we have in stock?', settings)
        except Exception as err:
            # The real reason (wrong model, dead key, unreachable host) is far
            # more useful than "it did not work".
            return self._ntech_ai_notify(
                'danger', '%s answered: %s' % (settings['base_url'], err), sticky=True)
        if tool not in assistant._get_tools():
            return self._ntech_ai_notify(
                'warning', 'The model replied with an unknown tool "%s". '
                           'Questions will fall back to the offline router.' % tool, sticky=True)
        return self._ntech_ai_notify(
            'success', 'Connected to %s. It chose the tool "%s" %s.'
                       % (settings['model'], tool, arguments or '{}'))

    def _ntech_ai_notify(self, kind, message, sticky=False):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'title': 'NTech AI Assistant', 'message': message,
                       'type': kind, 'sticky': sticky},
        }
