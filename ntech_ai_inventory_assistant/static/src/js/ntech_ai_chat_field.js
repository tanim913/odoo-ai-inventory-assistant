import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";
import { Component, markup, onWillStart, useRef, useState, onPatched } from "@odoo/owl";

/**
 * NtechAiChatField
 * ----------------
 * A small chat panel rendered inside the product form. It talks to the
 * /ntech_ai/ask controller, so nothing has to be saved before asking a
 * question, and it reloads the record afterwards so that the "AI Value"
 * fields visibly update in front of the audience.
 */
export class NtechAiChatField extends Component {
    static template = "ntech_ai_inventory_assistant.NtechAiChatField";
    static props = { ...standardFieldProps };

    setup() {
        this.notification = useService("notification");
        this.threadRef = useRef("thread");
        this.inputRef = useRef("input");
        this.state = useState({
            messages: [],
            draft: "",
            loading: false,
            provider: "offline",
            model: "",
            suggestions: [],
        });

        onWillStart(async () => {
            const status = await rpc("/ntech_ai/status");
            this.state.provider = status.provider;
            this.state.model = status.model;
            this.state.suggestions = status.suggestions;
            if (this.productId) {
                const history = await rpc("/ntech_ai/history", {
                    product_tmpl_id: this.productId,
                    limit: 10,
                });
                this.state.messages = history.flatMap((line) => [
                    { role: "user", text: line.question },
                    {
                        role: "bot",
                        html: markup(line.answer || ""),
                        headline: line.headline,
                        provider: line.provider,
                        ms: line.response_ms,
                    },
                ]);
            }
        });

        onPatched(() => this.scrollToBottom());
    }

    get productId() {
        return this.props.record.resId;
    }

    get isNewRecord() {
        return !this.productId;
    }

    scrollToBottom() {
        const el = this.threadRef.el;
        if (el) {
            el.scrollTop = el.scrollHeight;
        }
    }

    onKeydown(ev) {
        if (ev.key === "Enter" && !ev.shiftKey) {
            ev.preventDefault();
            this.send();
        }
    }

    useSuggestion(question) {
        this.state.draft = question;
        this.send();
    }

    async send() {
        const question = (this.state.draft || "").trim();
        if (!question || this.state.loading) {
            return;
        }
        if (this.isNewRecord) {
            this.notification.add(
                "Save the product first: the assistant reads real stock data of a saved record.",
                { type: "warning" }
            );
            return;
        }
        this.state.messages.push({ role: "user", text: question });
        this.state.draft = "";
        this.state.loading = true;
        try {
            const response = await rpc("/ntech_ai/ask", {
                product_tmpl_id: this.productId,
                question,
            });
            if (response.error) {
                this.state.messages.push({ role: "bot", error: response.error });
                this.notification.add(response.error, { type: "danger" });
            } else {
                const payload = response.result;
                this.state.messages.push({
                    role: "bot",
                    html: markup(payload.answer || ""),
                    headline: payload.headline,
                    provider: payload.provider,
                    ms: payload.response_ms,
                });
                // Refresh the form so the AI Value fields show the new figure.
                if (!(await this.props.record.isDirty())) {
                    await this.props.record.load();
                }
            }
        } catch (error) {
            this.state.messages.push({
                role: "bot",
                error: "The request failed. Is the Odoo server still running?",
            });
            throw error;
        } finally {
            this.state.loading = false;
            this.scrollToBottom();
        }
    }

    async clear() {
        this.state.messages = [];
    }
}

export const ntechAiChatField = {
    component: NtechAiChatField,
    displayName: "NTech AI Chat",
    supportedTypes: ["html", "text"],
};

registry.category("fields").add("ntech_ai_chat", ntechAiChatField);
