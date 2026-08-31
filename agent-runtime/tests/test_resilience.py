import asyncio
import pytest
from app.resilience import TransientModelError, InvalidStructuredOutput, run_with_retry


def test_transient_failure_is_retried_then_succeeds():
    attempts = {"count": 0}
    async def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise TransientModelError("timeout")
        return "ok"
    result = asyncio.run(run_with_retry(flaky, max_retries=2))
    assert result.value == "ok"
    assert result.retry_count == 2


def test_validation_failure_is_not_retried():
    attempts = {"count": 0}
    async def invalid():
        attempts["count"] += 1
        raise InvalidStructuredOutput("bad json")
    with pytest.raises(InvalidStructuredOutput):
        asyncio.run(run_with_retry(invalid, max_retries=5))
    assert attempts["count"] == 1
