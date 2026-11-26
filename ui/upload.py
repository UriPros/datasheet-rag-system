"""Prepare the selected PDF and reset document state when the upload changes."""

from hashlib import sha256
from pathlib import Path

import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile

from config import EXAMPLES_DIR
from ui.state import reset_chat

EXAMPLE_PDF = Path(__file__).resolve().parents[1] / EXAMPLES_DIR / "74LS157.pdf"


def _preview_pages(pdf: bytes) -> list[dict]:
    # TODO: replace with rag.ingest.load_pdf. The excerpts describe the bundled PDF.
    if pdf != EXAMPLE_PDF.read_bytes():
        return []
    return [
        {"page": 1, "text": "Four bits of data from two sources can be selected "
                            "using the common Select and Enable inputs."},
        {"page": 2, "text": "When E is HIGH, all of the outputs (Z) are forced LOW "
                            "regardless of all other inputs."},
        {"page": 3, "text": "AC CHARACTERISTICS"},
    ]


def _prepare_preview(pdf: bytes) -> None:
    state = st.session_state
    with st.status("Preparing document preview") as status:
        st.write("Extracting text")
        pages = _preview_pages(pdf)
        if not pages:
            state.upload_error = "For this preview, upload the bundled docs/examples/74LS157.pdf."
            status.update(label="Preview file required", state="error")
            return

        st.write("Splitting into chunks")
        chunks = pages  # TODO: replace with rag.ingest.chunk_pages.
        st.write("Computing embeddings")
        # TODO: replace with rag.retrieve.index_chunks.
        st.write("Writing the summary")
        # TODO: replace with rag.generate.summarize.
        state.welcome = (
            "Welcome to LSDatasheet! This datasheet covers the 74LS157 four-bit "
            "multiplexer, its select and enable inputs, and its electrical and timing specifications."
        )
        state.n_pages = len(pages)
        state.n_chunks = len(chunks)
        state.chunks = chunks
        reset_chat()
        state.doc_ready = True
        status.update(label="Document preview ready", state="complete")
    st.toast("Document preview ready")


def process_upload(uploaded: UploadedFile | None) -> None:
    """Refresh document and message state when the file name or bytes change."""
    state = st.session_state
    pdf = uploaded.getvalue() if uploaded is not None else b""
    key = (uploaded.name, sha256(pdf).digest()) if uploaded is not None else None
    if key != state.upload_key:
        state.upload_key = key
        state.doc_name = uploaded.name if uploaded is not None else ""
        state.doc_ready = False
        state.upload_error = ""
        state.n_pages = state.n_chunks = 0
        state.chunks = []
        state.welcome = ""
        state.messages = []
        if uploaded is not None:
            _prepare_preview(pdf)
    if state.upload_error:
        st.sidebar.error(state.upload_error)
