# interface/tabs/game_tab.py
# "Game Buddy" tab — NPAT (Name Place Animal Thing) game.

import gradio as gr
from core.game_engine import GameBuddy

game_buddy = GameBuddy()


def _respond(username, message, history):
    """Process user message through GameBuddy engine."""
    if not username or not username.strip():
        history = history or []
        return history + [{"role": "assistant", "content": "Enter your name above first!"}], ""

    if not message or not message.strip():
        return history or [], ""

    username = username.strip()
    history = history or []
    history.append({"role": "user", "content": message})

    reply = game_buddy.process_input(message, username)
    history.append({"role": "assistant", "content": reply})

    return history, ""


def build(username_box):
    """Build the Game Buddy tab. username_box is the shared gr.Textbox."""
    with gr.Tab("Game Buddy", id="game"):
        gr.Markdown("# Game Buddy")
        gr.Markdown("### Play NPAT (Name Place Animal Thing) and more -- say hi or 'I'm bored'!")

        chatbot = gr.Chatbot(
            label="Game Buddy",
            height=600,
            type="messages",
            avatar_images=(None, "https://em-content.zobj.net/source/twitter/376/video-game_1f3ae.png"),
        )

        with gr.Row():
            text_input = gr.Textbox(
                label="Talk to Game Buddy",
                placeholder="Say hi, or type 'let's play npat'...",
                lines=1,
                scale=4,
            )
            send_btn = gr.Button("Send", variant="primary", scale=1)

        # --- Event bindings ---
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
