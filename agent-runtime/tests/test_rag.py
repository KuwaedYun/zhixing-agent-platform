from app.ingestion import DocumentInput, chunk_document
from app.rag import RAGService
from app.testing_fakes import HashEmbedder, InMemoryVectorStore
from app.rerank import LexicalReranker


def test_chunking_preserves_metadata_and_overlap():
    doc = DocumentInput(
        doc_id="vpn-1",
        title="VPN 使用说明",
        text="A" * 620,
        source="it-handbook.pdf",
        department="IT",
        updated_at="2026-08-01T00:00:00Z",
    )
    chunks = chunk_document(doc, chunk_size=300, overlap=60)
    assert len(chunks) == 3
    assert chunks[0].metadata["source"] == "it-handbook.pdf"
    assert chunks[0].metadata["department"] == "IT"
    assert chunks[0].text[-60:] == chunks[1].text[:60]


def test_retrieve_applies_department_filter_and_top_k():
    service = RAGService(HashEmbedder(), InMemoryVectorStore(), LexicalReranker())
    service.ingest_documents([
        DocumentInput(doc_id="it", title="VPN", text="VPN 连接失败请检查账号和客户端版本", source="it.md", department="IT"),
        DocumentInput(doc_id="hr", title="年假", text="员工年假按司龄计算", source="hr.md", department="HR"),
    ])
    hits = service.retrieve("VPN 客户端", metadata={"department": "IT"}, top_k=1)
    assert len(hits) == 1
    assert hits[0].metadata["department"] == "IT"
    assert hits[0].doc_id == "it"
