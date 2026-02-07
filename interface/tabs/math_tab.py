# interface/tabs/math_tab.py
# "Math Buddy" tab — math tutoring with LifeEngine auto-greeting.

import gradio as gr
from core.math_engine import MathBuddy

math_buddy = MathBuddy()


def _load_greeting():
    """Return initial greeting from the Math Buddy's LifeEngine."""
    greeting = math_buddy.get_initial_greeting()
    return [{"role": "assistant", "content": greeting}]


def _respond(username, message, history):
    """Process user message through MathBuddy engine."""
    if not message or not message.strip():
        return history or [], ""

    history = history or []
    history.append({"role": "user", "content": message})

    reply = math_buddy.ask_question(message, history)
    history.append({"role": "assistant", "content": reply})

    return history, ""


def _clear_chat():
    """Reset the chat and re-greet."""
    return _load_greeting(), ""


def build(username_box):
    """Build the Math Buddy tab. username_box is the shared gr.Textbox."""
    with gr.Tab("Math Buddy", id="math"):
        gr.Markdown("# Math Buddy")
        gr.Markdown("### Your patient, encouraging math tutor -- ask anything!")

        chatbot = gr.Chatbot(
            label="Chat with Math Buddy",
            height=600,
            type="messages",
            avatar_images=(None, "https://em-content.zobj.net/source/twitter/376/owl_1f989.png"),
        )

        with gr.Row():
            text_input = gr.Textbox(
                label="Ask Math Buddy",
                placeholder="Type a math question or just say hi...",
                lines=1,
                scale=4,
            )
            send_btn = gr.Button("Send", variant="primary", scale=1)
            clear_btn = gr.Button("Clear Chat", scale=1)

        start_btn = gr.Button("Start Chatting!", variant="secondary")

        # --- Event bindings ---
        start_btn.click(
            fn=_load_greeting,
            outputs=[chatbot],
        )

        send_btn.click(
            fn=_respond,
            inputs=[username_box, text_input, chatbot],
            outputs=[chatbot, text_input],
        )

        text_input.submit(
            fn=_respond,
            inputs=[username_box, text_input, chatbot],
            outputs=[chatbot, text_input],
        )

        clear_btn.click(
            fn=_clear_chat,
            outputs=[chatbot, text_input],
        )
