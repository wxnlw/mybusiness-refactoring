import asyncio
import math
import random
import time
from email.utils import parsedate_to_datetime

from openai import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError

from app.ai.errors import CheckUnavailable

_MAX_TOTAL_SECONDS = 90.0
_MAX_RETRY_DELAY_SECONDS = 4.0
_RETRYABLE_ERRORS = (APIConnectionError, APITimeoutError, asyncio.TimeoutError)


class RetryPolicy:
    @staticmethod
    def total_timeout(request_timeout: float, retry_count: int) -> float:
        return min(
            _MAX_TOTAL_SECONDS,
            request_timeout * (retry_count + 1) + _MAX_RETRY_DELAY_SECONDS * retry_count,
        )

    @staticmethod
    def should_retry(exc: Exception) -> bool:
        if isinstance(exc, _RETRYABLE_ERRORS + (ValidationError, IndexError)):
            return True
        if isinstance(exc, CheckUnavailable):
            return "incomplete response" in str(exc)
        return isinstance(exc, APIStatusError) and (
            exc.status_code in {408, 429} or 500 <= exc.status_code < 600
        )

    @staticmethod
    def retry_delay(exc: Exception, attempt: int) -> float:
        if isinstance(exc, APIStatusError) and exc.status_code in {429, 503}:
            retry_after = exc.response.headers.get("retry-after")
            if retry_after:
                try:
                    seconds = float(retry_after)
                except ValueError:
                    try:
                        seconds = parsedate_to_datetime(retry_after).timestamp() - time.time()
                    except (ValueError, OverflowError):
                        seconds = math.nan
                if math.isfinite(seconds):
                    return max(seconds, 0)
        backoff = min(0.5 * (2**attempt), _MAX_RETRY_DELAY_SECONDS)
        return random.uniform(backoff * 0.5, backoff)
