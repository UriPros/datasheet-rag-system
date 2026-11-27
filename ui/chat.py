"""
chat.py — LSDatasheet · Chat
=============================
Draws the active chat: the home screen when it is empty, the header with its PDFs,
the messages with their sources and the question box.
It only draws: every change goes through a function of state.py.
"""

import streamlit as st

from config import MAX_DOCUMENTS, TOP_K
from rag.answerer import answer
from rag.errors import LSDatasheetError
from rag.vector_store import retrieve_chunks
from ui.state import add_documents, add_message, get_active_chat, remove_document

BOT_AVATAR = "docs/img/logo.png"


def render_chat():
    """Draw the active chat and answer new questions."""

    state = st.session_state
    chat = get_active_chat()

    # ── Top: home screen (empty chat) or header ───────────────────────────────
    if len(chat["messages"]) == 0:
        _show_home()
    else:
        _show_header(chat)

    for error in state.errors:
        st.error(error, icon=":material/error:")

    # ── Messages ──────────────────────────────────────────────────────────────
    for message in chat["messages"]:
        _show_message(message)

    # ── Question box: blocked until the chat has a PDF ────────────────────────
    no_documents = len(chat["documents"]) == 0
    if no_documents:
        st.info("Add a PDF to start asking.", icon=":material/info:")

    question = st.chat_input("Ask a question", disabled=no_documents)
    if not question or not question.strip():
        return

    user_message = {"role": "user", "content": question, "sources": []}
    _show_message(user_message)

    with st.chat_message("assistant", avatar=BOT_AVATAR):
        with st.spinner("Reading the documents..."):
            try:
                # TOP_K chunks from every PDF of the chat, so none of them is left out
                chunks = []
                for name in chat["documents"]:
                    top_k_chunks = retrieve_chunks(question, state.active_chat, name, TOP_K)
                    chunks.extend(top_k_chunks)

                result = answer(question, chunks, chat["messages"])

            except LSDatasheetError as error:
                st.error(str(error))
                return

    add_message(user_message)
    add_message({
        "role": "assistant",
        "content": result["answer"],
        "sources": result["sources"],    # [{"doc": "74LS157.pdf", "page": 3, "text": "..."}]
    })
    st.rerun()


def _show_home():
    """Draw the empty chat: logo, the three steps and a big uploader."""
    left, center, right = st.columns([1, 2, 1])
    center.image("docs/img/logotype.png", width="stretch")

    # (icon, title, text)
    steps = [
        (":material/upload_file:", "Upload", f"Up to {MAX_DOCUMENTS} PDFs"),
        (":material/forum:", "Ask", "Or compare them"),
        (":material/menu_book:", "Check", "Every answer cites its pages"),
    ]

    columns = st.columns(3)
    for i in range(3):
        icon, title, text = steps[i]
        with columns[i].container(border=True):
            st.markdown(f"{icon} **{title}**")
            st.caption(text)

    _pdf_uploader("home")


def _show_header(chat):
    """Draw the chat title, the Add PDF button and one chip per PDF (click to remove it)."""
    
    full = len(chat["documents"]) >= MAX_DOCUMENTS

    title_col, add_col = st.columns([3, 1], vertical_alignment="center")
    title_col.subheader(chat["title"])

    with add_col.popover(
        "Add PDF",
        icon=":material/attach_file:",
        width="stretch",
        disabled=full,
        help=f"Up to {MAX_DOCUMENTS} PDFs per chat.",
    ):
        _pdf_uploader("header")

    # One chip per PDF: "74LS157.pdf ✕"
    names = list(chat["documents"])     # ["74LS157.pdf", "LM358.pdf"]
    columns = st.columns(MAX_DOCUMENTS)
    for i in range(len(names)):
        name = names[i]
        doc = chat["documents"][name]
        columns[i].button(
            name,
            key=f"remove-{name}",
            icon=":material/close:",
            icon_position="right",
            width="stretch",
            help=f"{doc['n_pages']} pages · {doc['n_chunks']} chunks. Click to remove.",
            on_click=remove_document,
            args=(name,),
        )


def _pdf_uploader(place):
    """Draw an uploader and process the PDFs dropped in it.

    It appears in two places (home screen and header), so `place` keeps their keys apart.
    """
    state = st.session_state

    files = st.file_uploader(
        "Upload PDFs",
        type="pdf",
        accept_multiple_files=True,
        key=f"uploader-{place}-{state.uploader_key}",
    )

    if files:
        add_documents(files)
        st.rerun()


def _show_message(message):
    """Draw one message and, if it has them, its sources."""

    if message["role"] == "user":
        bubble = st.chat_message("user")
    else:
        bubble = st.chat_message("assistant", avatar=BOT_AVATAR)

    with bubble:
        st.markdown(message["content"])

        if message["sources"]:
            # One badge per document and page, without repeats
            badges = []
            for chunk in message["sources"]:
                badge = f":blue-badge[{chunk['doc']} · p. {chunk['page']}]"
                if badge not in badges:
                    badges.append(badge)
            st.markdown(" ".join(badges))

            with st.expander("Show sources", icon=":material/menu_book:"):
                for chunk in message["sources"]:
                    st.markdown(f"**{chunk['doc']} · page {chunk['page']}**")
                    st.caption(chunk["text"])