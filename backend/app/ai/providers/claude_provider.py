"""
============================================
Claude (Anthropic) LLM Provider
============================================
Communicates with Anthropic API (e.g. claude-3-5-sonnet, claude-3-5-haiku).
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


class ClaudeProvider(BaseLLM):
    """Anthropic Claude API integration."""

    def __init__(
        self,
        model_name: str = "claude-3-5-sonnet-20241022",
        api_key: str = "",
        base_url: str = "https://api.anthropic.com/v1",
    ):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)
        self.retry_manager = RetryManager(max_retries=3)

    @property
    def provider_name(self) -> str:
        return "claude"

    async def _send_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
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
        system_prompt = ""
        user_assistant_messages = []
        for m in messages:
            if m.role == "system":
                system_prompt += m.content + "\n"
            else:
                user_assistant_messages.append({"role": m.role, "content": m.content})

        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": user_assistant_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_prompt:
            payload["system"] = system_prompt.strip()

        raw = await self.retry_manager.execute_with_retry(
            self._send_request,
            payload,
            retryable_exceptions=(httpx.HTTPStatusError, httpx.RequestError),
        )

        latency_ms = int((time.time() - start_time) * 1000)
        content_blocks = raw.get("content", [])
        content = "".join([b.get("text", "") for b in content_blocks if b.get("type") == "text"])
        usage_dict = raw.get("usage", {})

        return LLMResponse(
            content=content,
            model=self.model_name,
            provider=self.provider_name,
            usage=TokenUsage(
                prompt_tokens=usage_dict.get("input_tokens", 0),
                completion_tokens=usage_dict.get("output_tokens", 0),
                total_tokens=usage_dict.get("input_tokens", 0) + usage_dict.get("output_tokens", 0),
            ),
            latency_ms=latency_ms,
            finish_reason=raw.get("stop_reason", "end_turn"),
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
        response = await self.generate(augmented, temperature, max_tokens, **kwargs)
        structured = ResponseParser.parse_structured(response.content, schema)
        return structured, response
