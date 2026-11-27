"""
state.py — LSDatasheet · Chats
===============================
Everything the app can DO with the chats. The drawing files (sidebar.py, chat.py) never change
st.session_state themselves: they call these functions when a button is pressed.

What st.session_state keeps between reruns (every click reruns app.py from the top):
  - chats:        {"chat-1": {"title": ..., "documents": {...}, "messages": [...]}, ...}
  - active_chat:  the id of the chat shown on screen, e.g. "chat-1"
  - next_chat:    counter for new ids; it only goes up, so ids are never reused
  - uploader_key: changes after every upload, so the uploader starts empty again
  - errors:       upload errors to show, e.g. ["scan.pdf: The PDF has no extractable text..."]
"""

import streamlit as st

from config import MAX_CHATS, MAX_DOCUMENTS
from rag.chunker import chunk_pages
from rag.errors import LSDatasheetError
from rag.ingest import load_pdf, load_toc
from rag.summarizer import summarize
from rag.vector_store import clear_all, delete_chat, delete_document, store_chunks


def init_state():
    """Create the keys the first time this browser session runs the app."""

    state = st.session_state

    if "chats" not in state:
        state.chats = {}
        state.next_chat = 1
        state.uploader_key = 0
        state.errors = []

        # A new session (or a page refresh) has no chats, so the database must be empty too
        clear_all()
        new_chat()


def get_active_chat():
    """Return the dict of the chat on screen."""
    state = st.session_state
    return state.chats[state.active_chat]


def new_chat():
    """Create an empty chat and open it (nothing happens if there are already MAX_CHATS)."""
    state = st.session_state

    if len(state.chats) >= MAX_CHATS:
        return

    chat_id = f"chat-{state.next_chat}"     # "chat-3"
    state.next_chat += 1

    state.chats[chat_id] = {
        "title": "New chat",
        "documents": {},    # {"74LS157.pdf": {"n_pages": 12, "n_chunks": 41}}
        "messages": [],     # [{"role": "user", "content": "...", "sources": []}]
    }
    state.active_chat = chat_id
    state.errors = []


def open_chat(chat_id):
    """Show another chat."""
    st.session_state.active_chat = chat_id
    st.session_state.errors = []


def remove_chat(chat_id):
    """Delete a chat and its PDFs. There is always at least one chat left."""
    state = st.session_state

    delete_chat(chat_id)
    del state.chats[chat_id]

    if len(state.chats) == 0:
        new_chat()
    elif state.active_chat == chat_id:
        state.active_chat = list(state.chats)[0]    # open the first one left


def add_documents(files):
    """Process the uploaded PDFs one by one and add them to the active chat."""

    state = st.session_state
    chat_id = state.active_chat
    chat = state.chats[chat_id]
    state.errors = []

    for file in files:
        name = file.name        # "74LS157.pdf"
        pdf = file.getvalue()   # the file as bytes

        # The same PDF again replaces the old one, so it does not count against the limit
        if name not in chat["documents"] and len(chat["documents"]) >= MAX_DOCUMENTS:
            state.errors.append(f"{name}: a chat can have at most {MAX_DOCUMENTS} PDFs.")
            continue

        with st.status(f"Preparing {name}", expanded=True):
            try:
                st.write("Extracting text")
                pages = load_pdf(pdf)

                st.write("Splitting into chunks")
                chunks = chunk_pages(pages)

                # Before the embeddings: if Ollama is down, nothing is stored
                st.write("Writing the welcome message")
                index = load_toc(pdf)
                welcome = summarize(pages, index)

                st.write("Computing embeddings")
                store_chunks(chunks, chat_id, name)

            except LSDatasheetError as error:
                state.errors.append(f"{name}: {error}")
                continue

        chat["documents"][name] = {"n_pages": len(pages), "n_chunks": len(chunks)}
        chat["messages"].append({"role": "assistant", "content": welcome, "sources": []})
        st.toast(f"{name} is ready", icon=":material/check_circle:")

    # A new key gives an empty uploader, so the same files are not processed again
    state.uploader_key += 1


def remove_document(name):
    """Take one PDF out of the active chat and out of the database."""
    state = st.session_state

    delete_document(state.active_chat, name)
    del get_active_chat()["documents"][name]


def add_message(message):
    """Append a message to the active chat; the first question becomes the chat title."""
    chat = get_active_chat()            #chat on screen
    chat["messages"].append(message)    # Save the message

    # First question becomes the title
    if chat["title"] == "New chat" and message["role"] == "user":

        title = message["content"]
        
        if len(title) > 30:
            title = title[:30] + "..."      # Takes only 30 char and then ...
        
        chat["title"] = title