"""Experiment 3: compare local LLMs with the best retrieval setup fixed.

Retrieval uses EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP and TOP_K from config.py: set them
to the winners of experiments 1 and 2 first. The chunks of each question are retrieved once
and given to every LLM, so only the LLM changes.
Accuracy is graded by hand, so the experiment has two steps:
1. python -m experiments.exp3_llms
   Asks every question to every LLM and saves the answers in ANSWERS_FILE.
   'abstained' is filled automatically (the answer cites no fragment); 'grade' is left empty.
2. Open ANSWERS_FILE, set 'grade' to 1, 0.5 or 0 for every answerable question, then run
   python -m experiments.exp3_llms score
   It prints accuracy, abstention, wrongly refused questions and the mean time per answer.
"""

import io
import json
import os
import sys
import time
from statistics import mean
from contextlib import redirect_stdout

from config import CHUNK_OVERLAP, CHUNK_SIZE, EMBEDDING_MODEL, TEMPERATURE, TOP_K
from experiments.common import index_documents, load_questions, save_tables
from rag.answerer import answer
from rag.errors import LLMError
from rag.vector_store import delete_chat, retrieve_chunks

LLMS = [
    "qwen3.5:4b-q4_K_M",
    "ibm/granite4.1:3b",
    "hf.co/mradermacher/salamandra-2b-instruct-GGUF:Q4_K_M",    # from the Barcelona Supercomputing Center
]

CHAT_ID = "exp3"
ANSWERS_FILE = "experiments/data/exp3_answers.json"


def collect_answers():
    """Ask every question to every LLM and save the answers to grade them by hand."""

    # Never overwrite answers that may already be graded
    if os.path.exists(ANSWERS_FILE):
        print(f"{ANSWERS_FILE} already exists. Rename or delete it to run again.")
        return

    questions = load_questions()

    # The same chunks for every LLM, so they are retrieved only once
    index_documents(questions, CHAT_ID, EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP)
    
    chunks_by_question = {}
    for question in questions:
        chunks = retrieve_chunks(question["question"], CHAT_ID, question["document"], TOP_K)
        chunks_by_question[question["id"]] = chunks
    
    delete_chat(CHAT_ID)

    answers = []
    for llm in LLMS:
        print(f"Running {llm}...")

        for question in questions:
            chunks = chunks_by_question[question["id"]]

            error = None
            start = time.perf_counter()

            try:
                result = answer(question["question"], chunks, [], llm, TEMPERATURE)
            except (LLMError, ValueError) as exception:
                # LLMError: Ollama refused the call. ValueError: the reply was not valid JSON
                error = str(exception)
                print(f"  {question['id']}: {error}")
                result = {"answer": "", "sources": []}
                
            seconds = time.perf_counter() - start

            cited_pages = []
            for chunk in result["sources"]:
                cited_pages.append(chunk["page"])

            retrieved_pages = []
            for chunk in chunks:
                retrieved_pages.append(chunk["page"])

            answers.append({
                "llm": llm,
                "id": question["id"],
                "language": question["language"],
                "question": question["question"],
                "answerable": question["answerable"],
                "expected_answer": question["expected_answer"],
                "expected_pages": question["expected_pages"],
                "answer": result["answer"],
                "cited_pages": cited_pages,          # [2, 3]
                "retrieved_pages": retrieved_pages,  # [2, 1, 3, 2, 1]
                "seconds": seconds,
                "error": error,
                # answer() returns no sources when the documents do not say it
                "abstained": error is None and len(result["sources"]) == 0,
                "grade": None,
            })

    with open(ANSWERS_FILE, "w", encoding="utf-8") as file:
        json.dump(answers, file, indent=2, ensure_ascii=False)

    print(f"Saved {len(answers)} answers in {ANSWERS_FILE}. Grade them, then run with 'score'.")


def score_answers():
    """Read the graded answers and print accuracy, abstention and latency per LLM."""

    with open(ANSWERS_FILE, encoding="utf-8") as file:
        answers = json.load(file)

    # A missing grade would make the accuracy wrong, so stop and say which one is missing
    for item in answers:
        if item["answerable"] and item["grade"] is None:
            print(f"Missing grade: {item['llm']} {item['id']}. Set it to 1, 0.5 or 0.")
            return

    print(f"| {'LLM':<53} | Accuracy | Abstention | Wrongly refused | Errors | Per answer (s) |")
    print(f"|{'-' * 55}|----------|------------|-----------------|--------|----------------|")
    for llm in LLMS:
        answerable = []
        unanswerable = []

        for item in answers:

            if item["llm"] != llm:
                continue

            if item["answerable"]:
                answerable.append(item)
            else:
                unanswerable.append(item)


        accuracy = mean([item["grade"] for item in answerable])
        abstention = mean([item["abstained"] for item in unanswerable])
        wrongly_refused = sum([item["abstained"] for item in answerable])

        errors = 0
        seconds = []
        for item in answerable + unanswerable:
            if item["error"] is not None:
                errors += 1
            seconds.append(item["seconds"])

        refused = f"{wrongly_refused} of {len(answerable)}"   # "9 of 10"

        print(f"| {llm:<53} | {accuracy:<8.2f} | {abstention:<10.0%} | {refused:<15} | {errors:<6} | {mean(seconds):<14.1f} |")


if __name__ == "__main__":
    # "python -m experiments.exp3_llms score" scores; without "score" it collects the answers
    if len(sys.argv) > 1 and sys.argv[1] == "score":

        output = io.StringIO()
        with redirect_stdout(output):
            score_answers()
        print(output.getvalue())

        # With a missing grade it prints a warning instead of a table: do not save that
        if output.getvalue().startswith("|"):
            save_tables("exp3", output.getvalue())

    else:
        collect_answers()
