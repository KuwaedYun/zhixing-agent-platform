import asyncio
from app.agents.knowledge import answer_knowledge
from app.ingestion import DocumentInput
from app.rag import RAGService
from app.rerank import LexicalReranker
from app.testing_fakes import HashEmbedder, InMemoryVectorStore
from app.resilience import TransientModelError


class BrokenModel:
    async def chat(self, messages, temperature=0.0):
        raise TransientModelError("model offline")


def test_knowledge_agent_degrades_to_retrieved_evidence_when_model_is_down():
    rag = RAGService(HashEmbedder(), InMemoryVectorStore(), LexicalReranker())
    rag.ingest_documents([
        DocumentInput(doc_id="vpn", title="VPN", text="VPN 故障先检查账号状态。", source="it.md", department="IT")
    ])
    result = asyncio.run(answer_knowledge("VPN 故障怎么办", "IT", rag, BrokenModel(), max_retries=1))
    assert result["degraded"] is True
    assert result["citations"][0]["doc_id"] == "vpn"
    assert "模型暂不可用" in result["answer"]
