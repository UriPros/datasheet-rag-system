# Evaluation results

## Hardware

- Computer: MacBook Pro
- CPU / GPU: Apple M2 Pro (10-core CPU: 6 performance + 4 efficiency), integrated GPU (Metal)
- RAM: 16 GB (unified memory)
- Operating system: macOS 27.0.1
- Ollama version: 0.40.16

## Benchmark

13 own questions about `74LS157.pdf` (`experiments/data/questions.json`):
5 in English, 4 in Catalan and 4 in Spanish; 10 answerable and 3 that the document cannot answer.
Hit@k uses the 10 answerable ones; abstention uses the 3 others.

## 1. Embedding models

`python -m experiments.exp1_embeddings` (chunks of 200 words, overlap 40)

<!-- exp1 start -->
| Configuration            | Hit@3 | Hit@5 | Prepare a PDF (s) | Per question (s) |
|--------------------------|-------|-------|-------------------|------------------|
| all-MiniLM-L6-v2         | 0.80  | 1.00  | 0.04              | 0.007            |
| BAAI/bge-small-en-v1.5   | 0.80  | 1.00  | 0.07              | 0.009            |
| BAAI/bge-m3              | 0.90  | 1.00  | 0.54              | 0.026            |

| Configuration            | Hit@5 en | Hit@5 ca | Hit@5 es |
|--------------------------|----------|----------|----------|
| all-MiniLM-L6-v2         | 1.00     | 1.00     | 1.00     |
| BAAI/bge-small-en-v1.5   | 1.00     | 1.00     | 1.00     |
| BAAI/bge-m3              | 1.00     | 1.00     | 1.00     |

Missed questions:
- all-MiniLM-L6-v2: at 3 ['q07', 'q09'], at 5 []
- BAAI/bge-small-en-v1.5: at 3 ['q07', 'q08'], at 5 []
- BAAI/bge-m3: at 3 ['q07'], at 5 []
<!-- exp1 end -->

Winner: `BAAI/bge-m3`
Why: It has the best Hit@3 (0.90 vs 0.80) and it is multilingual, so students can ask in Catalan or Spanish. It is the slowest, but 0.026s per question is insignificant next to the seconds the LLM takes.

## 2. Chunking

`python -m experiments.exp2_chunking` (embedding model: winner of experiment 1)

<!-- exp2 start -->
| Configuration            | Hit@3 | Hit@5 | Prepare a PDF (s) | Per question (s) |
|--------------------------|-------|-------|-------------------|------------------|
| 100 words, overlap 20    | 0.90  | 1.00  | 0.57              | 0.028            |
| 200 words, overlap 40    | 0.90  | 1.00  | 0.52              | 0.027            |
| 400 words, overlap 80    | 1.00  | 1.00  | 0.40              | 0.024            |

| Configuration            | Hit@5 en | Hit@5 ca | Hit@5 es |
|--------------------------|----------|----------|----------|
| 100 words, overlap 20    | 1.00     | 1.00     | 1.00     |
| 200 words, overlap 40    | 1.00     | 1.00     | 1.00     |
| 400 words, overlap 80    | 1.00     | 1.00     | 1.00     |

Missed questions:
- 100 words, overlap 20: at 3 ['q07'], at 5 []
- 200 words, overlap 40: at 3 ['q07'], at 5 []
- 400 words, overlap 80: at 3 [], at 5 []
<!-- exp2 end -->

Winner: `200 words, overlap 40`
Why: 400 words only reaches Hit@3 = 1.00 because the whole document becomes 3 chunks (one per page), so any top 3 contains the right page. 100 and 200 words tie, so we keep 200, which gives each chunk more context.

## 3. Local LLMs

`python -m experiments.exp3_llms`, grade `experiments/data/exp3_answers.json`, then
`python -m experiments.exp3_llms score` (retrieval: winners of experiments 1 and 2)

<!-- exp3 start -->
| LLM                                                   | Accuracy | Abstention | Wrongly refused | Errors | Per answer (s) |
|-------------------------------------------------------|----------|------------|-----------------|--------|----------------|
| qwen3.5:4b-q4_K_M                                     | 0.75     | 100%       | 0 of 10         | 0      | 7.7            |
| ibm/granite4.1:3b                                     | 0.10     | 100%       | 9 of 10         | 0      | 3.8            |
| hf.co/mradermacher/salamandra-2b-instruct-GGUF:Q4_K_M | 0.40     | 0%         | 0 of 10         | 2      | 3.1            |
<!-- exp3 end -->

Winner: `qwen3.5:4b-q4_K_M`
Why: It has by far the best accuracy (0.75), declines all 3 unanswerable questions and never refuses an answerable one. It is the slowest (7.7 s per answer), but still usable. Granite also declines everything, but it refuses 9 of the 10 answerable questions too, so its 100% abstention is not a merit. Salamandra answers too briefly and never declines.

Notes on latency: "Per answer" includes the errors and the first answer of each model, which also loads it into memory (Qwen q01: 11.3 s vs about 7 s for the rest). "Prepare a PDF" in experiments 1 and 2 only covers extracting, chunking and embedding; in the app, preparing a PDF also writes the welcome summary with the LLM, which takes a few more seconds.

## Error analysis

<!-- which questions fail, at which stage (retrieval or LLM) and why -->
**Retrieval.** With 5 chunks, every configuration finds the right page for every question (Hit@5 = 1.00), so no LLM error comes from missing context. q07 ("static electricity") is the only question that misses the top 3: the question does not use the datasheet's word (ESD).

**Qwen.** q06: the fragment was right, but it swapped the Select logic (HIGH → I0 instead of LOW → I0). q08: it answered 20 mA instead of 16 mA, probably taken from the short-circuit current row (IOS = –20 mA) of the same table. q04: it added a wrong range for the military version.

**Granite.** It declines 9 of 10 answerable questions while knowing the answer (q10: "do not say anything else... beyond being a function generator"). It does not cite fragments, and answer() discards any answer without sources, so it fails at following the citation format, not at understanding the text.

**Salamandra.** Answers are too short or wrong (q05: "N", q09: "5"), q03 also confuses table rows (20 µA is the input current IIH). It invents fragment numbers (in a test it cited [1, 2, 74, 16] with only fragment 1 given); answer() keeps only the real ones. In q06 it never closed the JSON and hit the token limit. It never declines: q13 says "Not Found" but cites a fragment, so the app would show it as an answer.

**Limits.** The benchmark is one 3-page PDF and 13 questions: one question changes Hit@3 by 0.10, so differences between configurations are small and should be confirmed with longer datasheets.