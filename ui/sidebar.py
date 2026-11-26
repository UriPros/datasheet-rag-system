"""Sidebar widgets for selecting a PDF and inspecting its status."""

import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile


def render_sidebar() -> UploadedFile | None:
    """Render the upload widget and return its current file."""
    with st.sidebar:
        st.title("LSDatasheet")
        st.caption("UI preview · Use the bundled 74LS157.pdf")
        return st.file_uploader("Upload a PDF", type="pdf")


def render_document_card() -> None:
    """Show the active document's name, counts and readiness from session state."""
    state = st.session_state
    if state.doc_ready:
        with st.sidebar.container(border=True):
            st.text(state.doc_name)
            pages, chunks = st.columns(2)
            pages.metric("Pages", state.n_pages)
            chunks.metric("Chunks", state.n_chunks)
            st.caption("Ready")
