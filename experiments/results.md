# Evaluation results

## Hardware

- Computer: MacBook Pro
- CPU / GPU: Apple M2 Pro (10-core CPU: 6 performance + 4 efficiency), integrated GPU (Metal)
- RAM: 16 GB (unified memory)
- Operating system: macOS 27.0.1
- Ollama version: 0.40.16

All the experiments were run on this computer (Oriol's), one after the other, so the latencies can be compared between configurations.

## Benchmark

13 own questions about `74LS157.pdf` (`experiments/data/questions.json`):
5 in English, 4 in Catalan and 4 in Spanish; 10 answerable and 3 that the document cannot answer.
Hit@k uses the 10 answerable ones; abstention uses the 3 others.

## How the metrics are computed

- Hit@k: a question counts as a hit if one of the first k chunks is on one of its expected pages. Only the 10 answerable questions are used, because the other 3 have no correct page.
- Accuracy: we graded every answer by hand with `expected_answer`: 1 if it is correct, 0.5 if it is correct but incomplete or adds something wrong, 0 if it is wrong or refused.
- Abstention: an answer counts as declined when it does not cite any real fragment, because in that case the app shows the not-found sentence.
- Latency: measured with `time.perf_counter()`.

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

Languages: all-MiniLM-L6-v2 is only trained in English, but it also gets Hit@5 = 1.00 in Catalan and Spanish. Many words of the questions are the same in every language (74LS157, VCC, GND, pin numbers), and with 3 pages the right page is almost always in the top 5. So with this benchmark we cannot see the advantage of a multilingual model. We still chose bge-m3 because it is the only one of the three trained in Catalan and Spanish, and on this PDF it only takes 0.5 s more to prepare.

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

We compared three small local LLMs:
- qwen3.5:4b-q4_K_M: the biggest one (4B), a general model that follows instructions well.
- ibm/granite4.1:3b: a 3B model for business and technical tasks.
- salamandra-2b-instruct: made by the Barcelona Supercomputing Center, with a lot of Catalan and Spanish in its training data. We added it because it is a local model from Barcelona, and our benchmark has questions in Catalan and Spanish.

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


Accuracy per language (number of questions in brackets):

| LLM | en (4) | ca (3) | es (3) |
|---|---|---|---|
| qwen3.5:4b-q4_K_M | 0.88 | 0.67 | 0.67 |
| ibm/granite4.1:3b | 0.00 | 0.00 | 0.33 |
| salamandra-2b-instruct | 0.50 | 0.67 | 0.00 |

There are only 3 or 4 questions per language, so one question changes the score by 0.25 or more. These differences are not significant.

q07 is the only question where the right chunk is not in the top 3. Qwen still answers it correctly because it receives 5 chunks, which is why we use TOP_K = 5 and not 3. In 8 of its 10 answers, Qwen only cites expected pages.

Latency: "Per answer" includes the errors and the first answer of each model, which also loads it into memory (Qwen q01: 11.3 s vs about 7 s for the rest). "Prepare a PDF" in experiments 1 and 2 only covers extracting, chunking and embedding; in the app, preparing a PDF also writes the welcome summary with the LLM, which takes a few more seconds.

## Error analysis

### Retrieval

With 5 chunks, every configuration finds the right page for every question (Hit@5 = 1.00), so no LLM error comes from missing context. q07 ("static electricity") is the only question that misses the top 3: the question does not use the datasheet's word (ESD).

### Qwen

q06: the fragment was right, but it swapped the Select logic (HIGH → I0 instead of LOW → I0). q08: it answered 20 mA instead of 16 mA, probably taken from the short-circuit current row (IOS = –20 mA) of the same table. q04: it added a wrong range for the military version.

The three errors come from tables: q04 and q08 from the electrical characteristics, q06 from the truth table. PyMuPDF extracts each table row as one line of numbers, so the columns get mixed. For example, the supply voltage row becomes "VCC Supply Voltage 54 74 4.5 4.75 5.0 5.0 5.5 5.25 V", and the model cannot know which values are for the 74 version. Table-aware processing (optional feature 5) would fix this, but we did not implement it.

### Granite

It declines 9 of 10 answerable questions while knowing the answer (q10: "do not say anything else... beyond being a function generator"). It does not cite fragments, and answer() discards any answer without sources. The problem is the citation format: it understands the text.

### Salamandra

Answers are too short or wrong (q05: "N", q09: "5"), q03 also confuses table rows (20 µA is the input current IIH). It invents fragment numbers (in a test it cited [1, 2, 74, 16] with only fragment 1 given); answer() keeps only the real ones. In q06 it never closed the JSON and hit the token limit. It never declines: q13 says "Not Found" but cites a fragment, so the app would show it as an answer.

### Limits

The benchmark is one 3-page PDF and 13 questions: one question changes Hit@3 by 0.10, so differences between configurations are small and should be confirmed with longer datasheets.

## Conclusions

- With TOP_K = 5, every configuration finds the right page, so in this benchmark the errors do not come from retrieval. They come from the LLM reading tables that lost their columns.
- Final setup (in `config.py`): BAAI/bge-m3, chunks of 200 words with overlap 40, and qwen3.5:4b-q4_K_M.
- To see real differences between embedding models and chunk sizes we would need a long datasheet. In the app, "How many GPIO pins does the ESP32 have?" is answered as not found because the right chunk is not retrieved.