"""
============================================
AI Abstraction Layer Base Definitions
============================================
Defines standardized message, usage, response models,
and the abstract BaseLLM interface.
============================================
"""

from abc import ABC, abstractmethod
from typing import Any, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)


class LLMMessage(BaseModel):
    """Represents a conversational message sent to/from an LLM."""

    role: str = Field(description="Role: 'system', 'user', or 'assistant'")
    content: str = Field(description="Message text payload")


class TokenUsage(BaseModel):
    """Token consumption metrics for an LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMResponse(BaseModel):
    """Standardized response container across all LLM providers."""

    content: str
    model: str
    provider: str
    usage: TokenUsage = Field(default_factory=TokenUsage)
    latency_ms: int = 0
    finish_reason: str = "stop"
    raw_response: dict[str, Any] = Field(default_factory=dict)


class BaseLLM(ABC):
    """
    Abstract base class for all LLM providers (Cloud & Local).
    Ensures unified parameter signatures, error resilience, and output structure.
    """

    def __init__(self, model_name: str, api_key: str = "", base_url: str = ""):
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Returns the provider identifier (e.g. 'openai', 'claude', 'gemini', 'ollama')."""
        raise NotImplementedError

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        """Generates raw text response for given messages."""
        raise NotImplementedError

    @abstractmethod
    async def generate_structured(
        self,
        messages: list[LLMMessage],
        schema: type[T],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> tuple[T, LLMResponse]:
        """Generates and validates structured output matching a Pydantic schema."""
        raise NotImplementedError
