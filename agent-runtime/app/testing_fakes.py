from __future__ import annotations

import hashlib
import math
from typing import Any
from .schemas import Chunk, RetrievedChunk


class HashEmbedder:
    def __init__(self, dimensions: int = 64):
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(text) for text in texts]

    def _one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = [token for token in text.lower().replace("，", " ").replace("。", " ").split() if token]
        tokens.extend(ch for ch in text if "\u4e00" <= ch <= "\u9fff")
        if not tokens:
            tokens = [text]
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]


class InMemoryVectorStore:
    def __init__(self):
        self.rows: list[tuple[Chunk, list[float]]] = []

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        by_id = {chunk.id: (chunk, vector) for chunk, vector in self.rows}
        for chunk, vector in zip(chunks, vectors, strict=True):
            by_id[chunk.id] = (chunk, vector)
        self.rows = list(by_id.values())

    def search(self, vector: list[float], metadata: dict[str, Any] | None, top_k: int) -> list[RetrievedChunk]:
        metadata = metadata or {}
        scored: list[RetrievedChunk] = []
        for chunk, candidate in self.rows:
            if any(chunk.metadata.get(key) != value for key, value in metadata.items()):
                continue
            score = sum(a * b for a, b in zip(vector, candidate, strict=True))
            scored.append(RetrievedChunk(**chunk.model_dump(), score=score))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]
