# LSDatasheet — instructions for AI coding assistants

Shared with the group on GitHub (removed before the submission). Codex reads it directly;
Claude Code reads it through `CLAUDE.md`.

## The project

Final project of Deep Learning & Neural Networks (La Salle, 2026/27). Submission: 2026-11-29.
Group: Oriol Pros and Aleix Catà. Since 2026-11-27 Oriol finishes the project on his own,
including `ui/` and the experiments.

A local Streamlit web app that does RAG over technical PDFs: upload PDFs, split them into chunks,
embed them, store them in a local vector database, and answer questions with a local LLM that
cites the pages it used. Full statement: `docs/LSDatasheet.pdf`. Read it before proposing designs.

## Hard rules from the statement (never break them)

- The LLM is open-weight and runs locally (Ollama). No commercial APIs (OpenAI, Anthropic, Google...).
- Embedding models are open source only. The vector database is stored locally.
- The backend (`rag/`) must work without the interface. `app.py` and `ui/` only call it.
- Every chunk keeps its page number: answers cite pages and the evaluation computes Hit@k with them.
- Check that an upload is a real PDF and detect image-only PDFs. No OCR.
- If the retrieved chunks do not contain the answer, the app says so instead of inventing one.
- Every member must be able to explain and modify any part of the code in the interview.

## How to help (Oriol's preferences)

- This is graded, with an individual interview on the code. Explain the why of every change.
- One idea at a time, with a concrete example and a short question to check it was understood.
  Base version first, optionals at the end. No side topics.
- Give the code in the chat. For an existing function, only the lines that change (before → after,
  and where they go), never the whole function. Whole files only for new files. Oriol pastes it himself.
  Do not edit project files unless he asks for it.
- Do not run tests or scripts unless he asks for it.
- Code style like `rag/chunker.py`: no type hints in `rag/`, one thing per line, clear loops,
  few and short comments, example values in comments (`# [3, 2, 3]`), no extra helpers.
- User-facing sentences are written by the LLM (football commentator style). Exceptions: error
  messages, warnings and short interface labels.
- Ask before adding a dependency, changing the structure or changing the data contracts below.
- Never commit or push. Oriol does that himself.

