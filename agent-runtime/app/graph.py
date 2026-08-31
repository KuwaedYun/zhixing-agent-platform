from __future__ import annotations

from time import perf_counter
from typing import Any, Literal, TypedDict

from .adapters import OpenAIEmbeddingClient, QdrantVectorStore
from .agents.business import answer_business
from .agents.knowledge import answer_knowledge
from .agents.ticket import build_ticket_input
from .config import settings
from .model_client import OpenAICompatibleModel
from .observability import TraceRecorder, trace_recorder
from .rag import RAGService
from .rerank import HttpReranker, LexicalReranker
from .resilience import AgentRuntimeError, InvalidStructuredOutput, run_with_retry
from .supervisor import route_deterministic
from .tools.business_tools import BusinessTools

try:
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
    LANGGRAPH_AVAILABLE = True
except ImportError:  # local lightweight tests can still run without optional orchestration deps
    InMemorySaver = None
    StateGraph = None
    START = "__start__"
    END = "__end__"
    Command = None
    interrupt = None
    LANGGRAPH_AVAILABLE = False


class AgentState(TypedDict, total=False):
    thread_id: str
    message: str
    user_id: str
    department: str | None
    route: str
    answer: str
    citations: list[dict]
    trace_id: str
    retry_count: int
    last_error: str | None
    status: str
    pending_action: dict | None
    tool_result: Any
    degraded: bool


def _default_reranker():
    if settings.rerank_endpoint:
        return HttpReranker(settings.rerank_endpoint, settings.rerank_model)
    return LexicalReranker()


def create_default_rag() -> RAGService:
    return RAGService(
        OpenAIEmbeddingClient(
            settings.model_base_url,
            settings.model_api_key,
            settings.embed_model,
            settings.embed_dimensions,
        ),
        QdrantVectorStore(
            settings.qdrant_url,
            settings.qdrant_collection,
            settings.embed_dimensions,
        ),
        _default_reranker(),
    )


rag_service = create_default_rag()
model_client = OpenAICompatibleModel(settings.model_base_url, settings.model_api_key, settings.model_name)
business_tools = BusinessTools(settings.business_api_url)


