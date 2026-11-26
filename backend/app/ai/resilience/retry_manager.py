"""
============================================
Retry Manager Module
============================================
Implements robust exponential backoff with jitter for handling
rate limits (HTTP 429), server errors (500/503), and network drops.
============================================
"""

import asyncio
import logging
import random
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")


class RetryManager:
    """Manages resilient async invocations with exponential backoff and jitter."""

    def __init__(
        self,
        max_retries: int = 3,
        initial_backoff: float = 1.0,
        backoff_multiplier: float = 2.0,
        jitter_range: tuple[float, float] = (0.1, 0.5),
    ):
        self.max_retries = max_retries
        self.initial_backoff = initial_backoff
        self.backoff_multiplier = backoff_multiplier
        self.jitter_range = jitter_range

    async def execute_with_retry(
        self,
        func: Callable[..., Coroutine[Any, Any, T]],
        *args: Any,
        retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
        **kwargs: Any,
    ) -> T:
        """
        Executes an asynchronous callable, retrying on specified exceptions with backoff.
        """
        backoff = self.initial_backoff
        last_exception: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except retryable_exceptions as exc:
                last_exception = exc
                if attempt == self.max_retries:
                    logger.error(
                        f"RetryManager: Max retries ({self.max_retries}) exhausted. Last error: {exc}"
                    )
                    raise exc

                jitter = random.uniform(*self.jitter_range)  # noqa: S311
                sleep_duration = backoff + jitter
                logger.warning(
                    f"RetryManager: Attempt {attempt}/{self.max_retries} failed ({exc}). "
                    f"Retrying in {sleep_duration:.2f}s..."
                )
                await asyncio.sleep(sleep_duration)
                backoff *= self.backoff_multiplier

        if last_exception:
            raise last_exception
        raise RuntimeError("Unexpected RetryManager state")
