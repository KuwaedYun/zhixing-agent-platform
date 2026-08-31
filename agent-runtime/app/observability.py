from __future__ import annotations

import threading
import uuid
from pydantic import BaseModel, Field


class TraceEvent(BaseModel):
    trace_id: str
    thread_id: str | None = None
    node: str
    status: str
    latency_ms: int = 0
    tool: str | None = None
    doc_ids: list[str] = Field(default_factory=list)
    retry_count: int = 0
    error_type: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class TraceRecorder:
    def __init__(self):
        self._events: dict[str, list[TraceEvent]] = {}
        self._thread_by_trace: dict[str, str] = {}
        self._lock = threading.Lock()

    def start_trace(self, thread_id: str) -> str:
        trace_id = str(uuid.uuid4())
        with self._lock:
            self._events[trace_id] = []
            self._thread_by_trace[trace_id] = thread_id
        return trace_id

    def record(self, trace_id: str, *, node: str, status: str, latency_ms: int = 0, **kwargs) -> TraceEvent:
        event = TraceEvent(
            trace_id=trace_id,
            thread_id=self._thread_by_trace.get(trace_id),
            node=node,
            status=status,
            latency_ms=latency_ms,
            **kwargs,
        )
        with self._lock:
            self._events.setdefault(trace_id, []).append(event)
        return event

    def get(self, trace_id: str) -> list[TraceEvent]:
        with self._lock:
            return list(self._events.get(trace_id, []))


trace_recorder = TraceRecorder()
