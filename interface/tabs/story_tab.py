# interface/tabs/story_tab.py
# "Story Buddy" tab — co-creative turn-based storytelling with sidebar controls.

import gradio as gr
from core.story_engine import StoryBuddy

story_buddy = StoryBuddy()


def _start_session(username, age):
    """Create a new StoryBuddy session and return the opener."""
    if not username or not username.strip():
        return (
            [{"role": "assistant", "content": "Enter your name above and click Start!"}],
            None,
            "Start a session first!",
        )

    username = username.strip()
    age = age or "8-10"
    session = story_buddy.create_session(username, age)
    sid = session["session_id"]
    opener = session["lines"][-1]["content"]
    history = [{"role": "assistant", "content": opener}]
    tips = (
        "**How to play:**\n"
        "- We take turns writing one line at a time.\n"
        "- Click **Finish Story** when you want to wrap up.\n"
        "- Click **Abort** to discard the current story.\n"
        "- Click **My Stories** to see your saved stories!"
    )
    return history, sid, tips


def _submit_line(username, message, history, session_id):
    """Send a user line to StoryBuddy and get the reply."""
    if not session_id:
        history = history or []
        return history + [{"role": "assistant", "content": "Click 'Start Story' to begin!"}], session_id, ""

    if not message or not message.strip():
        return history or [], session_id, ""

    result = story_buddy.add_user_message(session_id, message)

    history = history or []
    history.append({"role": "user", "content": message})

    reply = result.get("reply", "")
    hint = result.get("hint", "")
    if hint:
        reply = f"{reply}\n\n_({hint})_"

    history.append({"role": "assistant", "content": reply})
    return history, session_id, ""


def _finish_click(history, session_id):
    """Finish the current story."""
    if not session_id:
        return history or [], session_id

    result = story_buddy.finish_story(session_id)
    reply = result.get("reply", "Story finished!")

    history = history or []
    history.append({"role": "assistant", "content": reply})
    return history, None  # clear session_id so they can start a new one


def _abort_click(history, session_id):
    """Abort the current session."""
    if not session_id:
        return history or [], session_id

    story_buddy.abort_session(session_id)
    history = history or []
    history.append({"role": "assistant", "content": "Story discarded. Click Start to begin a new one!"})
    return history, None


def _show_stories(username):
    """List saved stories for the user."""
    if not username or not username.strip():
        return "Enter your name to see your stories."

    stories = story_buddy.get_saved_stories(username.strip())
    if not stories:
        return "No saved stories yet -- start writing one!"

    return "\n\n---\n\n".join(stories[:10])


def build(username_box, age_box):
    """Build the Story Buddy tab. username_box and age_box are shared inputs."""
    with gr.Tab("Story Buddy", id="story"):
        gr.Markdown("# Story Buddy")
        gr.Markdown("### Write awesome stories together, one line at a time!")

        session_state = gr.State(value=None)  # holds session_id

        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    label="Story Buddy",
                    height=520,
                    type="messages",
                    avatar_images=(None, "https://em-content.zobj.net/source/twitter/376/books_1f4da.png"),
                )
                with gr.Row():
                    text_input = gr.Textbox(
                        label="Your line",
                        placeholder="Add your line to the story...",
                        lines=1,
                        scale=4,
                    )
                    send_btn = gr.Button("Send", variant="primary", scale=1)

            with gr.Column(scale=1):
                start_btn = gr.Button("Start Story", variant="primary")
                finish_btn = gr.Button("Finish Story", variant="secondary")
                abort_btn = gr.Button("Abort", variant="stop")
                stories_btn = gr.Button("My Stories")
                tips_md = gr.Markdown("Click **Start Story** to begin!")
                stories_md = gr.Markdown("")

        # --- Event bindings ---
        start_btn.click(
            fn=_start_session,
            inputs=[username_box, age_box],
            outputs=[chatbot, session_state, tips_md],
        )

        send_btn.click(
            fn=_submit_line,
            inputs=[username_box, text_input, chatbot, session_state],
            outputs=[chatbot, session_state, text_input],
        )

        text_input.submit(
            fn=_submit_line,
            inputs=[username_box, text_input, chatbot, session_state],
            outputs=[chatbot, session_state, text_input],
        )

        finish_btn.click(
            fn=_finish_click,
            inputs=[chatbot, session_state],
            outputs=[chatbot, session_state],
        )

        abort_btn.click(
            fn=_abort_click,
            inputs=[chatbot, session_state],
            outputs=[chatbot, session_state],
        )

        stories_btn.click(
            fn=_show_stories,
            inputs=[username_box],
            outputs=[stories_md],
        )
