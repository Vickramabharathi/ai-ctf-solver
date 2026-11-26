"""
============================================
Gemini (Google) LLM Provider
============================================
Communicates with Google Generative AI API (gemini-1.5-pro, gemini-1.5-flash, gemini-2.0-flash).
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


class GeminiProvider(BaseLLM):
    """Google Gemini API integration."""

    def __init__(
        self,
        model_name: str = "gemini-1.5-pro",
        api_key: str = "",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
    ):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)
        self.retry_manager = RetryManager(max_retries=3)

    @property
    def provider_name(self) -> str:
        return "gemini"

    async def _send_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}/models/{self.model_name}:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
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

        system_instruction = None
        contents = []
        for m in messages:
            if m.role == "system":
                system_instruction = {"parts": [{"text": m.content}]}
            else:
                role = "user" if m.role == "user" else "model"
                contents.append({"role": role, "parts": [{"text": m.content}]})

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        raw = await self.retry_manager.execute_with_retry(
            self._send_request,
            payload,
            retryable_exceptions=(httpx.HTTPStatusError, httpx.RequestError),
        )

        latency_ms = int((time.time() - start_time) * 1000)
        candidates = raw.get("candidates", [{}])
        content_parts = candidates[0].get("content", {}).get("parts", [{}])
        content = "".join([p.get("text", "") for p in content_parts])
        usage_meta = raw.get("usageMetadata", {})

        return LLMResponse(
            content=content,
            model=self.model_name,
            provider=self.provider_name,
            usage=TokenUsage(
                prompt_tokens=usage_meta.get("promptTokenCount", 0),
                completion_tokens=usage_meta.get("candidatesTokenCount", 0),
                total_tokens=usage_meta.get("totalTokenCount", 0),
            ),
            latency_ms=latency_ms,
            finish_reason=candidates[0].get("finishReason", "STOP"),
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