class WorkflowRuntime:
    """Runs LangGraph when installed; exposes a deterministic fallback for lightweight local tests."""

    def __init__(self, model=None, rag=None, tools=None, recorder: TraceRecorder | None = None, force_fallback: bool = False):
        self.model = model or model_client
        self.rag = rag or rag_service
        self.tools = tools or business_tools
        self.recorder = recorder or trace_recorder
        self.force_fallback = force_fallback
        self._pending: dict[str, dict] = {}
        self._completed: dict[str, dict] = {}
        self.compiled = None
        if LANGGRAPH_AVAILABLE and not force_fallback:
            self.compiled = self._build_langgraph()

    async def _classify(self, state: AgentState) -> dict:
        started = perf_counter()
        trace_id = state.get("trace_id") or self.recorder.start_trace(state["thread_id"])
        route = route_deterministic(state["message"])
        retry_count = state.get("retry_count", 0)
        last_error = None
        if route == "ambiguous":
            try:
                result = await run_with_retry(
                    lambda: self.model.classify_route(state["message"]),
                    max_retries=settings.max_retries,
                    base_delay_seconds=0.05,
                )
                route = result.value.content
                retry_count += result.retry_count
            except (AgentRuntimeError, InvalidStructuredOutput) as error:
                route = "knowledge"
                last_error = f"{type(error).__name__}: {error}"
        self.recorder.record(
            trace_id,
            node="supervisor",
            status="ok" if not last_error else "degraded",
            latency_ms=int((perf_counter() - started) * 1000),
            retry_count=retry_count,
            error_type=type(last_error).__name__ if isinstance(last_error, Exception) else None,
        )
        return {"trace_id": trace_id, "route": route, "retry_count": retry_count, "last_error": last_error}

    async def _knowledge(self, state: AgentState) -> dict:
        started = perf_counter()
        result = await answer_knowledge(
            state["message"], state.get("department"), self.rag, self.model, settings.max_retries
        )
        self.recorder.record(
            state["trace_id"],
            node="knowledge",
            status="degraded" if result.get("degraded") else "ok",
            latency_ms=int((perf_counter() - started) * 1000),
            doc_ids=result.get("doc_ids", []),
            retry_count=result.get("retry_count", 0),
            error_type=result.get("error_type"),
            input_tokens=result.get("input_tokens"),
            output_tokens=result.get("output_tokens"),
        )
        return {
            "answer": result["answer"],
            "citations": result["citations"],
            "retry_count": state.get("retry_count", 0) + result.get("retry_count", 0),
            "degraded": result.get("degraded", False),
            "status": "completed",
        }

    async def _business(self, state: AgentState) -> dict:
        started = perf_counter()
        try:
            result = await answer_business(
                state.get("user_id", "demo-user"), state["message"], self.tools, self.model, settings.max_retries
            )
            self.recorder.record(
                state["trace_id"], node="business", status="degraded" if result.get("degraded") else "ok",
                latency_ms=int((perf_counter() - started) * 1000), tool="query_orders",
                retry_count=result.get("retry_count", 0), error_type=result.get("error_type"),
                input_tokens=result.get("input_tokens"), output_tokens=result.get("output_tokens")
            )
            return {
                "answer": result["answer"], "tool_result": result["tool_result"],
                "retry_count": state.get("retry_count", 0) + result.get("retry_count", 0),
                "degraded": result.get("degraded", False), "status": "completed"
            }
        except AgentRuntimeError as error:
            self.recorder.record(
                state["trace_id"], node="business", status="failed",
                latency_ms=int((perf_counter() - started) * 1000), tool="query_orders",
                error_type=type(error).__name__
            )
            return {"answer": "业务查询暂不可用，已记录失败信息。", "last_error": str(error), "status": "fallback"}

    async def _ticket(self, state: AgentState) -> dict:
        payload = build_ticket_input(state["message"], state.get("user_id", "demo-user"), state["trace_id"])
        approval_payload = {
            "type": "approval",
            "tool": "create_ticket",
            "risk": "high",
            "message": "该操作会在业务系统创建工单，是否确认执行？",
            "arguments": payload.model_dump(),
        }
        approved = interrupt(approval_payload)
        if not approved:
            self.recorder.record(state["trace_id"], node="ticket", status="cancelled", tool="create_ticket")
            return {"answer": "已取消创建工单。", "status": "cancelled", "pending_action": None}
        result = await run_with_retry(lambda: self.tools.create_ticket(payload), max_retries=settings.max_retries, base_delay_seconds=0.05)
        self.recorder.record(
            state["trace_id"], node="ticket", status="ok", tool="create_ticket", retry_count=result.retry_count
        )
        return {
            "answer": f"工单已创建，编号 {result.value['id']}，状态 {result.value['status']}。",
            "tool_result": result.value,
            "pending_action": None,
            "retry_count": state.get("retry_count", 0) + result.retry_count,
            "status": "completed",
        }

    def _build_langgraph(self):
        builder = StateGraph(AgentState)
        builder.add_node("supervisor", self._classify)
        builder.add_node("knowledge", self._knowledge)
        builder.add_node("business", self._business)
        builder.add_node("ticket", self._ticket)
        builder.add_edge(START, "supervisor")
        builder.add_conditional_edges(
            "supervisor",
            lambda state: state["route"],
            {"knowledge": "knowledge", "business": "business", "ticket": "ticket"},
        )
        builder.add_edge("knowledge", END)
        builder.add_edge("business", END)
        builder.add_edge("ticket", END)
        return builder.compile(checkpointer=InMemorySaver())

    async def run(self, thread_id: str, message: str, user_id: str = "demo-user", department: str | None = None) -> dict:
        initial: AgentState = {
            "thread_id": thread_id,
            "message": message,
            "user_id": user_id,
            "department": department,
            "retry_count": 0,
            "last_error": None,
            "status": "running",
        }
        if self.compiled is not None:
            return await self.compiled.ainvoke(initial, config={"configurable": {"thread_id": thread_id}})
        return await self._run_fallback(initial)

    async def resume(self, thread_id: str, approved: bool) -> dict:
        if self.compiled is not None:
            return await self.compiled.ainvoke(Command(resume=approved), config={"configurable": {"thread_id": thread_id}})
        if thread_id in self._completed:
            return self._completed[thread_id]
        pending = self._pending.get(thread_id)
        if pending is None:
            return {"thread_id": thread_id, "status": "not_waiting", "answer": "没有等待审批的操作。"}
        if not approved:
            result = {"thread_id": thread_id, "trace_id": pending["trace_id"], "status": "cancelled", "answer": "已取消创建工单。"}
            self._pending.pop(thread_id, None)
            self._completed[thread_id] = result
            return result
        retry = await run_with_retry(lambda: self.tools.create_ticket(pending["payload"]), max_retries=settings.max_retries)
        result = {
            "thread_id": thread_id,
            "trace_id": pending["trace_id"],
            "status": "completed",
            "answer": f"工单已创建，编号 {retry.value['id']}。",
            "result": retry.value,
        }
        self.recorder.record(pending["trace_id"], node="ticket", status="ok", tool="create_ticket", retry_count=retry.retry_count)
        self._pending.pop(thread_id, None)
        self._completed[thread_id] = result
        return result

    async def _run_fallback(self, state: AgentState) -> dict:
        classified = await self._classify(state)
        state.update(classified)
        route = state["route"]
        if route == "knowledge":
            state.update(await self._knowledge(state))
            return dict(state)
        if route == "business":
            state.update(await self._business(state))
            return dict(state)
        payload = build_ticket_input(state["message"], state.get("user_id", "demo-user"), state["trace_id"])
        self._pending[state["thread_id"]] = {"payload": payload, "trace_id": state["trace_id"]}
        self.recorder.record(state["trace_id"], node="ticket", status="awaiting_approval", tool="create_ticket")
        return {
            **state,
            "status": "awaiting_approval",
            "pending_action": {
                "tool": "create_ticket",
                "risk": "high",
                "arguments": payload.model_dump(),
            },
            "answer": "创建工单属于写操作，已暂停等待人工确认。",
        }


runtime = WorkflowRuntime()
