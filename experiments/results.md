# Evaluation results

## Hardware

## 1. Embedding model comparison

With ingestion and retrieval available, run from the repository root:

```sh
python -m experiments.compare_embeddings --model "$MODEL" --chunk-size "$SIZE" --chunk-overlap "$OVERLAP"
```

Run once per candidate model with the same chunk size and overlap. Cache the
models before timing. The runner uses a fresh temporary database each time and
reports document preparation time separately from mean question retrieval time.

## 2. Chunking comparison

Repeat the same command with the winning embedding model and different chunk
sizes or overlaps. Compare both Hit@3 and Hit@5.

## 3. Local LLM comparison

Set the winning embedding model, chunk size and overlap from experiments 1
and 2 in `config.py`. Run this once for each downloaded Ollama model, using a
different output file each time:

```sh
python -m experiments.compare_llms run --model "$LLM" --output trial.json
```

Open the output file. For every answer, set `abstained` to
`true` if the model declined to answer, or `false` otherwise. For answerable
questions, set `grade` to `1` for correct, `0.5` for partially correct, or
`0` for wrong. Leave `grade` as `null` for unanswerable questions.

```sh
python -m experiments.compare_llms score trial.json
```

Answer time includes retrieval and generation. Document preparation is logged
separately. Use the same Ollama warm-up procedure for both models.

## Error analysis
