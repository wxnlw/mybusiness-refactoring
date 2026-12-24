"""Characterization tests for DeepSeek retry policy before extracting RetryPolicy."""

import math
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from unittest.mock import patch

import httpx
from openai import APIConnectionError, APIStatusError, APITimeoutError

from app.ai.client import CheckUnavailable, DeepSeekClient
from app.ai.retry import RetryPolicy


def status_error(status, headers=None):
    request = httpx.Request("POST", "https://provider.invalid")
    response = httpx.Response(status, request=request, headers=headers or {})
    return APIStatusError("provider error", response=response, body=None)


class RetryPolicyCharacterizationTests(unittest.TestCase):
    def test_time_budget_covers_attempts_and_backoff_but_caps_at_ninety_seconds(self):
        self.assertEqual(RetryPolicy.total_timeout(1, 0), 1)
        self.assertEqual(RetryPolicy.total_timeout(1, 2), 11)
        self.assertEqual(RetryPolicy.total_timeout(60, 3), 90)

    def test_retryable_http_statuses_are_408_429_and_server_errors(self):
        for status in (408, 429, 500, 503, 599):
            with self.subTest(status=status):
                self.assertTrue(DeepSeekClient._should_retry(status_error(status)))

    def test_non_retryable_http_statuses_are_not_retried(self):
        for status in (400, 401, 403, 404, 422):
            with self.subTest(status=status):
                self.assertFalse(DeepSeekClient._should_retry(status_error(status)))

    def test_connection_and_timeout_errors_are_retryable(self):
        request = httpx.Request("POST", "https://provider.invalid")
        for error in (APIConnectionError(request=request), APITimeoutError(request=request), TimeoutError()):
            with self.subTest(error=type(error).__name__):
                self.assertTrue(DeepSeekClient._should_retry(error))

    def test_incomplete_response_is_retryable_but_other_unavailable_errors_are_not(self):
        self.assertTrue(DeepSeekClient._should_retry(CheckUnavailable("DeepSeek returned an incomplete response")))
        self.assertFalse(DeepSeekClient._should_retry(CheckUnavailable("credentials missing")))

    def test_rate_limit_numeric_retry_after_is_honored_and_clamped_at_zero(self):
        self.assertEqual(DeepSeekClient._retry_delay(status_error(429, {"retry-after": "2.5"}), 0), 2.5)
        self.assertEqual(DeepSeekClient._retry_delay(status_error(503, {"retry-after": "-4"}), 1), 0)

    def test_rate_limit_http_date_retry_after_is_parsed_against_current_time(self):
        future = format_datetime(datetime.fromtimestamp(1030, tz=timezone.utc), usegmt=True)
        with patch("app.ai.client.time.time", return_value=1000):
            delay = DeepSeekClient._retry_delay(status_error(429, {"retry-after": future}), 0)
        self.assertEqual(delay, 30)

    def test_malformed_and_non_finite_retry_after_use_exponential_jitter(self):
        for header in ("later", "NaN", "Infinity"):
            with self.subTest(header=header), patch("app.ai.retry.random.uniform", return_value=0.4) as uniform:
                delay = DeepSeekClient._retry_delay(status_error(503, {"retry-after": header}), 1)
            self.assertEqual(delay, 0.4)
            uniform.assert_called_once_with(0.5, 1.0)

    def test_backoff_grows_by_attempt_and_caps_before_jitter(self):
        expected_ranges = [(0.25, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (2.0, 4.0)]
        for attempt, bounds in enumerate(expected_ranges):
            with self.subTest(attempt=attempt), patch("app.ai.retry.random.uniform", return_value=bounds[1]) as uniform:
                delay = DeepSeekClient._retry_delay(status_error(500), attempt)
            self.assertEqual(delay, bounds[1])
            uniform.assert_called_once_with(*bounds)

    def test_retry_after_parser_handles_overflow_as_fallback(self):
        with patch("app.ai.retry.random.uniform", return_value=0.25) as uniform:
            delay = DeepSeekClient._retry_delay(status_error(429, {"retry-after": "1e9999"}), 0)
        self.assertTrue(math.isfinite(delay))
        self.assertEqual(delay, 0.25)
        uniform.assert_called_once_with(0.25, 0.5)


if __name__ == "__main__":
    unittest.main()
