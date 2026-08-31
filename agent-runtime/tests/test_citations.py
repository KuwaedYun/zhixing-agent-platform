from app.ingestion import DocumentInput
from app.rag import RAGService
from app.rerank import LexicalReranker
from app.testing_fakes import HashEmbedder, InMemoryVectorStore


def test_citation_ids_survive_retrieval_and_rerank():
    service = RAGService(HashEmbedder(), InMemoryVectorStore(), LexicalReranker())
    service.ingest_documents([
        DocumentInput(doc_id="policy-7", title="报销制度", text="差旅报销需要在三十天内提交发票。", source="finance-policy.md", department="FINANCE")
    ])
    hits = service.retrieve("差旅报销发票", metadata={"department": "FINANCE"}, top_k=3)
    payload = service.build_context(hits)
    assert payload["citations"][0]["doc_id"] == "policy-7"
    assert payload["citations"][0]["source"] == "finance-policy.md"
    assert "[1]" in payload["context"]
