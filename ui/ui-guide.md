# UI guide for `app.py`

How the Streamlit interface is structured and how it behaves. Read this before working on `app.py`.
Agreed by the group on 2026-11-24. It does not decide the visual style (colours, fonts, theme):
that is still open. Functionality is graded, looks are not.

## What the interface must cover (statement, section 3.1)

- Upload a PDF; clear message if it is not a PDF or has no extractable text.
- Welcome message summarising the whole document when it is ready.
- Chat with the full history always visible, messaging-app style (user on the right).
- Every answer shows the pages it used and lets the user read the chunks (expandable).
- Optional 1 (1 token): temperature slider, answer language and answer style selectors.

## Layout

```
┌──────────────── sidebar ────────────────┬──────────────────── main ────────────────────┐
│ LSDatasheet (logo + name)               │ Chat with <file>.pdf             New chat    │
│ [ file uploader: drop a PDF ]           │                                              │
│ ┌ document card ──────────────────────┐ │ (bot)  Welcome to LSDatasheet. This document │
│ │ <file>.pdf                          │ │        covers ...                            │
│ │ Pages 412     Chunks 1,860          │ │                       Quants bits té el      │
│ │ Ready                               │ │                       Timer1?  (user)        │
│ └─────────────────────────────────────┘ │ (bot)  El Timer1 és de 16 bits ...           │
│ Settings (expander, optional 1)         │        [p. 131] [p. 133]                     │
│   Temperature · Language · Style        │        > Show sources (3 chunks)             │
│                                         │                                              │
│ Local · <LLM_MODEL from config.py>      │ [ Ask about this document              ➤ ]   │
└─────────────────────────────────────────┴──────────────────────────────────────────────┘
```

## Code structure (template)

Same organisation as Oriol's Machine Learning Project app (`app_ml.py`): a short entry point that runs the
sections in a fixed order, and the UI pieces in their own modules (Project's `Navegation/` becomes
`ui/`, its `Logic/` becomes `rag/`). Reuse the organisation, not the code.

```
app.py            entry point: the sections below, in this order, and nothing else
ui/
  __init__.py
  state.py        init_state(): default values in st.session_state
  styles.py       CHAT_CSS: custom CSS, if any (visual style still to be decided)
  sidebar.py      render_sidebar() -> uploaded file: logo, uploader, document card, settings, about
  upload.py       process_upload(file): temp file, st.status, errors, calls rag/
  chat.py         render_chat(), render_empty_state(): history, sources, chat input
```

Template for `app.py` (fill the TODOs; keep each section a call to a `ui/` function):

```python
"""Streamlit entry point of LSDatasheet.

Runs the interface sections in a fixed order. All PDF, embedding and LLM logic lives in rag/;
all interface pieces live in ui/.
"""
import streamlit as st

from ui.chat import render_chat, render_empty_state
from ui.sidebar import render_sidebar
from ui.state import init_state
from ui.styles import CHAT_CSS
from ui.upload import process_upload

# 1. Page configuration
st.set_page_config(page_title="LSDatasheet", page_icon=":material/description:", layout="wide")
# TODO: st.logo(...) once there is a logo in docs/ or assets/

# 2. Styles (visual style still to be decided)
st.markdown(CHAT_CSS, unsafe_allow_html=True)

# 3. Session state
init_state()

# 4. Sidebar: uploader, document card, settings, about
uploaded = render_sidebar()

# 5. Prepare a newly uploaded document (only once per file)
if uploaded is not None and uploaded.name != st.session_state.doc_name:
    process_upload(uploaded)

# 6. Main area
if st.session_state.doc_ready:
    render_chat()
else:
    render_empty_state()
```

Each `ui/` function gets a docstring saying what it shows and which `st.session_state` keys it
reads or writes. Until `rag/` is ready, `upload.py` and `chat.py` call fake functions with the
contract's return format.

## States

| State | What the user sees |
|---|---|
| No document | Empty state in the main area: one line inviting to upload a PDF. Chat input hidden or disabled. |
| Processing | `st.status` with the pipeline steps: "Extracting text", "Splitting into chunks", "Computing embeddings", "Writing the summary". |
| Ready | `st.toast("Document ready")`, metrics in the document card, welcome message as the first chat message. |
| Not a PDF | `st.error("That file isn't a valid PDF. Try another one.")` (catch `NotAPDFError`). |
| No text | `st.error("This PDF has no text to read (it looks scanned). Try a PDF with selectable text.")` (catch `NoTextError`). |

## Components to use

- `st.set_page_config(page_title="LSDatasheet", page_icon=..., layout="wide")` and `st.logo`.
- `st.file_uploader(type="pdf")` in the sidebar. Streamlit gives bytes, `load_pdf` expects a path:
  save the upload to a temporary file first (`tempfile`), do not change the contract.
- `st.metric` for pages and chunks; `st.status` while processing; `st.toast` when ready.
- `st.chat_message` for each message, `st.chat_input` for the question.
- `st.expander("Show sources")` under each answer, listing each chunk's page and text.

## Visual style

Not decided yet (colours, fonts, theme, CSS). Decide it as a group and add it here.

## State in `st.session_state`

- `messages`: list of `{"role": "user" | "assistant", "content": str, "pages": list[int], "chunks": list[dict]}`.
- `doc_name`, `doc_ready`, `n_pages`, `n_chunks`.
- Reset `messages` when a new PDF is uploaded or "New chat" is pressed.

## Rules

- `app.py` only calls the functions in the data contracts (`AGENTS.md`); no PDF, embedding or LLM
  logic inside it. Until the pipeline exists, use fake functions with the same return format,
  marked `# TODO: replace with rag.<module>`.
- UI copy in English.
- LSDatasheet is a single chat page: no page navigation buttons.
