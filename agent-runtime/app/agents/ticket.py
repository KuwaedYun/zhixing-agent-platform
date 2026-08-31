from __future__ import annotations

from ..tools.business_tools import TicketCreateInput


def build_ticket_input(message: str, user_id: str, idempotency_key: str) -> TicketCreateInput:
    title = message.strip()
    if len(title) > 200:
        title = title[:197] + "..."
    return TicketCreateInput(
        title=title,
        description=f"由知行 Agent 根据用户请求生成：{message}",
        category="AGENT_ASSISTED",
        requested_by=user_id,
        idempotency_key=idempotency_key,
    )
