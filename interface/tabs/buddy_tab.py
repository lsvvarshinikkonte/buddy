# interface/tabs/buddy_tab.py
# "Buddy Chat" tab — general learning companion with stats sidebar.

import gradio as gr
from core.buddy import LearningBuddy

buddy = LearningBuddy()


def _start_chat(username):
    """Initialize a Buddy session and return greeting + stats."""
    if not username or not username.strip():
        return (
            [{"role": "assistant", "content": "Please enter your name above to start chatting!"}],
            "No username entered.",
            "Start chatting to track progress!",
        )

    username = username.strip()
    buddy.user_contexts[username] = buddy.load_user_context(username)
    greeting = buddy.get_conversation_starter(username)

    # Include LifeEngine flavour
    life_greeting = buddy.life.get_greeting()
    combined = f"{greeting}\n\n_{life_greeting}_"

    history = [{"role": "assistant", "content": combined}]
    buddy.save_conversation(username, history)

    ctx = buddy.user_contexts.get(username, {})
    stats = (
        f"**Name:** {username}\n"
        f"**Interactions:** {ctx.get('interaction_count', 0)}\n"
        f"**Learning style:** {ctx.get('learning_style', 'story_based')}"
    )
    progress = "No progress yet -- start chatting to see your journey!"

    return history, stats, progress


def _respond(username, message, history):
    """Process user message and return updated chat history."""
    if not username or not username.strip():
        history = history or []
        return history + [{"role": "assistant", "content": "Please enter your name first!"}], ""

    if not message or not message.strip():
        return history or [], ""

    username = username.strip()
    if username not in buddy.user_contexts:
        buddy.user_contexts[username] = buddy.load_user_context(username)

    history = history or []
    history.append({"role": "user", "content": message})

    reply = buddy.process_input(message, username, history)
    history.append({"role": "assistant", "content": reply})

    # Update stats text
    ctx = buddy.user_contexts.get(username, {})
    interests = list(ctx.get("interests", set()))

    return history, ""


def _update_stats(username):
    """Return refreshed stats markdown."""
    if not username or not username.strip():
        return "Enter your name to see stats.", "Start chatting!"
    username = username.strip()
    ctx = buddy.user_contexts.get(username, {})
    interests = list(ctx.get("interests", set()))
    stats = (
        f"**Name:** {username}\n"
        f"**Interactions:** {ctx.get('interaction_count', 0)}\n"
        f"**Topics explored:** {', '.join(interests[:8]) if interests else 'None yet'}\n"
        f"**Learning style:** {ctx.get('learning_style', 'story_based')}\n"
        f"**Level:** {ctx.get('difficulty_levels', {})}"
    )
    recent = ctx.get("recent_topics", [])
    progress = f"**Recent topics:** {', '.join(recent[:5])}" if recent else "Keep chatting to discover topics!"
    return stats, progress


def build(username_box):
    """Build the Buddy Chat tab. username_box is the shared gr.Textbox."""
    with gr.Tab("Buddy Chat", id="buddy"):
        gr.Markdown("# Buddy Chat")
        gr.Markdown("### Your friendly learning companion -- chat, learn, and explore!")

        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    label="Chat with Buddy",
                    height=500,
                    type="messages",
                    avatar_images=(None, "https://em-content.zobj.net/source/twitter/376/brain_1f9e0.png"),
                )
                with gr.Row():
                    text_input = gr.Textbox(
                        label="Message Buddy",
                        placeholder="Tell me about your day, ask me anything, or just say hi!",
                        lines=1,
                        scale=4,
                    )
                    send_btn = gr.Button("Send", variant="primary", scale=1)

            with gr.Column(scale=1):
                start_btn = gr.Button("Start Chatting!", variant="primary")
                stats_display = gr.Markdown("Enter your name and click Start!")
                progress_display = gr.Markdown("Your learning journey appears here.")

        # --- Event bindings ---
        start_btn.click(
            fn=_start_chat,
            inputs=[username_box],
            outputs=[chatbot, stats_display, progress_display],
        )

        send_btn.click(
            fn=_respond,
            inputs=[username_box, text_input, chatbot],
            outputs=[chatbot, text_input],
        ).then(
            fn=_update_stats,
            inputs=[username_box],
            outputs=[stats_display, progress_display],
        )

        text_input.submit(
            fn=_respond,
            inputs=[username_box, text_input, chatbot],
            outputs=[chatbot, text_input],
        ).then(
            fn=_update_stats,
            inputs=[username_box],
            outputs=[stats_display, progress_display],
        )
