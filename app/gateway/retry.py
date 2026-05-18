"""Exponential backoff retry for transient upstream failures."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

import httpx

from app.core.config import Settings

T = TypeVar("T")


async def with_retry(
    fn: Callable[[], Awaitable[T]],
    *,
    settings: Settings,
    retryable_exceptions: tuple[type[Exception], ...] = (
        httpx.TimeoutException,
        httpx.ConnectError,
        httpx.ReadError,
    ),
) -> T:
    max_retries = settings.circuit_breaker_max_retries
    delay = 0.1
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return await fn()
        except retryable_exceptions as exc:
            last_error = exc
            if attempt >= max_retries:
                break
            await asyncio.sleep(delay)
            delay *= 2

    assert last_error is not None
    raise last_error
