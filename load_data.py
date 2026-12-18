"""Load PDFs, create chunks, and store Ollama embeddings in MongoDB Atlas."""

import argparse
import hashlib
import logging
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_mongodb import MongoDBAtlasVectorSearch
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pymongo import MongoClient
from pymongo.errors import PyMongoError

import config

PDF_DIR = Path(__file__).parent / "sample_files"
logger = logging.getLogger(__name__)


def _chunk_id(doc) -> str:
    """Create a stable ID so rerunning ingestion replaces the same chunk."""
    source = str(doc.metadata.get("source", ""))
    page = str(doc.metadata.get("page", ""))
    digest = hashlib.sha256(f"{source}\0{page}\0{doc.page_content}".encode()).hexdigest()
    return digest


def enrich_metadata(docs: list, llm: ChatOllama) -> list:
    """Add a concise topic label and chunk index to each document."""
    for i, doc in enumerate(docs):
        prompt = (
            "Return a concise 3-6 word topic label for this text chunk. "
            "Output ONLY the label, no punctuation:\n\n"
            f"{doc.page_content[:600]}"
        )
        doc.metadata["topic"] = llm.invoke(prompt).content.strip()
        doc.metadata["chunk_index"] = i
    return docs


def mark_code_metadata(docs: list) -> list:
    """Add a Boolean flag for chunks containing likely source code."""
    code_markers = (
        "```", "def ", "class ", "function ", "import ", "#include",
        "public static ", "const ", "var ", "SELECT ", "<script",
    )
    for doc in docs:
        text = doc.page_content
        doc.metadata["hasCode"] = any(marker in text for marker in code_markers)
    return docs


def load_and_index(pdf_dir: Path = PDF_DIR, with_metadata: bool = True) -> None:
    """Read PDFs in ``pdf_dir`` and upsert their chunks into Atlas."""
    config.validate_config()
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {pdf_dir}. Add a PDF and retry.")

    pages = []
    for pdf_path in pdf_files:
        try:
            loaded = PyPDFLoader(str(pdf_path)).load()
        except Exception as exc:
            raise RuntimeError(f"Could not read PDF {pdf_path.name}: {exc}") from exc
        pages.extend(loaded)
        logger.info("Loaded %d page(s) from %s", len(loaded), pdf_path.name)

    docs = RecursiveCharacterTextSplitter(
        chunk_size=800, chunk_overlap=100
    ).split_documents(pages)
    if not docs:
        raise ValueError("No extractable text found in the PDF files.")
    docs = mark_code_metadata(docs)
    logger.info("Loaded %d page(s) and split into %d chunk(s).", len(pages), len(docs))

    try:
        if with_metadata:
            llm = ChatOllama(
                model=config.OLLAMA_LLM_MODEL,
                base_url=config.OLLAMA_BASE_URL,
                temperature=0,
            )
            docs = enrich_metadata(docs, llm)
            logger.info("Generated metadata with Ollama model %s.", config.OLLAMA_LLM_MODEL)

        embeddings = OllamaEmbeddings(
            model=config.OLLAMA_EMBED_MODEL,
            base_url=config.OLLAMA_BASE_URL,
        )
        client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=10000)
        try:
            client.admin.command("ping")
            collection = client[config.DB_NAME][config.COLLECTION_NAME]
            vector_store = MongoDBAtlasVectorSearch(
                collection=collection,
                embedding=embeddings,
                index_name=config.ATLAS_VECTOR_SEARCH_INDEX_NAME,
            )
            vector_store.add_documents(docs, ids=[_chunk_id(doc) for doc in docs])
        finally:
            client.close()
    except Exception as exc:
        message = str(exc)
        if "model" in message.lower() and ("not found" in message.lower() or "pull" in message.lower()):
            raise RuntimeError(
                f"An Ollama model is missing. Run 'ollama pull {config.OLLAMA_EMBED_MODEL}' "
                f"and, for metadata, 'ollama pull {config.OLLAMA_LLM_MODEL}'."
            ) from exc
        if isinstance(exc, PyMongoError):
            raise RuntimeError(
                "Could not connect to MongoDB Atlas. Check MONGODB_URI, network access, "
                "database user permissions, and Atlas IP access list."
            ) from exc
        raise

    logger.info(
        "Indexed %d chunk(s) (%d dimensions, %s) into %s.%s.",
        len(docs), config.EMBEDDING_DIMENSIONS, config.OLLAMA_EMBED_MODEL,
        config.DB_NAME, config.COLLECTION_NAME,
    )


def query_rag(question: str, k: int = 3) -> None:
    """Retrieve matching chunks and answer using only their content."""
    config.validate_config()
    if not question.strip():
        raise ValueError("Question cannot be empty.")
    if k < 1:
        raise ValueError("k must be at least 1.")
    print(f"\nSearching MongoDB for: {question}")

    embeddings = OllamaEmbeddings(
        model=config.OLLAMA_EMBED_MODEL, base_url=config.OLLAMA_BASE_URL
    )
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=10000)
    try:
        client.admin.command("ping")
        collection = client[config.DB_NAME][config.COLLECTION_NAME]
        vector_store = MongoDBAtlasVectorSearch(
            collection=collection,
            embedding=embeddings,
            index_name=config.ATLAS_VECTOR_SEARCH_INDEX_NAME,
        )
        results = vector_store.similarity_search_with_score(question, k=k)
        print(f"\nDocuments retrieved: {len(results)}")
        if not results:
            print("\nNo documents retrieved. Check that ingestion completed and the Atlas index is ready.")
            return

        context_parts = []
        for i, (doc, score) in enumerate(results, start=1):
            print(f"\n--- Result {i} | Score: {score} ---")
            print("Metadata:", doc.metadata)
            print("Content:", doc.page_content[:500])
            context_parts.append(f"Document {i}:\n{doc.page_content}")

        context = "\n\n".join(context_parts)
        prompt = f"""You are a helpful assistant answering questions about MongoDB.
Answer using the retrieved context below. If it does not contain the answer, say so honestly.

Retrieved context:
{context}

Question: {question}

Answer:
"""
        llm = ChatOllama(
            model=config.OLLAMA_LLM_MODEL,
            base_url=config.OLLAMA_BASE_URL,
            temperature=0,
        )
        print("\n=== Answer ===")
        print(llm.invoke(prompt).content)
    except PyMongoError as exc:
        raise RuntimeError(
            "Could not query MongoDB Atlas. Check its URI, network access, and vector index."
        ) from exc
    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="PDF RAG with MongoDB Atlas Vector Search and local Ollama models"
    )
    parser.add_argument("--query", help="Ask a question against indexed MongoDB vectors")
    parser.add_argument("--no-metadata", action="store_true", help="Skip LLM topic labeling")
    parser.add_argument("--pdf-dir", type=Path, default=PDF_DIR, help="Directory containing PDFs")
    parser.add_argument("--top-k", type=int, default=3, help="Number of chunks to retrieve")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        if args.query:
            query_rag(args.query, k=args.top_k)
        else:
            load_and_index(args.pdf_dir, with_metadata=not args.no_metadata)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from exc
