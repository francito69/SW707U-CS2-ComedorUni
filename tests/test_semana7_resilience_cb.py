import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from src.shared.push import expo_push_breaker, send_push
from src.shared.resilience import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
    retry_with_backoff,
)


def test_circuit_breaker_transitions_closed_open_half_open_closed():
    now = [100.0]
    cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout=10.0, clock=lambda: now[0])
    assert cb.state == CircuitState.CLOSED
    assert cb.allow_request() is True

    cb.record_failure()
    assert cb.state == CircuitState.CLOSED

    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    assert cb.allow_request() is False

    now[0] += 10.0
    assert cb.state == CircuitState.HALF_OPEN
    assert cb.allow_request() is True

    cb.record_success()
    assert cb.state == CircuitState.CLOSED


def test_circuit_breaker_half_open_reopens_on_failure():
    now = [0.0]
    cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=5.0, clock=lambda: now[0])
    cb.record_failure()
    assert cb.state == CircuitState.OPEN

    now[0] = 5.0
    assert cb.state == CircuitState.HALF_OPEN

    cb.record_failure()
    assert cb.state == CircuitState.OPEN


def test_circuit_breaker_execute_async_rejects_when_open():
    cb = CircuitBreaker("svc", failure_threshold=1, recovery_timeout=60.0)
    cb.record_failure()

    async def call():
        return "ok"

    with pytest.raises(CircuitBreakerOpenError):
        asyncio.run(cb.execute_async(call))


def test_retry_with_backoff_succeeds_after_transient_failures():
    attempts = [0]
    delays = []

    async def fake_sleep(d: float):
        delays.append(d)

    async def flaky():
        attempts[0] += 1
        if attempts[0] < 3:
            raise RuntimeError("transient")
        return "ok"

    result = asyncio.run(
        retry_with_backoff(flaky, max_attempts=3, base_delay=0.1, jitter=False, sleep_fn=fake_sleep)
    )
    assert result == "ok"
    assert attempts[0] == 3
    assert delays == [0.1, 0.2]


def test_retry_with_backoff_exhausted_raises():
    async def always_fail():
        raise ValueError("boom")

    async def noop_sleep(_: float):
        return None

    with pytest.raises(ValueError, match="boom"):
        asyncio.run(retry_with_backoff(always_fail, max_attempts=2, sleep_fn=noop_sleep))


def test_send_push_degrades_when_breaker_open():
    expo_push_breaker.record_success()
    for _ in range(expo_push_breaker.failure_threshold):
        expo_push_breaker.record_failure()

    with patch("src.shared.push._post_expo", new_callable=AsyncMock) as mock_post:
        asyncio.run(send_push("ExponentPushToken[abc]", "Hola", "Turno listo"))
        mock_post.assert_not_called()

    expo_push_breaker.record_success()


def test_send_push_retries_and_degrades_on_http_error():
    expo_push_breaker.record_success()
    with patch("src.shared.push._post_expo", side_effect=httpx.ConnectError("down")) as mock_post:
        asyncio.run(send_push("ExponentPushToken[abc]", "Hola", "Turno listo"))
        assert mock_post.call_count == 2
    expo_push_breaker.record_success()
