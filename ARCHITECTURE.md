# Architecture

## System overview

The application has two command-line paths in `load_data.py`: ingestion (default) and question answering (`--query`). `config.py` loads `.env`, applies defaults, and validates required settings. The Ollama service runs locally at `OLLAMA_BASE_URL`; MongoDB Atlas stores chunk text, metadata, and vectors.

```mermaid
flowchart TB
    CLI[PowerShell / Python CLI] --> Config[config.py and .env]
    CLI --> Ingest[Ingestion path]
    CLI --> Query[Retrieval and answer path]
    Ingest --> PDF[PDF files]
    PDF --> Loader[PyPDFLoader]
    Loader --> Split[RecursiveCharacterTextSplitter]
    Split --> Topic[Optional topic labeling]
    Topic --> LocalLLM[Ollama chat model]
    Split --> Embed[Ollama embedding model]
    Topic --> Embed
    Embed --> Store[(MongoDB Atlas collection)]
    Query --> EmbedQ[Question embedding]
    EmbedQ --> Search[Atlas Vector Search index]
    Store --> Search
    Search --> Chunks[Top-k text chunks]
    Chunks --> LocalLLM
    LocalLLM --> Response[Answer constrained to retrieved context]
```

## Ingestion flow

1. Validate configuration and locate PDF files.
2. `PyPDFLoader` extracts page text and source/page metadata.
3. `RecursiveCharacterTextSplitter` creates chunks of 800 characters with 100 character overlap. Each chunk receives a Boolean `hasCode` flag based on common code markers, including when topic metadata is disabled.
4. Unless `--no-metadata` is set, the configured Ollama chat model labels each chunk.
5. The configured Ollama embedding model generates 768 dimensional vectors.
6. `MongoDBAtlasVectorSearch` writes each chunk with a deterministic ID derived from source, page, and content. Re-running unchanged input replaces the same IDs instead of adding duplicate records.

## Retrieval and answer flow

1. Validate the question and configuration.
2. Embed the question with the same configured embedding model used for ingestion.
3. Query the named Atlas Vector Search index for the top `k` chunks (default 3).
4. Print retrieved scores and metadata for inspection.
5. Ask the configured local chat model to answer using retrieved text; an empty retrieval set returns a clear message without generating an answer.

```mermaid
sequenceDiagram
    actor User
    participant App as load_data.py
    participant Ollama
    participant Atlas as MongoDB Atlas
    User->>App: --query question
    App->>Ollama: Embed question
    Ollama-->>App: 768-dimensional vector
    App->>Atlas: Vector search (index, top-k)
    Atlas-->>App: Matching chunks and scores
    App->>Ollama: Answer using retrieved context
    Ollama-->>App: Grounded response
    App-->>User: Results and answer
```

## Configuration and operations

Settings are documented in `.env.example`. Do not put credentials in source files or commit `.env`. The Atlas Vector Search index must use path `embedding`, 768 dimensions, cosine similarity, and a filter field on `hasCode`. Re-ingest existing chunks so they receive the field, then update the Atlas index definition. The helper `check_mongodb.py` can inspect records and search indexes.
