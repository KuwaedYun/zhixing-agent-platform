from __future__ import annotations

from time import perf_counter
from typing import Any
from ..resilience import AgentRuntimeError, run_with_retry


async def answer_knowledge(message: str, department: str | None, rag, model, max_retries: int = 2) -> dict[str, Any]:
    metadata = {"department": department} if department else None
    hits = rag.retrieve(message, metadata=metadata, top_k=4)
    evidence = rag.build_context(hits)
    if not hits:
        return {
            "answer": "知识库暂未检索到可引用的资料，我没有直接编造答案。",
            "citations": [],
            "doc_ids": [],
            "retry_count": 0,
            "degraded": False,
            "input_tokens": None,
            "output_tokens": None,
        }

    prompt = (
        "你是企业知识助手。只能根据给定资料回答；每个关键结论用 [1]、[2] 形式引用来源。"
        "如果资料不足，明确说资料不足。\n\n"
        f"资料：\n{evidence['context']}\n\n问题：{message}"
    )

    async def call_model():
        return await model.chat([
            {"role": "system", "content": "回答必须基于提供的企业资料并保留引用编号。"},
            {"role": "user", "content": prompt},
        ])

    try:
        result = await run_with_retry(call_model, max_retries=max_retries, base_delay_seconds=0.05)
        return {
            "answer": result.value.content,
            "citations": evidence["citations"],
            "doc_ids": [item["doc_id"] for item in evidence["citations"]],
            "retry_count": result.retry_count,
            "degraded": False,
            "input_tokens": result.value.input_tokens,
            "output_tokens": result.value.output_tokens,
        }
    except AgentRuntimeError as error:
        snippets = "；".join(f"[{c['index']}] {c['title']}" for c in evidence["citations"][:3])
        return {
            "answer": f"模型暂不可用，但检索链路正常。已找到相关资料：{snippets}。请稍后重试生成回答。",
            "citations": evidence["citations"],
            "doc_ids": [item["doc_id"] for item in evidence["citations"]],
            "retry_count": max_retries,
            "degraded": True,
            "error_type": type(error).__name__,
            "input_tokens": None,
            "output_tokens": None,
        }
