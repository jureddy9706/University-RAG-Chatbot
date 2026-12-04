"""Index cleaned university pages and retrieve context for Ollama."""
import argparse
import hashlib
import os
from functools import lru_cache
from pathlib import Path

import chromadb
import requests
import yaml
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def load_config():
    with (ROOT / "app" / "config.yaml").open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@lru_cache(maxsize=1)
def get_collection():
    config = load_config()
    client = chromadb.PersistentClient(path=str(ROOT / "chroma_db"))
    embeddings = SentenceTransformerEmbeddingFunction(
        model_name=config["embedding_model_name"], device=config["device"]
    )
    return client.get_or_create_collection(
        name=config["chroma_collection_name"], embedding_function=embeddings
    )


def chunk_text(text: str, size: int, overlap: int):
    if not 0 <= overlap < size:
        raise ValueError("chunk_overlap must be nonnegative and less than chunk_size")
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def embed_main():
    config = load_config()
    documents = []
    ids = []
    metadata = []
    for source in sorted((ROOT / "cleaned_texts").glob("*.txt")):
        for index, chunk in enumerate(chunk_text(
            source.read_text(encoding="utf-8"),
            config["chunk_size"], config["chunk_overlap"],
        )):
            ids.append(hashlib.sha256(f"{source.name}:{index}".encode()).hexdigest())
            documents.append(chunk)
            metadata.append({"source": source.name})
    if not documents:
        raise RuntimeError("No cleaned documents found; run app.scrape_website first")
    collection = get_collection()
    previous_ids = set(collection.get(include=[])["ids"])
    batch_size = min(config["batch_size"], 256)
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    for start in range(0, len(ids), batch_size):
        end = start + batch_size
        collection.upsert(ids=ids[start:end], documents=documents[start:end],
                          metadatas=metadata[start:end])
    stale_ids = sorted(previous_ids - set(ids))
    for start in range(0, len(stale_ids), batch_size):
        collection.delete(ids=stale_ids[start:start + batch_size])
    print(f"Indexed {len(ids)} chunks")


def retrieve_documents(question: str, top_k: int | None = None) -> list[str]:
    collection = get_collection()
    count = collection.count()
    if not count:
        raise RuntimeError("The ChromaDB collection is empty")
    limit = load_config()["top_k"] if top_k is None else top_k
    if limit < 1:
        raise ValueError("top_k must be positive")
    result = collection.query(query_texts=[question], n_results=min(limit, count),
                              include=["documents"])
    return result["documents"][0]


def retrieve_context(question: str, top_k: int | None = None) -> str:
    return "\n".join(retrieve_documents(question, top_k))


def query_ollama(question: str, context: str, model_name: str = "mistral") -> str:
    if not context or not context.strip():
        return "I don't know based on the provided context."
    prompt = (
        "Answer the user's question based ONLY on the following context.\n"
        "If the answer is not contained within the context, reply: "
        "'I don't know based on the provided context.'\n\n"
        f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
    )
    base_url = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    response = requests.post(
        f"{base_url}/api/generate",
        json={"model": model_name, "prompt": prompt, "stream": False},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"]


def rag_pipeline(question: str, model_name: str = "mistral") -> str:
    return query_ollama(question, retrieve_context(question), model_name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", action="store_true", help="Index cleaned documents")
    args = parser.parse_args()
    if args.index:
        embed_main()
    else:
        while True:
            question = input("\nAsk me a question (or type 'exit'): ")
            if question.lower() == "exit":
                break
            print("\nAnswer:", rag_pipeline(question, load_config()["model_name"]))
