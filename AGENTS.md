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
- `rag/`: the pipeline, one module per stage.
  - `ingest.py`: PDF -> pages -> chunks.
  - `retrieve.py`: embeddings, vector database, search (TODO).
  - `generate.py`: prompts, answers, welcome summary (TODO).
- `app.py` + `ui/`: Streamlit frontend (TODO). Read `docs/ui-guide.md` before touching them:
  it has the agreed layout, code structure, states and an `app.py` template.
- `experiments/`: benchmark questions, Hit@k script, experiments 1-3 (TODO).
- `docs/`: statement; `docs/examples/`: test PDFs.

## Data contracts between modules

Agreed so that the frontend and the pipeline can be built in parallel. Do not change them silently.

| Function | Module | Returns |
|---|---|---|
| `load_pdf(path)` | `rag/ingest.py` | `[{"page": 1, "text": "..."}, ...]`, pages numbered from 1 |
| `chunk_pages(pages)` | `rag/ingest.py` | `[{"page": 3, "text": "..."}, ...]` |
| `index_chunks(chunks)` | `rag/retrieve.py` | nothing; stores the chunks in the vector database |
| `retrieve(question, k)` | `rag/retrieve.py` | the k most similar chunks, each with `page` and `text` |
| `answer(question, chunks, history)` | `rag/generate.py` | `{"answer": "...", "pages": [3, 7]}` |
| `summarize(pages)` | `rag/generate.py` | the welcome message, covering the whole document |

## Code conventions

- Python 3.12. Code, comments and docstrings in English.
- Every module and public function has a docstring. Comments explain why, not what.
  The statement asks us to explain some strategies in the code (summary strategy, chunking choice).
- Small functions, one responsibility each. Custom exceptions for errors the user must see.

## Who works on what

- Oriol: the pipeline in `rag/`.
- Aleix: `app.py` and the benchmark in `experiments/`.
- Touch the other person's files only if they agree. `git pull` before starting.

## Git workflow

- `main` always works. Nobody commits to it directly.
- One branch per person: `oriol` and `aleix`. Each works only on their own branch.
- Every time, before editing, bring `main` into your branch:
  - Oriol: `git switch main && git pull && git switch oriol && git merge main`
  - Aleix: `git switch main && git pull && git switch aleix && git merge main`
- As soon as a piece works (a function, a screen), open a Pull Request from your branch to `main`;
  the other member reads it and merges it. Small and frequent merges, never days of work at once.
