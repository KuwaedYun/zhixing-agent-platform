from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable, Generic, TypeVar

T = TypeVar("T")


class AgentRuntimeError(RuntimeError):
    pass


class TransientModelError(AgentRuntimeError):
    pass


class ToolTimeoutError(AgentRuntimeError):
    pass


class InvalidStructuredOutput(AgentRuntimeError):
    pass


class PolicyDenied(AgentRuntimeError):
    pass


@dataclass
class RetryResult(Generic[T]):
    value: T
    retry_count: int


async def run_with_retry(
    operation: Callable[[], Awaitable[T]],
    max_retries: int = 2,
    base_delay_seconds: float = 0.0,
) -> RetryResult[T]:
    retries = 0
    while True:
        try:
            return RetryResult(await operation(), retries)
        except (TransientModelError, ToolTimeoutError):
            if retries >= max_retries:
                raise
            retries += 1
            if base_delay_seconds:
                await asyncio.sleep(base_delay_seconds * retries)
