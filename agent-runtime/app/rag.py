from __future__ import annotations

from typing import Any, Protocol
from .ingestion import DocumentInput, chunk_document
from .rerank import Reranker
from .schemas import Chunk, RetrievedChunk


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class VectorStore(Protocol):
    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None: ...
    def search(self, vector: list[float], metadata: dict[str, Any] | None, top_k: int) -> list[RetrievedChunk]: ...


class RAGService:
    def __init__(self, embedder: Embedder, store: VectorStore, reranker: Reranker):
        self.embedder = embedder
        self.store = store
        self.reranker = reranker

    def ingest_documents(self, documents: list[DocumentInput], chunk_size: int = 500, overlap: int = 80) -> list[str]:
        chunks = [chunk for document in documents for chunk in chunk_document(document, chunk_size, overlap)]
        if not chunks:
            return []
        vectors = self.embedder.embed([chunk.text for chunk in chunks])
        self.store.upsert(chunks, vectors)
        return [chunk.id for chunk in chunks]

    def retrieve(self, query: str, metadata: dict[str, Any] | None = None, top_k: int = 4) -> list[RetrievedChunk]:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        query_vector = self.embedder.embed([query])[0]
        candidates = self.store.search(query_vector, metadata, max(top_k * 3, top_k))
        return self.reranker.rerank(query, candidates, top_k)

    def build_context(self, chunks: list[RetrievedChunk]) -> dict[str, Any]:
        lines: list[str] = []
        citations: list[dict[str, Any]] = []
        for index, chunk in enumerate(chunks, start=1):
            title = str(chunk.metadata.get("title", chunk.doc_id))
            source = str(chunk.metadata.get("source", "unknown"))
            lines.append(f"[{index}] {title} ({source})\n{chunk.text}")
            citations.append({
                "index": index,
                "doc_id": chunk.doc_id,
                "source": source,
                "title": title,
                "chunk_id": chunk.id,
            })
        return {"context": "\n\n".join(lines), "citations": citations}
