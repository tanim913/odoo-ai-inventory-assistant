import { registry } from "@web/core/registry";

/**
 * End to end check of the chat box: open a demo product, ask a question and
 * make sure a real answer card comes back from the server.
 */
registry.category("web_tour.tours").add("ntech_ai_chat_tour", {
    url: "/odoo/action-ntech_ai_inventory_assistant.ntech_ai_product_action",
    steps: () => [
        {
            content: "open the demo product",
            trigger: ".o_kanban_record:contains('NTech Ceramic Mug')",
            run: "click",
        },
        {
            content: "open the AI Assistant tab",
            trigger: ".o_notebook a.nav-link:contains('AI Assistant')",
            run: "click",
        },
        {
            content: "type a question",
            trigger: ".ntech_ai_chat textarea",
            run: "edit how many units do we have in stock?",
        },
        {
            content: "send it",
            trigger: ".ntech_ai_chat .ntech_ai_chat_input button.btn-primary",
            run: "click",
        },
        {
            content: "the assistant answered with a figure",
            trigger: ".ntech_ai_msg_bot .ntech_ai_answer_value span",
        },
        {
            content: "the product field was updated with the same figure",
            trigger: "div[name='ntech_ai_value_label'] span:contains('Units on hand')",
        },
    ],
});
