"""
============================================
OpenAI LLM Provider
============================================
Communicates with OpenAI API (e.g. gpt-4o, gpt-4o-mini, o3-mini).
============================================
"""

import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.ai.base import BaseLLM, LLMMessage, LLMResponse, TokenUsage
from app.ai.parsers.response_parser import ResponseParser
from app.ai.resilience.retry_manager import RetryManager

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(BaseLLM):
    """OpenAI API integration for production cloud reasoning."""

    def __init__(
        self,
        model_name: str = "gpt-4o",
        api_key: str = "",
        base_url: str = "https://api.openai.com/v1",
    ):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)
        self.retry_manager = RetryManager(max_retries=3)

    @property
    def provider_name(self) -> str:
        return "openai"

    async def _send_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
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
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        raw = await self.retry_manager.execute_with_retry(
            self._send_request,
            payload,
            retryable_exceptions=(httpx.HTTPStatusError, httpx.RequestError),
        )

        latency_ms = int((time.time() - start_time) * 1000)
        choice = raw.get("choices", [{}])[0]
        content = choice.get("message", {}).get("content", "")
        usage_dict = raw.get("usage", {})

        return LLMResponse(
            content=content,
            model=self.model_name,
            provider=self.provider_name,
            usage=TokenUsage(
                prompt_tokens=usage_dict.get("prompt_tokens", 0),
                completion_tokens=usage_dict.get("completion_tokens", 0),
                total_tokens=usage_dict.get("total_tokens", 0),
            ),
            latency_ms=latency_ms,
            finish_reason=choice.get("finish_reason", "stop"),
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
        # Enforce json response formatting
        schema_json = schema.model_json_schema()
        system_instruction = LLMMessage(
            role="system",
            content=(
                "You must respond ONLY with a valid JSON object strictly conforming to this schema:\n"
                f"{schema_json}"
            ),
        )
        augmented_messages = [system_instruction] + messages
        response = await self.generate(augmented_messages, temperature, max_tokens, **kwargs)
        structured = ResponseParser.parse_structured(response.content, schema)
        return structured, response
