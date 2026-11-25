"""Session state for the active document and conversation."""

import streamlit as st


def init_state() -> None:
    """Initialize the document and chat keys used across Streamlit reruns."""
    defaults = {
        "upload_key": None,
        "doc_ready": False,
        "doc_name": "",
        "n_pages": 0,
        "n_chunks": 0,
        "chunks": [],
        "welcome": "",
        "upload_error": "",
        "messages": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def reset_chat() -> None:
    """Replace messages with the welcome message for the current document."""
    st.session_state.messages = [{
        "role": "assistant",
        "content": st.session_state.welcome,
        "pages": [],
        "chunks": [],
    }]
