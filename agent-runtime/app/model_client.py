from __future__ import annotations

from dataclasses import dataclass
import httpx
from .resilience import InvalidStructuredOutput, TransientModelError


@dataclass
class ModelResponse:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class OpenAICompatibleModel:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 30.0):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    async def chat(self, messages: list[dict], temperature: float = 0.0) -> ModelResponse:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"model": self.model, "messages": messages, "temperature": temperature},
                )
                response.raise_for_status()
                payload = response.json()
        except (httpx.TimeoutException, httpx.ConnectError) as exc:
            raise TransientModelError(str(exc)) from exc
        try:
            usage = payload.get("usage") or {}
            return ModelResponse(
                content=str(payload["choices"][0]["message"]["content"]),
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
            )
        except (KeyError, IndexError, TypeError) as exc:
            raise InvalidStructuredOutput("model response does not match chat-completions schema") from exc

    async def classify_route(self, message: str) -> ModelResponse:
        response = await self.chat([
            {"role": "system", "content": "Classify into exactly one word: knowledge, business, or ticket."},
            {"role": "user", "content": message},
        ])
        label = response.content.strip().lower()
        if label not in {"knowledge", "business", "ticket"}:
            raise InvalidStructuredOutput(f"unexpected route: {label}")
        return ModelResponse(label, response.input_tokens, response.output_tokens)
