"""
============================================
DeepSeek LLM Provider
============================================
DeepSeek API integration (deepseek-chat, deepseek-reasoner).
Follows OpenAI-compatible chat completion specification.
============================================
"""

from app.ai.providers.openai_provider import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    """DeepSeek API provider using OpenAI-compatible endpoints."""

    def __init__(
        self,
        model_name: str = "deepseek-chat",
        api_key: str = "",
        base_url: str = "https://api.deepseek.com",
    ):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)

    @property
    def provider_name(self) -> str:
        return "deepseek"
