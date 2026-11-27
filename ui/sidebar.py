"""
sidebar.py — LSDatasheet · Sidebar
===================================
The list of chats, like Claude or ChatGPT: create a new one, open one, delete one.
It only draws: every change goes through a function of state.py.
"""

import streamlit as st

from config import LLM_MODEL, MAX_CHATS
from ui.state import new_chat, open_chat, remove_chat


def render_sidebar():
    """Draw the sidebar: logo, New chat, the list of chats and the footer."""

    state = st.session_state

    with st.sidebar:
        st.image("docs/img/logotype.png", width=150)

        # ── New chat ──────────────────────────────────────────────────────────
        st.button(
            "New chat",
            icon=":material/add:",
            type="primary",
            width="stretch",
            disabled=len(state.chats) >= MAX_CHATS,
            help=f"Up to {MAX_CHATS} chats. Delete one to create another.",
            on_click=new_chat,
        )

        # ── Chats ─────────────────────────────────────────────────────────────
        st.subheader(f"Chats · {len(state.chats)}/{MAX_CHATS}")

        for chat_id, chat in state.chats.items():
            title_col, delete_col = st.columns([5, 1], vertical_alignment="center")

            # Dark blue = the chat on screen, light = the others
            if chat_id == state.active_chat:
                button_type = "primary"
            else:
                button_type = "secondary"

            title_col.button(
                chat["title"],
                key=f"open-{chat_id}",
                icon=":material/chat_bubble:",
                type=button_type,
                width="stretch",
                on_click=open_chat,
                args=(chat_id,),
            )

            if delete_col.button(":material/delete:", key=f"delete-{chat_id}", type="tertiary", help="Delete chat"):
                _confirm_delete(chat_id)

        # ── Footer ────────────────────────────────────────────────────────────
        st.divider()
        st.caption(f":material/memory: {LLM_MODEL} · runs locally")
        st.caption("La Salle 2026 · Oriol • Aleix")


@st.dialog("Delete chat")
def _confirm_delete(chat_id):
    """Ask before deleting a chat: its messages and PDFs cannot be recovered."""

    title = st.session_state.chats[chat_id]["title"]
    
    st.write(f"**{title}** and its PDFs will be deleted.")

    cancel_col, delete_col = st.columns(2)

    if cancel_col.button("Cancel", width="stretch"):
        st.rerun()

    if delete_col.button("Delete", type="primary", width="stretch"):
        remove_chat(chat_id)
        st.rerun()