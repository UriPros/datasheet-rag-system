"""All tunable parameters of LSDatasheet in one place.

In the interview we may be asked to change the number of retrieved chunks or the
prompt on the spot: keeping every parameter here makes that a one-line change.
"""

# Paths
EXAMPLES_DIR = "docs/examples"
CHROMA_DIR = ".chroma"

# Chunking, counted in words (provisional values until experiment 2 picks the best ones)
CHUNK_SIZE = 200
CHUNK_OVERLAP = 40

# Embedding model (chosen in experiment 1)
EMBEDDING_MODEL = None

# Retrieval
TOP_K = 5

# LLM (chosen in experiment 3)
LLM_MODEL = "qwen3.5:4b-q4_K_M"  # vs qwen3.5:9b-q4_K_M in experiment 3
TEMPERATURE = 0.1
MAX_HISTORY = 5
