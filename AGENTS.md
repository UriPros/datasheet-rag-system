# LSDatasheet — instructions for AI coding assistants

Shared by every member of the group, whatever assistant they use (Codex reads this file directly;
Claude Code reads it through `CLAUDE.md`). Change it by agreement and commit it like any other file.

## The project

Final project of Deep Learning & Neural Networks (La Salle, 2026/27). Submission: 2026-11-29.
A local Streamlit web app that does RAG over technical PDFs: upload a PDF, split it into chunks,
embed them, store them in a local vector database, and answer questions with a local LLM that
cites the pages it used. Full statement: `docs/LSDatasheet.pdf`. Read it before proposing designs.

## Hard rules from the statement (never break them)

- The LLM is open-weight and runs locally (Ollama). No commercial APIs (OpenAI, Anthropic, Google...).
- Embedding models are open source only. The vector database is stored locally.
- The backend (`rag/`) must work without the interface. `app.py` only calls it.
- Every chunk keeps its page number: answers cite pages and the evaluation computes Hit@k with them.
- Check that an upload is a real PDF and detect image-only PDFs. No OCR.
- If the retrieved chunks do not contain the answer, the app says so instead of inventing one.
- Every member must be able to explain and modify any part of the code in the interview.

## How to help us

- We are students and this project is graded, including an individual interview on the code.
  Explain the why of what you propose. Prefer guiding and small, reviewable changes over writing
  whole modules. When you do write code, keep it short and commented so we can explain it.
- Ask before adding a dependency, changing the structure or changing the data contracts below.
- Never commit or push. We do that ourselves.

## Setup and run

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
```

- Test a module on its own: `python -m rag.ingest docs/examples/74LS157.pdf`
- Run the app: `streamlit run app.py` (TODO)

## Structure

- `config.py`: every tunable parameter (chunk size, overlap, top-k, models, temperature, MAX_HISTORY).
  Never hard-code these elsewhere: in the interview we may have to change them on the spot.
- `rag/`: the pipeline, one module per stage, listed in the order they run (TODO).
  - `ingest.py`: validate the PDF and extract its text page by page.
  - `chunker.py`: split pages into chunks that keep their page number.
  - `vector_store.py`: embeddings, local vector database and search.
  - `summarizer.py`: welcome message covering the whole document.
  - `answerer.py`: answer from the retrieved chunks, or say the document does not say it.
  - `prompts.py`: every instruction text sent to the LLM (edit prompts here only).
  - `errors.py`: errors the user must see. All inherit from `LSDatasheetError`, so the
    interface can catch them with a single `except LSDatasheetError`.
- `app.py` + `ui/` (`state.py`, `styles.py`, `sidebar.py`, `upload.py`, `chat.py`): Streamlit frontend.
  Read `ui/ui-guide.md` before touching them: it has the agreed layout, code structure, states
  and an `app.py` template.
- `experiments/`: `compare_embeddings.py`, `compare_chunking.py`, `compare_llms.py`
  (experiments 1, 2 and 3; run in this order: each one keeps the winner of the previous one
  fixed), `metrics.py` (Hit@k), `data/questions.json` (benchmark), `results.md`.
- `rag/` has no `__init__.py`: it is a namespace package (Python 3.3+). `ui/` still has one
  (see Pending).
- `docs/`: statement; `docs/examples/`: test PDFs.

## Data contracts between modules

Agreed so that the frontend and the pipeline can be built in parallel. Do not change them silently.

| Function | Module | Returns |
|---|---|---|
| `load_pdf(path)` | `rag/ingest.py` | `[{"page": 1, "text": "..."}, ...]`, pages numbered from 1 |
| `chunk_pages(pages)` | `rag/chunker.py` | `[{"page": 3, "text": "..."}, ...]` |
| `index_chunks(chunks)` | `rag/vector_store.py` | nothing; stores the chunks in the vector database |
| `retrieve(question, k)` | `rag/vector_store.py` | the k most similar chunks, each with `page` and `text` |
| `answer(question, chunks, history)` | `rag/answerer.py` | `{"answer": "...", "pages": [3, 7]}` |
| `summarize(pages)` | `rag/summarizer.py` | the welcome message, covering the whole document |

## Pending

Agreed changes not done yet. Ask the other member before doing the ones that touch their files.

- [ ] Update the imports in `experiments/compare_embeddings.py` and `experiments/compare_llms.py`
      to the new `rag/` modules: `ingest.chunk_pages` -> `chunker.chunk_pages`,
      `retrieve.index_chunks` / `retrieve.retrieve` -> `vector_store.*`,
      `generate.answer` -> `answerer.answer`. Same for the `# TODO: replace with rag....`
      comments in `ui/upload.py` and `ui/chat.py`.
- [ ] Delete `ui/__init__.py`, so that `rag/` and `ui/` work the same way (namespace packages,
      not needed since Python 3.3). Check that `streamlit run app.py` still works afterwards.
- [ ] Optional: rename the experiments to `exp1_embeddings.py`, `exp2_chunking.py`,
      `exp3_llms.py` so their order is visible. `compare_llms.py` imports `compare_embeddings`:
      update that import too. Do it at least one day before the submission.
- [ ] Contract gaps to agree on:
      - Clear the vector database (or use one collection per document) before indexing a new
        PDF, so chunks from different PDFs never mix.
      - Give `chunk_pages` and `retrieve` optional parameters (chunk size, overlap, embedding
        model) with defaults from `config.py`, so experiments can vary them without editing it.
      - What `pages` contains when the model abstains (probably `[]`).
- [ ] Fill `CHUNK_SIZE`, `CHUNK_OVERLAP` and `EMBEDDING_MODEL` in `config.py` with the winners
      of experiments 1 and 2.
- [ ] Choose the optional features (at least 5 tokens) and write them here.
- [ ] Finish `README.md` (how to run the app) and `experiments/results.md` (tables, hardware,
      error analysis).

## Code conventions

- Python 3.12. Code, comments and docstrings in English.
- Every module and public function has a docstring. Comments explain why, not what.
  The statement asks us to explain some strategies in the code (summary strategy, chunking choice).
- Small functions, one responsibility each. Custom exceptions for errors the user must see.

## Git workflow

- `main` always works. Nobody commits to it directly.
- One branch per person: `oriol` and `Aleix`. Each works only on their own branch.
- Touch the other person's files only if they agree.
- Start of every session, from your own branch:
  1. On GitHub, review and merge the other member's open Pull Requests.
  2. `git fetch` and then `git merge origin/main`: your branch now has everything in `main`.
- When a piece works (a function, a screen): commit, push your own branch
  (`git push origin oriol` / `git push origin Aleix`, never `main`) and open a Pull Request
  from your branch to `main`. Small and frequent, never days of work at once.
