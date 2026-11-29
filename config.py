"""All tunable parameters of LSDatasheet in one place.

In the interview we may be asked to change the number of retrieved chunks or the
prompt on the spot: keeping every parameter here makes that a one-line change.
"""

# Paths
EXAMPLES_DIR = "docs/examples"
CHROMA_DIR = ".chroma"

# Chunking, counted in words
CHUNK_SIZE = 200
CHUNK_OVERLAP = 40

# Embedding model
EMBEDDING_MODEL = "BAAI/bge-m3"

# LLM
LLM_MODEL = "qwen3.5:4b-q4_K_M"

# LLM parameters
TEMPERATURE = 0.1
MAX_HISTORY = 5

# Retrieval
TOP_K = 5

# Documents loaded at the same time
MAX_DOCUMENTS = 3    # PDFs per conversation
MAX_CHATS = 3        # open conversations at the same time

# Welcome summary (map-reduce): words per block
SUMMARY_BLOCK_WORDS = 1000