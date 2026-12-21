"""Retry, timeout and input validation helpers for external data calls."""
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")

# A timed-out call cannot be killed; it finishes in the background on this pool.
_pool = ThreadPoolExecutor(max_workers=8)
_SYMBOL = re.compile(r"[A-Z0-9.&^=-]{1,20}")


def normalize_symbol(symbol: str) -> str:
    """Upper-case a ticker and reject anything that is not ticker-shaped."""
    cleaned = symbol.strip().upper()
    if not _SYMBOL.fullmatch(cleaned):
        raise ValueError(f"Invalid ticker symbol: {symbol!r}")
    return cleaned


def call_with_retry(
    fn: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay: float = 0.5,
    timeout: float = 10.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Run fn with a per-attempt timeout and exponential backoff between attempts."""
    for attempt in range(1, attempts + 1):
        try:
            return _pool.submit(fn).result(timeout=timeout)
        except Exception as error:
            logger.warning("Attempt %d/%d failed: %r", attempt, attempts, error)
            if attempt == attempts:
                raise
            sleep(base_delay * 2 ** (attempt - 1))
    raise ValueError("attempts must be at least 1")
