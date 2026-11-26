"""Display the conversation and show the chunks cited by each answer."""

import streamlit as st

from config import TOP_K
from rag.vector_store import retrieve_chunks
from ui.state import reset_chat




def _preview_answer(question: str, chunks: list[dict], history: list[dict]) -> dict:
    # TODO: replace with rag.generate.answer.
    if chunks:
        return {"answer": chunks[0]["text"], "pages": [chunks[0]["page"]]}
    return {"answer": "This preview only answers the example question.", "pages": []}


def _show_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.text(message["content"])
        if message["pages"]:
            st.caption("Sources · " + ", ".join(f"p. {page}" for page in message["pages"]))
        if message["chunks"]:
            with st.expander("Show sources"):
                for chunk in message["chunks"]:
                    st.markdown(f"**Page {chunk['page']}**")
                    st.text(chunk["text"])


def render_chat() -> None:
    """Render the active document and append each question and answer to messages."""
    state = st.session_state
    title, actions = st.columns([4, 1], vertical_alignment="center")
    title.header(f"Chat with {state.doc_name}")
    actions.button("New chat", on_click=reset_chat)

    for index, message in enumerate(state.messages):
        if message["role"] == "user":
            with st.container(key=f"user-message-{index}"):
                _show_message(message)
        else:
            _show_message(message)

    question = st.chat_input("Ask about this document")
    if question and question.strip():
        chunks = retrieve_chunks(question, state.doc_name, TOP_K)
        result = _preview_answer(question, chunks, state.messages)
        state.messages.extend([
            {"role": "user", "content": question, "pages": [], "chunks": []},
            {
                "role": "assistant",
                "content": result["answer"],
                "pages": result["pages"],
                "chunks": [chunk for chunk in chunks if chunk["page"] in result["pages"]],
            },
        ])
        st.rerun()


def render_empty_state() -> None:
    """Invite the student to upload a document before chatting."""
    st.write("Upload a PDF to start chatting.")
