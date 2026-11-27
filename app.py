"""
app.py — LSDatasheet · Entry point
===================================
Sets up the page and draws its two parts: the sidebar (the chats) and the active chat.
PDF, embedding and LLM logic lives in rag/; the interface lives in ui/.
"""

import streamlit as st

from ui.chat import render_chat
from ui.sidebar import render_sidebar
from ui.state import init_state
from ui.styles import CHAT_CSS, FOOTER_CSS

# Page Configuration
st.set_page_config(
    page_title="LSDatasheet",
    page_icon="docs/img/logo.png",
    layout="wide"
)

# Global Styles (CSS)
st.markdown(CHAT_CSS, unsafe_allow_html=True)

# Session State Initialization
init_state()

# Sidebar: the list of chats
render_sidebar()

# Main page: the active chat
render_chat()

st.markdown(FOOTER_CSS, unsafe_allow_html=True)