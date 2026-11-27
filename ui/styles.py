"""
styles.py — LSDatasheet · Custom CSS
=====================================
Only what .streamlit/config.toml cannot do: the chat bubbles.
Colours and font come from config.toml.
"""

CHAT_CSS = """
<style>
/* Transparent top bar, so the background colour reaches the top */
[data-testid="stHeader"] {
    background: transparent;
}

/* Every message is a white card */
[data-testid="stChatMessage"] {
    background-color: #FFFFFF;
    border: 1px solid #DCE3EE;
    border-radius: 16px;
    padding: 0.9rem 1.1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
}

/* User messages: on the right and in light blue, like a messaging app */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    flex-direction: row-reverse;
    margin-left: auto;
    width: fit-content;
    max-width: 85%;
    background-color: #DCEEFB;
    border: none;
}
</style>
"""

FOOTER_CSS = """
    <p style="text-align: center; color: #94a3b8; font-size: 0.8rem; margin-top: 2rem;">
        RAG System © 2026 | Version 1.0
    </p>
"""