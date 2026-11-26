"""Embed chunks, store them in the local vector database and search it.

Every PDF gets its own Chroma collection (its own "box"), so several documents can be loaded
and compared without their chunks mixing. The database is emptied every time the app starts,
so each session begins clean. At most MAX_DOCUMENTS are loaded at once: one more raises
TooManyDocumentsError and the user chooses which one to remove with delete_document().
Each collection remembers which embedding model indexed it, and retrieve_chunks() encodes the
question with that same model, because vectors from different models are not comparable.
Contract: store_chunks(chunks, doc_name) -> None;
          retrieve_chunks(question, doc_name, k) -> k chunks with page and text.
"""

import sys

import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_DIR, EMBEDDING_MODEL, MAX_DOCUMENTS, TOP_K
from rag.errors import TooManyDocumentsError

# PersistentClient saves the database in CHROMA_DIR, on disk, as the statement asks.
_client = chromadb.PersistentClient(path=CHROMA_DIR)

# Loaded embedding models by name. Loading takes seconds, so each model is loaded only once.
_models = {}


def _get_model(model_name):
    """Return the embedding model, loading it the first time it is used."""

    if model_name not in _models:
        _models[model_name] = SentenceTransformer(model_name) # carrega el model d'embeddings

    return _models[model_name]


def _collection_name(doc_name):
    """Turn a file name into a valid collection name ("74LS157.pdf" -> "doc-74LS157-pdf").

    Chroma only accepts plain letters and digits in names, so every other character
    (".", spaces, accents...) becomes "-". The "doc-" prefix makes the name start with a letter.
    """

    name = "doc-"

    for char in doc_name:
        #if char is ascii and letter or digit
        if char.isascii() and char.isalnum():
            name += char
        else:
            name += "-"

    return name


def clear_all():
    """Delete every document from the vector database."""
    for collection in _client.list_collections():
        _client.delete_collection(collection.name)


def delete_document(doc_name):
    """Delete one document, so there is room to upload another one."""
    _client.delete_collection(_collection_name(doc_name))


def store_chunks(chunks, doc_name, model_name=EMBEDDING_MODEL):
    """Embed the chunks of one document and store them in its own collection."""

    #check that the model is correctly loaded
    model = _get_model(model_name)


    # Names of the documents already loaded in this session.
    existing_names = []
    for c in _client.list_collections():
        existing_names.append(c.name)



    name = _collection_name(doc_name)
    if name in existing_names:
        _client.delete_collection(name) # Same PDF again, so delete the old one
        
    elif len(existing_names) >= MAX_DOCUMENTS:
        raise TooManyDocumentsError(f"You can load at most {MAX_DOCUMENTS} PDFs: remove one first")



    # every collection has 4 items (of each chunk): ids, page, text, embeddings
    ids = []
    pages = []
    texts = []
    for i, chunk in enumerate(chunks):
        ids.append(str(i))
        pages.append({"page": chunk["page"]})
        texts.append(chunk["text"])
    
    embeddings = model.encode(texts) # Turn every text into a vector with the embedding model.



    collection = _client.create_collection(
        name, 
        metadata={"model": model_name},

        # HNSW is the search Chroma uses to find the closest vectors fast.
        # "cosine" measures closeness by the angle between vectors.
        configuration={"hnsw": {"space": "cosine"}},
    )


    collection.add(
        ids=ids,
        metadatas=pages,
        documents=texts,
        embeddings=embeddings,
    )


def retrieve_chunks(question, doc_name, k=TOP_K):
    """Return the k chunks of the document most similar to the question, closest first."""

    collection = _client.get_collection(_collection_name(doc_name))

    # Encode the question with the same model that stored this document,
    # so the question vector and the chunk vectors are comparable.
    model = _get_model(collection.metadata["model"])
    question_vector = model.encode([question]) # There is a list of questions (for the query() function), but we only have one, so the result is a list with one element (1 question).

    result = collection.query(query_embeddings=question_vector, n_results=k)

    # We only asked one question, [0] takes the first result (the only we have).
    texts = result["documents"][0]   # ["text of chunk A", "text of chunk B"] --> list of strings
    pages = result["metadatas"][0]   # [{"page": 3}, {"page": 2}] --> list of dicts

    k_chunks = []
    for i in range(len(texts)):
        page = pages[i]             # {"page": 3}
        page_number = page["page"]  # 3
        k_chunks.append({"page": page_number, "text": texts[i]})

    return k_chunks



# Runs only once, when the app first imports this module (not on every Streamlit click),
# so every session begins with an empty database.
clear_all()


if __name__ == "__main__":
    # Test this module alone:
    # python -m rag.vector_store docs/examples/74LS157.pdf "What is the propagation delay?"
    from rag.chunker import chunk_pages
    from rag.ingest import load_pdf

    path, question = sys.argv[1], sys.argv[2]
    store_chunks(chunk_pages(load_pdf(path)), path)
    for chunk in retrieve_chunks(question, path):
        print(f"page {chunk['page']}: {chunk['text'][:100]}")
