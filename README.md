<p align="center"><img src="docs/img/logotype.png" alt="LSDatasheet" width="320"></p>

# LSDatasheet

LSDatasheet is a local web app to chat with technical PDFs. You upload a datasheet, ask questions, and every answer says which pages it comes from. If the PDF does not say it, the app says so instead of inventing an answer.

![LSDatasheet answering a question about the Attention paper, with the cited pages](docs/img/screenshot.png)

Everything runs on your computer. The LLM runs with Ollama, the embedding model is open source, and the vector database is stored on disk.

Final project of Deep Learning & Neural Networks, La Salle URL, 2026/27.
Oriol Pros and Aleix Catà.

## Features

- Several chats, like in Claude or ChatGPT. You create, open and delete them from the sidebar, and each chat has its own PDFs and messages.
- Up to 3 PDFs per chat. One question searches all the PDFs of the chat, so you can ask about one of them or compare them ("compare the supply voltage of both chips").
- A welcome summary of the whole document when a PDF is ready.
- Cited sources. Every answer shows the document and page of each fragment it used, and you can open their text.
- If the retrieved chunks do not contain the answer, the bot says the documents do not say it.
- Clear errors when the file is not a PDF, when the PDF has no text (a scanned PDF), or when Ollama is not running.
- Answers written like a football radio commentator, but every number and fact stays as in the PDF.

## Installation

You need Python 3.12, [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/).

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
```

The first time you upload a PDF, the embedding model (`BAAI/bge-m3`, about 2.3 GB) is downloaded from Hugging Face, so you need internet once and the first PDF takes a few minutes. After that, everything works offline.

## Running the app

Start Ollama (skip this if the Ollama app is already open), then run the app from the project folder in another terminal:

```bash
ollama serve
```

```bash
python -m streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Configuration

Every parameter lives in `config.py`:

| Parameter | Value | What it controls |
|---|---|---|
| `MAX_CHATS` | 3 | Conversations open at the same time |
| `MAX_DOCUMENTS` | 3 | PDFs per conversation |
| `TOP_K` | 5 | Chunks retrieved from each PDF for every question |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 200 / 40 | Chunk size and overlap, in words |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | Model that turns text into vectors (multilingual) |
| `LLM_MODEL` | `qwen3.5:4b-q4_K_M` | Local LLM that writes the answers |
| `TEMPERATURE` | 0.1 | Randomness of the LLM |
| `MAX_HISTORY` | 5 | Previous messages the LLM receives (conversation memory) |
| `SUMMARY_BLOCK_WORDS` | 1000 | Words per block in the welcome summary |

The prompts live in `rag/llm.py`, in one place, so they are easy to edit.

## Project structure

```
app.py              entry point: page setup, then sidebar and chat
config.py           every tunable parameter
rag/                the pipeline (works without the interface)
  ingest.py         checks the PDF and extracts the text page by page
  chunker.py        splits pages into chunks that keep their page number
  vector_store.py   embeddings, Chroma database and search
  summarizer.py     welcome summary of the whole document
  answerer.py       answers from the chunks and checks the cited sources
  llm.py            prompts and the only function that calls Ollama
  errors.py         errors the user must see
ui/                 the Streamlit interface
  state.py          everything the app can do with the chats
  sidebar.py        draws the list of chats
  chat.py           draws the active chat
  styles.py         custom CSS
experiments/        evaluation scripts, benchmark and results
docs/               assignment statement, example PDFs and logos
```

The backend (`rag/`) does not import Streamlit, so it also works without the interface.

## How it works

### Preparing a PDF

The text is extracted page by page with PyMuPDF. Each page is split into chunks of `CHUNK_SIZE` words that share `CHUNK_OVERLAP` words with the next one. A chunk never crosses a page, so every chunk has exactly one page number. Each chunk is turned into a vector and stored in Chroma.

### One collection per chat and PDF

Each PDF of each chat gets its own Chroma collection, named after the chat and the file (`chat-1-74LS157-pdf`). Two chats can hold the same PDF without mixing, and deleting a chat only deletes its own collections. The database is emptied every time the app starts.

### Welcome summary

A long datasheet does not fit in the LLM context, so:
- if the PDF has a table of contents, the summary is written from its titles, in one call;
- if not, the text is cut into blocks of `SUMMARY_BLOCK_WORDS` words, each block is summarised, and the welcome message is written from those summaries (map-reduce).

### Answering a question

The question is turned into a vector with the same embedding model. The app retrieves the `TOP_K` most similar chunks from each PDF of the chat, so no PDF is left out. The chunks are numbered and sent to the LLM with the question:

```
[1] 74LS157.pdf, page 2: Supply voltage 4.75 V to 5.25 V ...
[2] ESP32 Datasheet.pdf, page 19: ...
Question: Compare the supply voltage of both chips.
```

The LLM replies in JSON with the answer, the numbers of the fragments it used, and a sentence for when the documents do not say it. The code keeps only the numbers of real fragments. If none is left, the app shows the "not found" sentence.

## Optional features

| Optional | Tokens | Status |
|---|---|---|
| 6. Compare two documents | 4 | Done: up to `MAX_DOCUMENTS` PDFs per chat, one question searches all of them |
| 2. Conversation memory | 1 | Done: the LLM receives the last `MAX_HISTORY` messages, so follow-up questions work |

## Evaluation

The benchmark has 13 own questions about `74LS157.pdf` (in English, Catalan and Spanish, 3 of them unanswerable), in `experiments/data/questions.json`. Three experiments, in this order, change one thing at a time:

1. Embedding models (Hit@3, Hit@5, latency): winner `BAAI/bge-m3`.
2. Chunking configurations (Hit@3, Hit@5): winner 200 words with an overlap of 40.
3. Local LLMs (accuracy, abstention, latency): winner `qwen3.5:4b-q4_K_M`.

Each experiment reads the winners of the previous ones from `config.py`. Results, hardware and error analysis are in [experiments/results.md](experiments/results.md).

To reproduce them, start Ollama, pull the other two LLMs and run from the project root:

```bash
ollama pull ibm/granite4.1:3b
ollama pull hf.co/mradermacher/salamandra-2b-instruct-GGUF:Q4_K_M
python -m experiments.exp1_embeddings
python -m experiments.exp2_chunking
python -m experiments.exp3_llms
python -m experiments.exp3_llms score
```

Experiments 1 and 2 write their tables into `results.md` automatically. Experiment 3 has two steps: the first saves the answers in `experiments/data/exp3_answers.json`, where each answer is graded by hand (1, 0.5 or 0); then `score` computes the table and writes it into `results.md`. The first step does not overwrite an existing answers file, so delete it to run again.

## Use of AI tools

We used AI assistants during development, as the statement allows: Claude Code (Anthropic) and Codex (OpenAI).

We used them to:
- explain concepts (RAG, embeddings, Chroma, Streamlit reruns) before writing each part;
- discuss the design before coding it (the data contracts, one collection per chat and PDF, numbered fragments for the citations);
- write first versions of functions, which we then read, changed and tested;
- review our code and find bugs;
- design the logo.

The LLM inside the app does not use any commercial API. It is an open-weight model (`qwen3.5:4b-q4_K_M`) running locally with Ollama, as Section 2 of the statement requires.

See [the assignment statement](docs/LSDatasheet.pdf) for the full requirements.
