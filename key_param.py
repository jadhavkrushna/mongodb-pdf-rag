"""Backward-compatible configuration aliases; new code should import config."""

from config import (
    ATLAS_VECTOR_SEARCH_INDEX_NAME,
    COLLECTION_NAME,
    DB_NAME,
    EMBEDDING_DIMENSIONS,
    MONGODB_URI,
    OLLAMA_BASE_URL,
    OLLAMA_EMBED_MODEL,
    OLLAMA_LLM_MODEL,
    validate_config,
)
