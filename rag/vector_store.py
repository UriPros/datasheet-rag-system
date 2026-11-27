"""Embed chunks, store them in the local vector database and search it.

Every PDF of every chat gets its own Chroma collection (its own "box"), named after the chat
and the file ("chat-1-74LS157-pdf"). So two chats can hold the same PDF without stepping on
each other, and deleting a chat only deletes its own boxes. At most MAX_DOCUMENTS per chat:
one more raises TooManyDocumentsError. The database is emptied every time the app starts.
Each collection remembers which embedding model indexed it, and retrieve_chunks() encodes the
question with that same model, because vectors from different models are not comparable.
Contract: store_chunks(chunks, chat_id, doc_name, model_name) -> None;
          retrieve_chunks(question, chat_id, doc_name, k) -> k chunks with doc, page and text;
          delete_document(chat_id, doc_name) / delete_chat(chat_id) / clear_all() -> None.
"""


import chromadb
from sentence_transformers import SentenceTransformer

from config import CHROMA_DIR, EMBEDDING_MODEL, MAX_DOCUMENTS, TOP_K
from rag.errors import EmbeddingModelError, TooManyDocumentsError

# PersistentClient saves the database in CHROMA_DIR, on disk, as the statement asks.
_client = chromadb.PersistentClient(path=CHROMA_DIR)

# Loaded embedding models by name. Loading takes seconds, so each model is loaded only once.
_models = {}


def _get_model(model_name):
    """Return the embedding model, loading it the first time it is used."""

    if model_name not in _models:
        # The first time, the model is downloaded from the internet. Without it, OSError
        try:
            _models[model_name] = SentenceTransformer(model_name)
        except OSError:
            raise EmbeddingModelError(f"Cannot load the embedding model {model_name}. Check the internet connection.")

    return _models[model_name]


def _collection_name(chat_id, doc_name):
    """Build the collection name of one PDF in one chat ("chat-1", "74LS157.pdf" -> "chat-1-74LS157-pdf").

    Chroma only accepts plain letters and digits in names, so every other character
    (".", spaces, accents...) becomes "-". The chat id in front keeps the chats apart.
    """

    name = chat_id + "-"

    for char in doc_name:
        # if char is ascii and letter or digit
        if char.isascii() and char.isalnum():
            name += char
        else:
            name += "-"

    return name


def clear_all():
    """Delete every document from the vector database."""
    for collection in _client.list_collections():
        _client.delete_collection(collection.name)


def delete_chat(chat_id):
    """Delete every PDF of one chat."""

    # The "-" matters: "chat-11-x" must not count as a collection of "chat-1"
    prefix = chat_id + "-"

    for collection in _client.list_collections():
        if collection.name.startswith(prefix):
            _client.delete_collection(collection.name)


def delete_document(chat_id, doc_name):
    """Delete one PDF of one chat, so there is room to upload another one."""
    document = _collection_name(chat_id, doc_name)
    _client.delete_collection(document)


def store_chunks(chunks, chat_id, doc_name, model_name=EMBEDDING_MODEL):
    """Embed the chunks of one PDF and store them in its own collection, inside its chat."""

    #check that the model is correctly loaded
    model = _get_model(model_name)

    # Collections of this chat only. The limit is per chat
    prefix = chat_id + "-"
    chat_names = []
    for c in _client.list_collections():
        if c.name.startswith(prefix):
            chat_names.append(c.name)   # ["chat-1-74LS157-pdf", "chat-1-LM358-pdf"]


    name = _collection_name(chat_id, doc_name)

    if name in chat_names:
        _client.delete_collection(name) # Same PDF again in this chat, so delete the old one

    elif len(chat_names) >= MAX_DOCUMENTS:
        raise TooManyDocumentsError(f"A chat can have at most {MAX_DOCUMENTS} PDFs. Remove one first.")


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


def retrieve_chunks(question, chat_id, doc_name, k=TOP_K):
    """Return the k chunks of one PDF of the chat most similar to the question, closest first."""

    document = _collection_name(chat_id, doc_name)
    collection = _client.get_collection(document)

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
        k_chunks.append({"doc": doc_name, "page": page_number, "text": texts[i]})

    return k_chunks



# Runs only once, when the app first imports this module (not on every Streamlit click),
# so every session begins with an empty database.
clear_all()