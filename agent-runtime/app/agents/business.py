from __future__ import annotations

import json
from typing import Any
from ..resilience import AgentRuntimeError, run_with_retry
from ..tools.business_tools import OrderQueryInput


async def answer_business(user_id: str, question: str, tools, model, max_retries: int = 2) -> dict[str, Any]:
    orders = await tools.query_orders(OrderQueryInput(user_id=user_id))

    async def call_model():
        return await model.chat([
            {"role": "system", "content": "根据给定业务数据回答，不要虚构不存在的订单。"},
            {"role": "user", "content": f"业务数据={json.dumps(orders, ensure_ascii=False)}\n问题={question}"},
        ])

    try:
        result = await run_with_retry(call_model, max_retries=max_retries, base_delay_seconds=0.05)
        return {
            "answer": result.value.content,
            "tool": "query_orders",
            "tool_result": orders,
            "retry_count": result.retry_count,
            "degraded": False,
            "input_tokens": result.value.input_tokens,
            "output_tokens": result.value.output_tokens,
        }
    except AgentRuntimeError as error:
        return {
            "answer": "模型暂不可用，下面返回受控业务接口的原始结果。",
            "tool": "query_orders",
            "tool_result": orders,
            "retry_count": max_retries,
            "degraded": True,
            "error_type": type(error).__name__,
            "input_tokens": None,
            "output_tokens": None,
        }
