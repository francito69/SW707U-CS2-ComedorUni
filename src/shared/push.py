import logging

import httpx

from .resilience import CircuitBreaker, CircuitBreakerOpenError, retry_with_backoff

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
log = logging.getLogger(__name__)
expo_push_breaker = CircuitBreaker("expo_push", failure_threshold=5, recovery_timeout=30.0)


async def _post_expo(payload: dict) -> httpx.Response:
    async with httpx.AsyncClient() as client:
        r = await client.post(EXPO_PUSH_URL, json=payload, timeout=5)
        r.raise_for_status()
        return r


async def send_push(token: str, title: str, body: str, data: dict = None) -> None:
    if not token or not token.startswith("ExponentPushToken"):
        log.warning("Push descartada: token inválido")
        return
    payload = {"to": token, "title": title, "body": body, "data": data or {}, "sound": "default"}
    try:
        r = await expo_push_breaker.execute_async(
            retry_with_backoff,
            lambda: _post_expo(payload),
            max_attempts=2,
            base_delay=0.2,
            retry_on=(httpx.HTTPError,),
        )
        log.info("Push enviada a %s…: Expo respondió %s", token[:22], r.status_code)
    except CircuitBreakerOpenError:
        log.warning("Circuit breaker OPEN para Expo Push; degradando a WebSocket")
    except Exception as e:
        # Degradación elegante: sin push el turno sigue válido y la app lo ve por WebSocket.
        log.warning("No se pudo enviar la push a Expo: %s", e)
