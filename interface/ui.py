# interface/ui.py
# Unified Wishgranters Gradio application with 4 buddy tabs.

import os
import gradio as gr
from interface.tabs import buddy_tab, math_tab, story_tab, game_tab

# ---------- Custom CSS for dark blue theme ----------
CSS = """
/* ---- Global background ---- */
body,
.gradio-container,
.gradio-container .main,
.gr-group,
.gr-box,
.gr-panel,
.gr-form,
.gr-block {
    background-color: #0d1b2a !important;
    font-family: 'Comic Sans MS', 'Comic Neue', cursive, sans-serif !important;
}

/* ---- All text readable (light on dark) ---- */
body,
.gradio-container,
.gradio-container *,
label,
span,
p,
h1, h2, h3, h4, h5, h6,
.gr-markdown,
.gr-markdown *,
.label-wrap,
.label-wrap *,
.gr-input-label,
.gr-input-label * {
    color: #e0e0e0 !important;
}

/* ---- Headings ---- */
h1 {
    color: #FF6347 !important;
    text-align: center;
}
h3 {
    text-align: center;
    color: #b0c4de !important;
}

/* ---- Tab bar ---- */
.tabs,
.tab-nav,
.tab-nav * {
    background-color: #1b2838 !important;
}
.tab-nav button {
    color: #a0b4c8 !important;
    background-color: #1b2838 !important;
    border: 1px solid #2a3f55 !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 10px 20px !important;
    font-size: 15px !important;
    font-weight: 600 !important;
}
.tab-nav button.selected,
.tab-nav button[aria-selected="true"] {
    color: #ffffff !important;
    background-color: #FF6347 !important;
    border-color: #FF6347 !important;
}
.tab-nav button:hover {
    color: #ffffff !important;
    background-color: #2a4a6b !important;
}

/* ---- Panels / containers inside tabs ---- */
.tabitem,
.tab-content,
.block,
.form,
.panel {
    background-color: #0d1b2a !important;
}

/* ---- Input fields ---- */
textarea,
input[type="text"],
input[type="search"],
.gr-textbox textarea,
.gr-textbox input,
.gr-dropdown select,
.gr-dropdown input,
.gr-dropdown .wrap {
    background-color: #162a3e !important;
    color: #f0f0f0 !important;
    border: 1px solid #2a4a6b !important;
    border-radius: 6px !important;
}
textarea::placeholder,
input::placeholder {
    color: #7a8fa5 !important;
}

/* ---- Dropdowns ---- */
.gr-dropdown .wrap,
.gr-dropdown .options,
.gr-dropdown ul,
.secondary-wrap,
.wrap-inner {
    background-color: #162a3e !important;
    color: #f0f0f0 !important;
}

/* ---- Buttons ---- */
.gr-button,
button.primary,
button.secondary {
    border-radius: 8px !important;
    font-weight: 600 !important;
}
button.primary,
.gr-button-primary,
button[variant="primary"] {
    background-color: #FF6347 !important;
    color: #ffffff !important;
    border: none !important;
}
button.primary:hover,
.gr-button-primary:hover {
    background-color: #e5533a !important;
}
button.secondary,
.gr-button-secondary {
    background-color: #2a4a6b !important;
    color: #e0e0e0 !important;
    border: 1px solid #3a5f85 !important;
}
button.stop,
.gr-button-stop {
    background-color: #8b0000 !important;
    color: #ffffff !important;
}

/* ---- Chatbot ---- */
.chatbot,
.chatbot .wrap,
.chatbot .message-wrap {
    background-color: #101e30 !important;
}
.chatbot .message {
    border-radius: 12px !important;
}
.chatbot .message.user {
    background-color: #1e3a5f !important;
    color: #f0f0f0 !important;
}
.chatbot .message.bot {
    background-color: #1a2d42 !important;
    color: #f0f0f0 !important;
}

/* ---- Markdown blocks ---- */
.gr-markdown {
    background-color: transparent !important;
    color: #d0d8e0 !important;
}
.gr-markdown strong,
.gr-markdown b {
    color: #FF6347 !important;
}

/* ---- Scrollbar dark ---- */
::-webkit-scrollbar {
    width: 8px;
}
::-webkit-scrollbar-track {
    background: #0d1b2a;
}
::-webkit-scrollbar-thumb {
    background: #2a4a6b;
    border-radius: 4px;
}

/* ---- Accordion / Group borders ---- */
.gr-group,
.gr-box {
    border: 1px solid #1e3a5f !important;
    border-radius: 8px !important;
}
"""


def launch_ui():
    with gr.Blocks(theme=gr.themes.Default(), css=CSS, title="Wishgranters") as demo:
        # Subtitle only -- no big "Wishgranters" heading
        gr.Markdown("### Your all-in-one AI buddy for learning, stories, math, and games!")

        # --- Shared inputs (visible across all tabs) ---
        with gr.Row():
            username_box = gr.Textbox(
                label="Your Name",
                placeholder="Enter your name here...",
                scale=2,
            )
            age_box = gr.Dropdown(
                label="Age Group",
                choices=["4-7", "8-10", "11-13"],
                value="8-10",
                scale=1,
            )

        # --- Tabs ---
        with gr.Tabs():
            buddy_tab.build(username_box)
            math_tab.build(username_box)
            story_tab.build(username_box, age_box)
            game_tab.build(username_box)

    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860)),
        share=not bool(os.environ.get("SPACE_ID")),  # share link for local dev only
    )
