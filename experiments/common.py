"""What the three experiments share: the benchmark questions, Hit@k and the retrieval run.

Experiments 1 and 2 only differ in what they change (the embedding model or the chunking),
so both call run_retrieval() once per configuration and print_retrieval_tables() at the end.
Experiment 3 uses load_questions() and index_documents() to prepare the PDFs once.
"""

import json
import time
from statistics import mean

from config import EXAMPLES_DIR
from rag.chunker import chunk_pages
from rag.ingest import load_pdf
from rag.vector_store import delete_chat, retrieve_chunks, store_chunks

QUESTIONS_FILE = "experiments/data/questions.json"
LANGUAGES = ["en", "ca", "es"]
RESULTS_FILE = "experiments/results.md"


def load_questions():
    """Return every benchmark question, with and without an answer."""

    with open(QUESTIONS_FILE, encoding="utf-8") as file:
        questions = json.load(file)

    return questions


def load_answerable_questions():
    """Return only the questions whose document has the answer."""

    answerable = []
    for question in load_questions():

        # Questions without an answer have no correct page, so Hit@k cannot score them
        if question["answerable"]:
            answerable.append(question)

    return answerable


def hit_at_k(chunks, expected_pages, k):
    """Return True if any of the first k chunks is on one of the expected pages.

    It only needs the page of each chunk, which is why every chunk keeps its page number.
    """
    for chunk in chunks[:k]:

        if chunk["page"] in expected_pages:   # 3 in [2, 3]
            return True

    return False


def prepare_document(doc_name, chat_id, model_name, size, overlap):
    """Extract, chunk, embed and store one PDF, and return how many seconds it took."""

    start = time.perf_counter()

    pages = load_pdf(EXAMPLES_DIR + "/" + doc_name)
    chunks = chunk_pages(pages, size, overlap)
    store_chunks(chunks, chat_id, doc_name, model_name)

    return time.perf_counter() - start


def index_documents(questions, chat_id, model_name, size, overlap):
    """Prepare every PDF the questions ask about, and return the seconds each one took."""

    documents = []
    for question in questions:

        if question["document"] not in documents:
            documents.append(question["document"])

    # The first use of a model loads it (or downloads it), which is not part of preparing a PDF.
    # So the first PDF is prepared once without timing; store_chunks replaces it below.
    prepare_document(documents[0], chat_id, model_name, size, overlap)

    prepare_times = []
    for doc_name in documents:

        seconds = prepare_document(doc_name, chat_id, model_name, size, overlap)
        prepare_times.append(seconds)

    return prepare_times


def run_retrieval(questions, chat_id, model_name, size, overlap):
    """Index the PDFs with one configuration and score every question with Hit@3 and Hit@5.

    Returns the seconds to prepare each PDF and one result per question.
    """

    prepare_times = index_documents(questions, chat_id, model_name, size, overlap)

    results = []
    for question in questions:

        start = time.perf_counter()

        # One search of 5 chunks: Hit@3 looks at the first 3, Hit@5 at all of them
        chunks = retrieve_chunks(question["question"], chat_id, question["document"], 5)
        seconds = time.perf_counter() - start

        results.append({
            "id": question["id"],
            "language": question["language"],
            "hit_3": hit_at_k(chunks, question["expected_pages"], 3),
            "hit_5": hit_at_k(chunks, question["expected_pages"], 5),
            "seconds": seconds,
        })

    # Empty the chat so the next configuration starts from zero
    delete_chat(chat_id) #every model starts with "exp1", so it cleans the chat for the next model

    return prepare_times, results


def print_retrieval_tables(runs):
    """Print the Markdown tables of experiments 1 and 2, ready to paste into results.md.

    `runs` has one entry per configuration: {"all-MiniLM-L6-v2": (prepare_times, results), ...}
    """

    # Main table: retrieval quality and latency
    print(f"| {'Configuration':<24} | Hit@3 | Hit@5 | Prepare a PDF (s) | Per question (s) |")
    print(f"|{'-' * 26}|-------|-------|-------------------|------------------|")
    for name in runs:
        prepare_times = runs[name][0]
        results = runs[name][1]

        # True counts as 1 and False as 0, so the mean is the hit rate: [True, False] -> 0.5
        hit_3 = mean([result["hit_3"] for result in results])
        hit_5 = mean([result["hit_5"] for result in results])
        seconds = mean([result["seconds"] for result in results])

        print(f"| {name:<24} | {hit_3:<5.2f} | {hit_5:<5.2f} | {mean(prepare_times):<17.2f} | {seconds:<16.3f} |")

    # Hit@5 per language: does a configuration fail more in Catalan or Spanish?
    print(f"\n| {'Configuration':<24} | Hit@5 en | Hit@5 ca | Hit@5 es |")
    print(f"|{'-' * 26}|----------|----------|----------|")
    for name in runs:
        results = runs[name][1]

        row = f"| {name:<24} |"
        for language in LANGUAGES:
            hits = [result["hit_5"] for result in results if result["language"] == language]
            row += f" {mean(hits):<8.2f} |"

        print(row)

    # Error analysis: which questions each configuration misses
    print("\nMissed questions:")
    for name in runs:
        results = runs[name][1]

        missed_3 = [result["id"] for result in results if not result["hit_3"]]   # ["q03", "q08"]
        missed_5 = [result["id"] for result in results if not result["hit_5"]]

        print(f"- {name}: at 3 {missed_3}, at 5 {missed_5}")


def save_tables(experiment, tables):
    """Write the tables of one experiment between its two marks in RESULTS_FILE."""

    start_mark = f"<!-- {experiment} start -->"   # comment for a md file
    end_mark = f"<!-- {experiment} end -->"

    with open(RESULTS_FILE, encoding="utf-8") as file:
        text = file.read()

    # Only what is between the marks is replaced
    before = text.split(start_mark)[0]
    after = text.split(end_mark)[1]

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        file.write(before + start_mark + "\n" + tables + end_mark + after)