"""Validated environment configuration for the MongoDB PDF RAG application."""

import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
DB_NAME = os.getenv("MONGO_DB_NAME", "langchain_db").strip()
COLLECTION_NAME = os.getenv("MONGO_COLLECTION_NAME", "collection_of_text_blobs").strip()
ATLAS_VECTOR_SEARCH_INDEX_NAME = os.getenv("MONGO_VECTOR_INDEX", "vector_index").strip()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").strip().rstrip("/")
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3.2:3b").strip()
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text").strip()
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))


def validate_config(*, require_mongodb: bool = True) -> None:
    """Raise a clear ValueError when required configuration is missing or invalid."""
    if require_mongodb and (
        not MONGODB_URI or "your_mongodb_connection_string" in MONGODB_URI
    ):
        raise ValueError(
            "MONGODB_URI is missing. Copy .env.example to .env and add your Atlas URI."
        )
    if require_mongodb and not MONGODB_URI.startswith(("mongodb://", "mongodb+srv://")):
        raise ValueError("MONGODB_URI must start with mongodb:// or mongodb+srv://.")
    if not DB_NAME or not COLLECTION_NAME or not ATLAS_VECTOR_SEARCH_INDEX_NAME:
        raise ValueError("MongoDB database, collection, and index names cannot be empty.")
    parsed = urlparse(OLLAMA_BASE_URL)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("OLLAMA_BASE_URL must be a valid http:// or https:// URL.")
    if not OLLAMA_LLM_MODEL or not OLLAMA_EMBED_MODEL:
        raise ValueError("OLLAMA_LLM_MODEL and OLLAMA_EMBED_MODEL cannot be empty.")
    if EMBEDDING_DIMENSIONS != 768:
        raise ValueError(
            "This project expects 768-dimensional nomic-embed-text vectors. "
            "Changing dimensions requires a matching Atlas index and re-ingestion."
        )
