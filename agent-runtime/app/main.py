from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .graph import LANGGRAPH_AVAILABLE, rag_service, runtime
from .ingestion import DocumentInput
from .observability import trace_recorder

app = FastAPI(title="知行企业知识协同平台", version="0.2.0")


class ChatReq(BaseModel):
    thread_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)
    user_id: str = Field(default="demo-user", min_length=1, max_length=64)
    department: str | None = Field(default=None, max_length=64)


class ResumeReq(BaseModel):
    approved: bool


class DocReq(BaseModel):
    doc_id: str | None = None
    title: str
    text: str
    source: str = "manual"
    department: str = "GENERAL"
    updated_at: str | None = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "langgraph": LANGGRAPH_AVAILABLE,
        "runtime": "langgraph" if LANGGRAPH_AVAILABLE else "fallback",
    }


@app.post("/kb/documents")
def ingest_document(request: DocReq):
    document = DocumentInput(
        **request.model_dump(exclude_none=True),
    )
    try:
        chunk_ids = rag_service.ingest_documents([document])
    except Exception as error:
        raise HTTPException(status_code=503, detail=f"knowledge backend unavailable: {type(error).__name__}") from error
    return {"doc_id": document.doc_id, "chunk_ids": chunk_ids}


@app.post("/chat")
async def chat(request: ChatReq):
    return await runtime.run(
        request.thread_id,
        request.message,
        user_id=request.user_id,
        department=request.department,
    )


@app.post("/resume/{thread_id}")
async def resume(thread_id: str, request: ResumeReq):
    return await runtime.resume(thread_id, request.approved)


@app.get("/traces/{trace_id}")
def traces(trace_id: str):
    return [event.model_dump() for event in trace_recorder.get(trace_id)]
