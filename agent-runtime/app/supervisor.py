from __future__ import annotations

import re
from typing import Literal

Route = Literal["knowledge", "business", "ticket", "ambiguous"]

TICKET_WORDS = ("工单", "报修", "提交问题", "创建", "故障单", "ticket")
BUSINESS_WORDS = ("订单", "业务数据", "销售", "金额", "状态", "查询我的", "最近的订单", "order")
KNOWLEDGE_WORDS = ("制度", "政策", "说明", "怎么", "如何", "vpn", "报销", "年假", "文档", "知识库")


def route_deterministic(message: str) -> Route:
    text = re.sub(r"\s+", "", message.lower())
    if any(word in text for word in TICKET_WORDS):
        return "ticket"
    if any(word in text for word in BUSINESS_WORDS):
        return "business"
    if any(word in text for word in KNOWLEDGE_WORDS):
        return "knowledge"
    return "ambiguous"