## Setup and run

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
```

- Run the app: `streamlit run app.py`
- Test a module on its own: `python -m rag.ingest docs/examples/74LS157.pdf`

## Current state (2026-11-27)

- `rag/`: finished and tested end to end with `qwen3.5:4b-q4_K_M`.
- `ui/`: finished. Multi-chat like Claude/ChatGPT (`MAX_CHATS`), up to `MAX_DOCUMENTS` PDFs per
  chat, one question searches all the PDFs of the chat, cited sources per document and page.
- Optional features: 5 tokens done (compare documents 4 + conversation memory 1). More tokens
  (e.g. hybrid search) only if agreed with Aleix after the experiments.
- `README.md`: written, including the optional-features table.
- `experiments/`: rewritten from scratch on 2026-11-28 (code written, not run yet). The benchmark
  has 13 questions (en/ca/es, 3 unanswerable).

## Structure

- `config.py`: every tunable parameter (CHUNK_SIZE, CHUNK_OVERLAP, EMBEDDING_MODEL, TOP_K,
  MAX_DOCUMENTS, MAX_CHATS, LLM_MODEL, TEMPERATURE, MAX_HISTORY, SUMMARY_BLOCK_WORDS).
  Never hard-code these elsewhere: in the interview we may have to change them on the spot.
- `rag/`: the pipeline, one module per stage, in the order they run.
  - `ingest.py`: validate the PDF, extract its text page by page, and read its table of contents.
  - `chunker.py`: split pages into chunks that keep their page number.
  - `vector_store.py`: embeddings, Chroma and search. One collection per chat and PDF
    (`chat-1-74LS157-pdf`); the limit of PDFs is counted per chat.
  - `summarizer.py`: welcome message (table of contents if there is one, map-reduce if not).
  - `answerer.py`: sends the last MAX_HISTORY messages and the numbered chunks; the LLM cites
    fragment numbers and the code keeps only real ones.
  - `llm.py`: the prompts, the answer format and `ask_llm()`, the only function that calls Ollama.
  - `errors.py`: errors the user must see, all inheriting from `LSDatasheetError`.
- `app.py`: page setup, CSS, `init_state()`, then `render_sidebar()` and `render_chat()`.
- `ui/`:
  - `state.py`: every action on the chats (new, open, delete, add/remove PDFs, add messages).
    The only UI file that changes `st.session_state` or calls `vector_store` to change it.
  - `sidebar.py`: draws the list of chats (New chat, open, delete with confirmation dialog).
  - `chat.py`: draws the active chat (home screen, header with PDF chips and Add PDF, messages,
    sources, question box blocked while the chat has no PDF).
  - `styles.py`: custom CSS (chat bubbles). Theme colours in `.streamlit/config.toml`.
- `experiments/`: run from the project root with `python -m experiments.<file>`.
  - `common.py`: what the three experiments share (questions, `LANGUAGES`, `hit_at_k`,
    indexing the PDFs, the retrieval run and the tables of experiments 1 and 2).
  - `exp1_embeddings.py`, `exp2_chunking.py`, `exp3_llms.py`: experiments 1, 2 and 3, in this
    order (each keeps the winner of the previous one fixed, read from `config.py`). They import
    from `common.py` and `rag/`, never from each other. Imports are `from rag.x import y`.
  - `exp3_llms.py` has two steps: collect answers into `data/exp3_answers.json`, grade them by
    hand, then `score`.
  - `data/questions.json`: 13 benchmark questions with `id`, `document`, `language`, `question`,
    `answerable`, `expected_answer` (same language as the question), `expected_pages`.
  - `results.md`: tables of the three experiments, hardware and error analysis.
- `docs/`: statement, `examples/` (test PDFs), `img/` (logos).
- `rag/` and `ui/` have no `__init__.py` (namespace packages).

## Data contracts between modules

| Function | Module | Returns |
|---|---|---|
| `load_pdf(source)` | `rag/ingest.py` | `[{"page": 1, "text": "..."}, ...]`, pages numbered from 1; `source` is a path or bytes |
| `load_toc(source)` | `rag/ingest.py` | titles of the table of contents (levels 1-2), or `None` |
| `chunk_pages(pages, size, overlap)` | `rag/chunker.py` | `[{"page": 3, "text": "..."}, ...]` |
| `store_chunks(chunks, chat_id, doc_name, model_name)` | `rag/vector_store.py` | nothing; stores the chunks in the collection of that chat and PDF |
| `retrieve_chunks(question, chat_id, doc_name, k)` | `rag/vector_store.py` | the k most similar chunks, each with `doc`, `page` and `text` |
| `delete_document(chat_id, doc_name)` / `delete_chat(chat_id)` / `clear_all()` | `rag/vector_store.py` | nothing; removes one PDF / one chat / everything |
| `answer(question, chunks, history, model, temperature)` | `rag/answerer.py` | `{"answer": "...", "sources": [cited chunks]}`; `sources` is `[]` when the documents do not say it |
| `summarize(pages, toc)` | `rag/summarizer.py` | the welcome message, covering the whole document |

## Pending

- [x] Rewrite the experiments from scratch (`common.py` + `exp1/2/3`), 13-question benchmark.
- [ ] Run experiment 1: all-MiniLM-L6-v2 (small, fast) vs BAAI/bge-small-en-v1.5 (retrieval)
      vs BAAI/bge-m3 (multilingual). Then put the winner in `EMBEDDING_MODEL`.
- [ ] Run experiment 2: chunks of 100/200/400 words (overlap 20%). Then put the winner in
      `CHUNK_SIZE` and `CHUNK_OVERLAP`.
- [ ] Experiment 3: `qwen3.5:4b-q4_K_M` vs `ibm/granite4.1:3b` vs `lfm3:1.7b`, all with
      `think=False`. `lfm3` does not accept `format=` (error 501): `answer()` always sends it,
      so `rag/` needs a change before lfm3 can answer (until then its answers are saved as errors).
      Metrics: accuracy, abstention, latency (Hit@k does not depend on the LLM).
- [ ] Update the comment of `LLM_MODEL` in `config.py` (it still says "vs qwen3.5:9b").
- [x] Optional features: 5 tokens (compare two documents 4, conversation memory 1).
- [ ] Finish `experiments/results.md` (tables, hardware, error analysis). Known error for the
      analysis: "How many GPIO pins does the ESP32 have?" is answered as not found because the
      retrieved chunks do not contain it (embedding model / chunk size).

## Code conventions

- Python 3.12. Code, comments and docstrings in English.
- Every module and public function has a docstring. Comments explain why, not what.
  The statement asks us to explain some strategies in the code (summary strategy, chunking choice).
- Small functions, one responsibility each. Custom exceptions for errors the user must see.

## Git workflow

- `main` always works. Nobody commits to it directly.
- Oriol works on the branch `oriol`: commit, `git push origin oriol` and open a Pull Request to
  `main`. Small and frequent commits.
- Local only, never committed: `other project/`, `.vscode/`, `.claude/`.
- Before the submission: remove `AGENTS.md` and `CLAUDE.md` from the repository.
