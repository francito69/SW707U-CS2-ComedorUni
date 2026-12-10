from fastapi.testclient import TestClient

from src.main import app
from src.shared.i18n import parse_accept_language, traducir
from src.shared.observability import (
    MetricsRegistry,
    medir_tiempo,
    metrics_registry,
    parse_or_create_traceparent,
)


def test_i18n_parse_accept_language():
    assert parse_accept_language(None) == "es"
    assert parse_accept_language("en-US,en;q=0.9,es;q=0.8") == "en"
    assert parse_accept_language("es-PE,es;q=0.9") == "es"
    assert parse_accept_language("fr-FR") == "es"


def test_i18n_traducir_es_en_and_fallback():
    assert traducir("sin_raciones", "es") == "No quedan raciones disponibles para este turno"
    assert traducir("sin_raciones", "en") == "No rations remaining for this shift"
    assert traducir("codigo_desconocido", "en", fallback="custom") == "custom"


def test_traceparent_parse_and_create():
    tid, sid, tp = parse_or_create_traceparent(None)
    assert len(tid) == 32
    assert len(sid) == 16
    assert tp == f"00-{tid}-{sid}-01"

    existing = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    tid2, sid2, tp2 = parse_or_create_traceparent(existing)
    assert tid2 == "4bf92f3577b34da6a3ce929d0e0e4736"
    assert sid2 != "00f067aa0ba902b7"
    assert tp2.startswith("00-4bf92f3577b34da6a3ce929d0e0e4736-")


def test_metrics_registry_red_and_p95():
    reg = MetricsRegistry()
    for ms in (10.0, 20.0, 30.0, 40.0, 100.0):
        reg.record("GET", "/ping", 200, ms)
    reg.record("POST", "/api/turno", 500, 50.0)

    snap = reg.snapshot()
    assert snap["requests_total"] == 6
    assert snap["errors_total"] == 1
    assert snap["routes"]["GET /ping"]["requests_total"] == 5
    assert snap["routes"]["GET /ping"]["errors_total"] == 0
    assert snap["routes"]["GET /ping"]["duration_ms_max"] == 100.0
    assert snap["routes"]["POST /api/turno"]["error_rate"] == 1.0


def test_medir_tiempo_decorator_preserves_return():
    @medir_tiempo("suma")
    def suma(a: int, b: int) -> int:
        return a + b

    assert suma(2, 3) == 5


def test_http_ping_and_metrics_endpoints():
    metrics_registry.reset()
    client = TestClient(app)
    r1 = client.get("/ping")
    assert r1.status_code == 200
    assert "X-Request-ID" in r1.headers
    assert "X-Trace-ID" in r1.headers
    assert "traceparent" in r1.headers

    r2 = client.get("/metrics")
    assert r2.status_code == 200
    body = r2.json()
    assert body["requests_total"] >= 1
    assert "GET /ping" in body["routes"]
