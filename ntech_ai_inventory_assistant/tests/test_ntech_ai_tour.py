from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestNtechAiChatTour(HttpCase):

    def test_chat_widget_answers_in_the_browser(self):
        self.env['ntech.ai.demo'].action_load_demo_data()
        self.start_tour('/odoo', 'ntech_ai_chat_tour', login='admin')
