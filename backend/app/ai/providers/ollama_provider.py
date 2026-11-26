"""
============================================
Ollama Local LLM Provider
============================================
Supports locally hosted open-source models (Llama 3, Mistral, Qwen) via Ollama.
============================================
"""

import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.ai.accounting.token_counter import TokenCounter
from app.ai.base import BaseLLM, LLMMessage, LLMResponse, TokenUsage
from app.ai.parsers.response_parser import ResponseParser
from app.ai.resilience.retry_manager import RetryManager

T = TypeVar("T", bound=BaseModel)


class OllamaProvider(BaseLLM):
    """Local inference via Ollama server."""

    def __init__(
        self,
        model_name: str = "llama3",
        api_key: str = "",
        base_url: str = "http://localhost:11434",
    ):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)
        self.retry_manager = RetryManager(max_retries=2)

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def _send_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}/api/chat"
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json()

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        start_time = time.time()
        payload = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        raw = await self.retry_manager.execute_with_retry(
            self._send_request,
            payload,
            retryable_exceptions=(httpx.HTTPStatusError, httpx.RequestError),
        )

        latency_ms = int((time.time() - start_time) * 1000)
        content = raw.get("message", {}).get("content", "")

        p_tokens = raw.get("prompt_eval_count") or TokenCounter.count_messages_tokens(messages)
        c_tokens = raw.get("eval_count") or TokenCounter.count_tokens(content)

        return LLMResponse(
            content=content,
            model=self.model_name,
            provider=self.provider_name,
            usage=TokenUsage(
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                total_tokens=p_tokens + c_tokens,
            ),
            latency_ms=latency_ms,
            finish_reason="stop",
            raw_response=raw,
        )

    async def generate_structured(
        self,
        messages: list[LLMMessage],
        schema: type[T],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> tuple[T, LLMResponse]:
        schema_json = schema.model_json_schema()
        system_instruction = LLMMessage(
            role="system",
            content=f"You must respond ONLY with a valid JSON object matching this schema:\n{schema_json}",
        )
        augmented = [system_instruction] + messages
        response = await self.generate(augmented, temperature, max_tokens, format="json")
        structured = ResponseParser.parse_structured(response.content, schema)
        return structured, response
