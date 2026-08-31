import asyncio
from app.graph import WorkflowRuntime
from app.model_client import ModelResponse
from app.ingestion import DocumentInput
from app.rag import RAGService
from app.rerank import LexicalReranker
from app.testing_fakes import HashEmbedder, InMemoryVectorStore


class FakeModel:
    async def chat(self, messages, temperature=0.0):
        return ModelResponse("基于资料回答 [1]", 10, 5)
    async def classify_route(self, message):
        return ModelResponse("knowledge", 3, 1)


class FakeTools:
    def __init__(self):
        self.created = []
    async def query_orders(self, payload):
        return [{"orderNo": "ZX-1", "status": "PAID"}]
    async def create_ticket(self, payload):
        self.created.append(payload.idempotency_key)
        return {"id": 7, "status": "OPEN", "title": payload.title}


def build_runtime():
    rag = RAGService(HashEmbedder(), InMemoryVectorStore(), LexicalReranker())
    rag.ingest_documents([DocumentInput(doc_id="vpn", title="VPN", text="VPN 先检查账号。", source="it.md", department="IT")])
    tools = FakeTools()
    return WorkflowRuntime(model=FakeModel(), rag=rag, tools=tools, force_fallback=True), tools


def test_ticket_pauses_before_side_effect_and_duplicate_resume_does_not_repeat_write():
    runtime, tools = build_runtime()
    first = asyncio.run(runtime.run("thread-1", "帮我创建一个 VPN 故障工单", "demo-user", "IT"))
    assert first["status"] == "awaiting_approval"
    assert tools.created == []

    resumed = asyncio.run(runtime.resume("thread-1", True))
    assert resumed["status"] == "completed"
    assert resumed["result"]["id"] == 7
    assert len(tools.created) == 1

    duplicate = asyncio.run(runtime.resume("thread-1", True))
    assert duplicate["status"] == "completed"
    assert len(tools.created) == 1
