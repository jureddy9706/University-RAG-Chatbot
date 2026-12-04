"""Compatibility entry point for retrieving relevant documents."""
from .embed_documents import retrieve_documents


def chroma_query(question: str, top_k: int | None = None) -> list[str]:
    return retrieve_documents(question, top_k)
