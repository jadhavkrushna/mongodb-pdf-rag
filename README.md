# MongoDB PDF RAG

A local-first PDF question-answering application. It extracts PDF text, splits it into chunks, optionally labels chunks with Ollama, stores Nomic embeddings in MongoDB Atlas Vector Search, and answers questions from retrieved passages.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![MongoDB Atlas](https://img.shields.io/badge/Vector%20store-MongoDB%20Atlas-green)
![Ollama](https://img.shields.io/badge/Models-Ollama-black)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Features

- Load one or more PDF files from `sample_files/` (or a directory supplied with `--pdf-dir`).
- Split extracted text into overlapping chunks.
- Optionally create concise topic metadata with a local Ollama chat model.
- Embed and store chunks in MongoDB Atlas Vector Search.
- Re-ingest stable document chunks using deterministic IDs to avoid duplicates.
- Retrieve the most similar chunks and answer from their context.
- Keep inference local; no OpenAI or Voyage API is used.

## Technology

Python 3.12, LangChain, PyPDF, Ollama (`llama3.2:3b` and `nomic-embed-text`), PyMongo, and MongoDB Atlas Vector Search.

## Architecture

```mermaid
flowchart LR
    PDF[PDF files] --> Loader[PyPDFLoader]
    Loader --> Splitter[Recursive text splitter]
    Splitter --> Label[Optional topic labels via Ollama]
    Label --> Embed[Nomic Embed Text via Ollama]
    Embed --> Atlas[(MongoDB Atlas Vector Search)]
    Question[User question] --> EmbedQuery[Same embedding model]
    EmbedQuery --> Atlas
    Atlas --> Context[Retrieved chunks]
    Context --> LLM[Llama 3.2 via Ollama]
    LLM --> Answer[Grounded answer]
```

More detail is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Requirements

- Windows 10/11, macOS, or Linux; Python 3.12 recommended.
- MongoDB Atlas cluster with network access and a database user allowed to read and write the target collection.
- Ollama installed and running locally.
- Disk space and sufficient system memory for the selected Ollama models. Model speed depends on hardware.

## Installation (Windows PowerShell)

Open PowerShell in the project folder:

```powershell
cd C:\path\to\MongoDB-RAG
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `MONGODB_URI` to your Atlas connection string. Keep `.env` private; it is excluded by `.gitignore`.

Install Ollama from [ollama.com/download](https://ollama.com/download), open the Ollama app, then pull the configured models:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
ollama list
```

For metadata-free ingestion, only the embedding model is needed:

```powershell
ollama pull nomic-embed-text
```

## MongoDB Atlas setup

1. Create or select a MongoDB Atlas cluster.
2. Add a database user with read/write access to the database.
3. Add your machine's IP address to the Atlas network access list.
4. Copy the cluster connection string into `.env` as `MONGODB_URI`; URL-encode special characters in credentials.
5. In the configured database and collection, create a Vector Search index named `vector_index` (or change `MONGO_VECTOR_INDEX`).

Use this index definition. It matches Nomic Embed Text's 768 dimensions:

```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 768,
      "similarity": "cosine"
    },
    {
      "type": "filter",
      "path": "hasCode"
    }
  ]
}
```

Wait until the Atlas index state is `READY` before querying.

## Usage

Put private PDFs in `sample_files/`. PDFs are excluded from Git by default. To index PDFs with topic metadata:

```powershell
python load_data.py
```

Each ingested chunk includes a Boolean `hasCode` metadata field, including when
`--no-metadata` is used. The current heuristic marks common code syntax and
fenced code blocks; review or adjust it for your document format as needed.

To skip topic metadata generation:

```powershell
python load_data.py --no-metadata
```

Index PDFs in a different directory:

```powershell
python load_data.py --pdf-dir .\my_pdfs
```

Ask a question after indexing and after the Atlas index is ready:

```powershell
python load_data.py --query "How does MongoDB Atlas Vector Search work?"
python load_data.py --query "What does the PDF say about indexing?" --top-k 5
```

Inspect collection documents and Atlas indexes:

```powershell
python check_mongodb.py
```

Example output shape (actual counts, scores, and answers depend on your data):

```text
Loaded 2 page(s) and split into 6 chunk(s).
INFO: Indexed 6 chunk(s) (768 dimensions, nomic-embed-text) into langchain_db.collection_of_text_blobs.
```

## Screenshots

Add screenshots here if desired, for example `docs/screenshots/ingestion.png` and `docs/screenshots/query.png`. No screenshots are included yet.

## Troubleshooting

- **`ollama` is not recognized:** open a new terminal after installation and confirm `ollama --version`.
- **Model not found:** run `ollama pull llama3.2:3b` and `ollama pull nomic-embed-text`.
- **Connection refused on port 11434:** start the Ollama desktop app and check `OLLAMA_BASE_URL`.
- **MongoDB DNS/network errors:** check the Atlas URI, network access list, DNS, and outbound connectivity.
- **Authentication failure:** check the database user and URL-encode special characters in the URI password.
- **No PDFs found:** place `.pdf` files in `sample_files/` or supply `--pdf-dir`.
- **No search results:** verify ingestion, confirm the vector index name and field definition, and wait until the index is ready.
- **Embedding dimension mismatch:** keep the model and Atlas index at 768 dimensions; changing dimensions requires recreating the index and re-ingesting.

## Roadmap

- Expand automated coverage for ingestion and retrieval edge cases.
- Add optional PDF-level replacement and deletion commands.
- Add configurable chunking and source citations in generated answers.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

Distributed under the MIT License. See [LICENSE](LICENSE).

