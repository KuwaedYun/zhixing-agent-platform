from __future__ import annotations

import httpx
from pydantic import BaseModel, Field
from .validation import ToolPolicy
from ..resilience import ToolTimeoutError


class OrderQueryInput(BaseModel):
    user_id: str = Field(min_length=1, max_length=64)


class TicketCreateInput(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    category: str = Field(default="GENERAL", max_length=64)
    requested_by: str = Field(default="agent-user", max_length=64)
    idempotency_key: str = Field(min_length=4, max_length=128)


class BusinessTools:
    def __init__(self, base_url: str, timeout: float = 8.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.policy = ToolPolicy()

    async def query_orders(self, payload: OrderQueryInput) -> list[dict]:
        self.policy.inspect("query_orders", payload.model_dump())
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.base_url}/api/business/orders", params={"userId": payload.user_id})
                response.raise_for_status()
                return response.json()
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise ToolTimeoutError(str(exc)) from exc

    async def create_ticket(self, payload: TicketCreateInput) -> dict:
        self.policy.inspect("create_ticket", payload.model_dump())
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/tickets",
                    headers={"Idempotency-Key": payload.idempotency_key},
                    json={
                        "title": payload.title,
                        "description": payload.description,
                        "category": payload.category,
                        "requestedBy": payload.requested_by,
                    },
                )
                response.raise_for_status()
                return response.json()
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise ToolTimeoutError(str(exc)) from exc
