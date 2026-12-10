"""
Observabilidad y Rendimiento (Semana 10):
- Trazas distribuidas compatibles con W3C Trace Context (traceparent, trace_id, span_id).
- Métricas RED (Rate, Errors, Duration + p95) en memoria para GET /metrics.
- Decorador @medir_tiempo para profiling ligero de funciones críticas.
"""
import functools
import logging
import secrets
import threading
import time
from collections import deque
from contextvars import ContextVar
from typing import Any, Callable, Deque, Dict, Optional, Tuple, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

trace_id_var: ContextVar[str] = ContextVar("trace_id", default="-")
span_id_var: ContextVar[str] = ContextVar("span_id", default="-")

log = logging.getLogger(__name__)


def parse_or_create_traceparent(header_value: Optional[str]) -> Tuple[str, str, str]:
    """
    Parsea una cabecera W3C `traceparent` (`00-<32hex>-<16hex>-01`) o genera
    un nuevo trace_id y span_id. Devuelve `(trace_id, span_id, traceparent)`.
    """
    if header_value:
        parts = header_value.strip().split("-")
        if len(parts) == 4 and len(parts[1]) == 32 and len(parts[2]) == 16:
            trace_id = parts[1].lower()
            span_id = secrets.token_hex(8)
            return trace_id, span_id, f"00-{trace_id}-{span_id}-01"
    trace_id = secrets.token_hex(16)
    span_id = secrets.token_hex(8)
    return trace_id, span_id, f"00-{trace_id}-{span_id}-01"


class MetricsRegistry:
    """Registro thread-safe de métricas RED (Rate, Errors, Duration)."""

    def __init__(self, max_samples: int = 1000):
        self._lock = threading.Lock()
        self._started_at = time.monotonic()
        self._max_samples = max_samples
        self._routes: Dict[str, Dict[str, Any]] = {}

    def record(self, method: str, path: str, status_code: int, duration_ms: float) -> None:
        key = f"{method.upper()} {path}"
        is_error = status_code >= 400
        with self._lock:
            entry = self._routes.get(key)
            if entry is None:
                entry = {
                    "requests_total": 0,
                    "errors_total": 0,
                    "duration_ms_sum": 0.0,
                    "duration_ms_max": 0.0,
                    "samples": deque(maxlen=self._max_samples),
                }
                self._routes[key] = entry
            entry["requests_total"] += 1
            if is_error:
                entry["errors_total"] += 1
            entry["duration_ms_sum"] += duration_ms
            if duration_ms > entry["duration_ms_max"]:
                entry["duration_ms_max"] = duration_ms
            entry["samples"].append(duration_ms)

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            routes_out: Dict[str, Any] = {}
            total_req = 0
            total_err = 0
            for key, entry in self._routes.items():
                reqs = entry["requests_total"]
                errs = entry["errors_total"]
                total_req += reqs
                total_err += errs
                samples: Deque[float] = entry["samples"]
                sorted_samples = sorted(samples)
                p95 = 0.0
                if sorted_samples:
                    idx = min(len(sorted_samples) - 1, int(0.95 * (len(sorted_samples) - 1)))
                    p95 = round(sorted_samples[idx], 3)
                avg = round(entry["duration_ms_sum"] / reqs, 3) if reqs else 0.0
                routes_out[key] = {
                    "requests_total": reqs,
                    "errors_total": errs,
                    "error_rate": round(errs / reqs, 4) if reqs else 0.0,
                    "duration_ms_avg": avg,
                    "duration_ms_p95": p95,
                    "duration_ms_max": round(entry["duration_ms_max"], 3),
                }
            return {
                "uptime_seconds": round(time.monotonic() - self._started_at, 2),
                "requests_total": total_req,
                "errors_total": total_err,
                "routes": routes_out,
            }

    def reset(self) -> None:
        with self._lock:
            self._routes.clear()
            self._started_at = time.monotonic()


metrics_registry = MetricsRegistry()


def medir_tiempo(nombre: str) -> Callable[[F], F]:
    """Decorador de profiling ligero usando time.perf_counter."""

    def decorador(fn: F) -> F:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                log.debug("PERF %s: %.3f ms", nombre, elapsed_ms)

        return wrapper  # type: ignore[return-value]

    return decorador
