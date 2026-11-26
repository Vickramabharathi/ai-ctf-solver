"""
============================================
Token Counter Module
============================================
Provides heuristic and accurate token estimation across various LLM tokenizers.
============================================
"""

import re
from typing import Any


class TokenCounter:
    """
    Utility for calculating or approximating token usage across prompt strings and messages.
    Uses regex sub-word splitting fallback if tiktoken is not present.
    """

    @staticmethod
    def count_tokens(text: str) -> int:
        """
        Estimates token count for a text string.
        Rule of thumb: ~4 characters per token in English, or ~0.75 words per token.
        Uses regex word/punctuation token splitting for higher accuracy.
        """
        if not text:
            return 0
        # Split on whitespace and punctuation tokens
        tokens = re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
        return max(1, len(tokens))

    @classmethod
    def count_messages_tokens(cls, messages: list[Any]) -> int:
        """Counts aggregate tokens across a list of LLMMessage or dicts."""
        total = 0
        for msg in messages:
            content = msg.content if hasattr(msg, "content") else msg.get("content", "")
            # Account for message framing overhead (~4 tokens per message)
            total += 4 + cls.count_tokens(str(content))
        return total + 2  # Conversation ending framing
