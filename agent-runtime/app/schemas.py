from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class Chunk(BaseModel):
    id: str
    doc_id: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(Chunk):
    score: float = 0.0


class Citation(BaseModel):
    index: int
    doc_id: str
    source: str
    title: str
    chunk_id: str


class KnowledgeAnswer(BaseModel):
    answer: str
    citations: list[Citation]
