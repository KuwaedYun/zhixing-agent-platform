from __future__ import annotations

import uuid
from pydantic import BaseModel, Field
from .schemas import Chunk


class DocumentInput(BaseModel):
    doc_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    text: str
    source: str = "manual"
    department: str = "GENERAL"
    updated_at: str | None = None


def chunk_document(document: DocumentInput, chunk_size: int = 500, overlap: int = 80) -> list[Chunk]:
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")
    text = document.text.strip()
    if not text:
        return []

    chunks: list[Chunk] = []
    start = 0
    index = 0
    step = chunk_size - overlap
    while start < len(text):
        piece = text[start:start + chunk_size]
        chunks.append(Chunk(
            id=f"{document.doc_id}:{index}",
            doc_id=document.doc_id,
            text=piece,
            metadata={
                "title": document.title,
                "source": document.source,
                "department": document.department,
                "updated_at": document.updated_at,
                "doc_id": document.doc_id,
                "chunk_index": index,
            },
        ))
        if start + chunk_size >= len(text):
            break
        start += step
        index += 1
    return chunks
