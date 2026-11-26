"""Streamlit entry point for uploading a PDF and chatting with it."""

import streamlit as st

from ui.chat import render_chat, render_empty_state
from ui.sidebar import render_document_card, render_sidebar
from ui.state import init_state
from ui.styles import CHAT_CSS
from ui.upload import process_upload

st.set_page_config(
    page_title="LSDatasheet", page_icon=":material/description:", layout="wide"
)
st.markdown(CHAT_CSS, unsafe_allow_html=True)
init_state()

uploaded = render_sidebar()
process_upload(uploaded)
render_document_card()

if st.session_state.doc_ready:
    render_chat()
else:
    render_empty_state()
