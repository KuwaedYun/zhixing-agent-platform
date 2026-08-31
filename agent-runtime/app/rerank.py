from __future__ import annotations

import re
from typing import Protocol
import httpx
from .schemas import RetrievedChunk


def _terms(text: str) -> set[str]:
    normalized = text.lower()
    latin = re.findall(r"[a-z0-9_\-]+", normalized)
    cjk = [ch for ch in normalized if "\u4e00" <= ch <= "\u9fff"]
    return set(latin + cjk)


class Reranker(Protocol):
    def rerank(self, query: str, chunks: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]: ...


class LexicalReranker:
    """Deterministic fallback reranker used for tests and local zero-config demos."""

    def rerank(self, query: str, chunks: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        query_terms = _terms(query)
        rescored: list[tuple[float, RetrievedChunk]] = []
        for chunk in chunks:
            chunk_terms = _terms(chunk.text + " " + str(chunk.metadata.get("title", "")))
            overlap = len(query_terms & chunk_terms) / max(1, len(query_terms))
            score = 0.7 * float(chunk.score) + 0.3 * overlap
            rescored.append((score, chunk.model_copy(update={"score": score})))
        rescored.sort(key=lambda pair: pair[0], reverse=True)
        return [chunk for _, chunk in rescored[:limit]]


class HttpReranker:
    """Optional adapter for a `/rerank` compatible service (for example a Qwen3-Reranker deployment)."""

    def __init__(self, endpoint: str, model: str, timeout: float = 10.0):
        self.endpoint = endpoint
        self.model = model
        self.timeout = timeout

    def rerank(self, query: str, chunks: list[RetrievedChunk], limit: int) -> list[RetrievedChunk]:
        if not chunks:
            return []
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(self.endpoint, json={
                "model": self.model,
                "query": query,
                "documents": [chunk.text for chunk in chunks],
                "top_n": limit,
            })
            response.raise_for_status()
            data = response.json()
        results = data.get("results", [])
        ranked: list[RetrievedChunk] = []
        for item in results:
            index = int(item["index"])
            ranked.append(chunks[index].model_copy(update={"score": float(item.get("relevance_score", 0.0))}))
        return ranked[:limit]
