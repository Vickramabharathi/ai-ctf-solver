"""
============================================
LLM Provider Factory
============================================
Instantiates and configures LLM providers based on system configuration (.env)
or runtime overrides.
============================================
"""

import logging

from app.ai.base import BaseLLM
from app.ai.providers.claude_provider import ClaudeProvider
from app.ai.providers.deepseek_provider import DeepSeekProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.mock_provider import MockLLMProvider
from app.ai.providers.ollama_provider import OllamaProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.core.config import settings

logger = logging.getLogger(__name__)


def get_llm_provider(
    provider_name: str | None = None,
    model_name: str | None = None,
) -> BaseLLM:
    """
    Factory function resolving the requested or default LLM provider.
    Automatically falls back to MockLLMProvider if MOCK_LLM_MODE is True or in testing mode
    or when API keys are absent.
    """
    chosen_provider = (provider_name or settings.DEFAULT_LLM_PROVIDER).lower()

    if settings.MOCK_LLM_MODE or settings.APP_ENV == "testing" or chosen_provider == "mock":
        logger.info("Using MockLLMProvider for AI reasoning")
        return MockLLMProvider(model_name=model_name or "mock-model")

    if chosen_provider in ("openai", "gpt"):
        return OpenAIProvider(
            model_name=model_name or settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
        )
    if chosen_provider in ("claude", "anthropic"):
        return ClaudeProvider(
            model_name=model_name or settings.ANTHROPIC_MODEL,
            api_key=settings.ANTHROPIC_API_KEY,
        )
    if chosen_provider in ("gemini", "google"):
        return GeminiProvider(
            model_name=model_name or settings.GEMINI_MODEL,
            api_key=settings.GEMINI_API_KEY,
        )
    if chosen_provider == "deepseek":
        return DeepSeekProvider(
            model_name=model_name or settings.DEEPSEEK_MODEL,
            api_key=settings.DEEPSEEK_API_KEY,
        )
    if chosen_provider == "ollama":
        return OllamaProvider(
            model_name=model_name or settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
        )

    logger.warning(
        f"Unknown provider '{chosen_provider}', falling back to MockLLMProvider"
    )
    return MockLLMProvider(model_name=model_name or "mock-model")
