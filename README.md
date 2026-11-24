# LSDatasheet

LSDatasheet is a local Streamlit app for asking questions about technical PDFs and finding the pages that support each answer.

## Development setup

With [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/) installed, run:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
ollama pull qwen3.5:4b-q4_K_M
```

## Application

The Streamlit interface and RAG pipeline are scaffolded. Once they are implemented, run `streamlit run app.py` from the repository root. Model and retrieval settings live in `config.py`.

## Evaluation

The benchmark questions and experiment scripts live in `experiments/`. Record the hardware, metrics, and error analysis in `experiments/results.md`.

See [the assignment statement](docs/LSDatasheet.pdf) for the full requirements.
