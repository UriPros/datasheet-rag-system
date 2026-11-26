"""Prepare the selected PDF and reset document state when the upload changes."""

from hashlib import sha256

import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile

from rag.chunker import chunk_pages
from rag.errors import LSDatasheetError
from rag.ingest import load_pdf
from rag.vector_store import clear_all, store_chunks
from ui.state import reset_chat



def _prepare_document(pdf: bytes, doc_name: str) -> None:
    state = st.session_state
    with st.status("Preparing document") as status:
        try:
            st.write("Extracting text")
            pages = load_pdf(pdf)
            st.write("Splitting into chunks")
            chunks = chunk_pages(pages)
            st.write("Computing embeddings")
            store_chunks(chunks, doc_name)
        except LSDatasheetError as error:
            # Not a PDF, scanned PDF or too many PDFs: show the message instead of crashing.
            state.upload_error = str(error)
            status.update(label="Could not load the PDF", state="error")
            return

        # TODO: replace with rag.summarizer.summarize(pages) when it exists.
        state.welcome = f"{doc_name} is ready. Ask me anything about it."
        state.n_pages = len(pages)
        state.n_chunks = len(chunks)
        state.chunks = chunks
        reset_chat()
        state.doc_ready = True
        status.update(label="Document ready", state="complete")
    st.toast("Document ready")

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
            # TEMPORARY: one PDF at a time until the sidebar supports several (step 5).
            clear_all()
            _prepare_document(pdf, uploaded.name)

    if state.upload_error:
        st.sidebar.error(state.upload_error)
