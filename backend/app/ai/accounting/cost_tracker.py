"""
============================================
Cost Tracker Module
============================================
Maintains price matrices per provider/model and calculates USD costs.
============================================
"""

from typing import NamedTuple


class ModelPricing(NamedTuple):
    prompt_usd_per_million: float
    completion_usd_per_million: float


# Pricing per 1M tokens (Updated industry rates as of 2025/2026)
PRICING_CATALOG: dict[str, ModelPricing] = {
    # OpenAI
    "gpt-4o": ModelPricing(2.50, 10.00),
    "gpt-4o-mini": ModelPricing(0.15, 0.60),
    "o1": ModelPricing(15.00, 60.00),
    "o3-mini": ModelPricing(1.10, 4.40),
    # Anthropic
    "claude-3-5-sonnet-20241022": ModelPricing(3.00, 15.00),
    "claude-3-5-haiku-20241022": ModelPricing(0.80, 4.00),
    # Google
    "gemini-1.5-pro": ModelPricing(1.25, 5.00),
    "gemini-1.5-flash": ModelPricing(0.075, 0.30),
    "gemini-2.0-flash": ModelPricing(0.10, 0.40),
    # DeepSeek
    "deepseek-chat": ModelPricing(0.14, 0.28),
    "deepseek-reasoner": ModelPricing(0.55, 2.19),
    # Local / Ollama / Mock
    "llama3": ModelPricing(0.00, 0.00),
    "llama3:8b": ModelPricing(0.00, 0.00),
    "mistral": ModelPricing(0.00, 0.00),
    "qwen": ModelPricing(0.00, 0.00),
    "mock-model": ModelPricing(0.00, 0.00),
}


class CostTracker:
    """Calculates financial costs incurred by LLM inferences."""

    @staticmethod
    def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """Returns the cost in USD for the given token count."""
        pricing = PRICING_CATALOG.get(model)
        if not pricing:
            # Fallback to nearest matching model family
            for known_model, rates in PRICING_CATALOG.items():
                if known_model in model:
                    pricing = rates
                    break
        if not pricing:
            return 0.0

        prompt_cost = (prompt_tokens / 1_000_000.0) * pricing.prompt_usd_per_million
        completion_cost = (completion_tokens / 1_000_000.0) * pricing.completion_usd_per_million
        return round(prompt_cost + completion_cost, 6)
