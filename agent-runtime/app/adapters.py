from __future__ import annotations

from typing import Any
import httpx
from .schemas import Chunk, RetrievedChunk


class OpenAIEmbeddingClient:
    def __init__(self, base_url: str, api_key: str, model: str, dimensions: int = 1024, timeout: float = 30.0):
        self.url = base_url.rstrip("/") + "/embeddings"
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions
        self.timeout = timeout

    def embed(self, texts: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                self.url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": texts, "dimensions": self.dimensions},
            )
            response.raise_for_status()
            payload = response.json()
        rows = sorted(payload["data"], key=lambda item: item.get("index", 0))
        return [row["embedding"] for row in rows]


class QdrantVectorStore:
    def __init__(self, base_url: str, collection: str, dimensions: int = 1024, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.collection = collection
        self.dimensions = dimensions
        self.timeout = timeout
        self._ensured = False

    def _ensure_collection(self) -> None:
        if self._ensured:
            return
        with httpx.Client(timeout=self.timeout) as client:
            existing = client.get(f"{self.base_url}/collections/{self.collection}")
            if existing.status_code == 404:
                response = client.put(
                    f"{self.base_url}/collections/{self.collection}",
                    json={"vectors": {"size": self.dimensions, "distance": "Cosine"}},
                )
                response.raise_for_status()
            else:
                existing.raise_for_status()
        self._ensured = True

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        self._ensure_collection()
        points = [
            {"id": chunk.id, "vector": vector, "payload": {**chunk.metadata, "text": chunk.text, "doc_id": chunk.doc_id}}
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        with httpx.Client(timeout=self.timeout) as client:
            response = client.put(
                f"{self.base_url}/collections/{self.collection}/points",
                params={"wait": "true"},
                json={"points": points},
            )
            response.raise_for_status()

    def search(self, vector: list[float], metadata: dict[str, Any] | None, top_k: int) -> list[RetrievedChunk]:
        self._ensure_collection()
        filters = []
        for key, value in (metadata or {}).items():
            filters.append({"key": key, "match": {"value": value}})
        body: dict[str, Any] = {"query": vector, "limit": top_k, "with_payload": True}
        if filters:
            body["filter"] = {"must": filters}
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(f"{self.base_url}/collections/{self.collection}/points/query", json=body)
            response.raise_for_status()
            payload = response.json()
        points = payload.get("result", {}).get("points", [])
        rows: list[RetrievedChunk] = []
        for point in points:
            meta = dict(point.get("payload") or {})
            text = str(meta.pop("text", ""))
            doc_id = str(meta.get("doc_id", ""))
            rows.append(RetrievedChunk(
                id=str(point["id"]),
                doc_id=doc_id,
                text=text,
                metadata=meta,
                score=float(point.get("score", 0.0)),
            ))
        return rows
