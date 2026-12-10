"""
Frontera de errores HTTP: el único lugar donde una excepción se registra y se
convierte en respuesta. Las capas de abajo solo lanzan; aquí se loguea una vez.

- ErrorDeDominio           -> su status 4xx, sin traza (es un flujo esperado)
- Postgres / Redis caídos  -> 503, traza en el log, mensaje genérico al cliente
- Cualquier otra excepción -> 500, traza en el log, mensaje genérico al cliente
"""
import logging
import time
import uuid

import psycopg2
import psycopg2.pool
import redis
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .errores import ErrorDeDominio
from .i18n import parse_accept_language, traducir
from .logs import request_id_var
from .observability import (
    metrics_registry,
    parse_or_create_traceparent,
    span_id_var,
    trace_id_var,
)

log = logging.getLogger(__name__)

ERRORES_DE_INFRAESTRUCTURA = (
    psycopg2.OperationalError,
    psycopg2.InterfaceError,
    psycopg2.pool.PoolError,
    redis.exceptions.ConnectionError,
    redis.exceptions.TimeoutError,
)


def _respuesta(status: int, detalle: str, codigo: str) -> JSONResponse:
    rid = request_id_var.get()
    return JSONResponse(
        status_code=status,
        content={"detail": detalle, "codigo": codigo, "request_id": rid},
        headers={"X-Request-ID": rid},
    )


async def _error_de_dominio(request: Request, exc: ErrorDeDominio) -> JSONResponse:
    lang = parse_accept_language(request.headers.get("Accept-Language"))
    detalle = exc.mensaje if lang == "es" else traducir(exc.codigo, lang, fallback=exc.mensaje)
    log.info("%s %s -> %s (%s)", request.method, request.url.path, exc.status_code, exc.codigo)
    return _respuesta(exc.status_code, detalle, exc.codigo)


async def _error_de_infraestructura(request: Request, exc: Exception) -> JSONResponse:
    lang = parse_accept_language(request.headers.get("Accept-Language"))
    log.error("%s %s -> 503, dependencia no disponible", request.method, request.url.path, exc_info=exc)
    return _respuesta(503, traducir("servicio_no_disponible", lang), "servicio_no_disponible")


def registrar_manejo_de_errores(app: FastAPI) -> None:
    app.add_exception_handler(ErrorDeDominio, _error_de_dominio)
    for tipo in ERRORES_DE_INFRAESTRUCTURA:
        app.add_exception_handler(tipo, _error_de_infraestructura)

    @app.middleware("http")
    async def request_id_y_errores_inesperados(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        trace_id, span_id, traceparent = parse_or_create_traceparent(
            request.headers.get("traceparent")
        )
        token_req = request_id_var.set(rid)
        token_trace = trace_id_var.set(trace_id)
        token_span = span_id_var.set(span_id)
        t0 = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            lang = parse_accept_language(request.headers.get("Accept-Language"))
            # Un handler de Starlette para Exception re-lanza la excepción y el
            # servidor la vuelve a imprimir; aquí se registra una sola vez.
            log.exception("%s %s -> 500, error no controlado", request.method, request.url.path)
            response = _respuesta(500, traducir("error_interno", lang), "error_interno")
        finally:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            request_id_var.reset(token_req)
            trace_id_var.reset(token_trace)
            span_id_var.reset(token_span)
        metrics_registry.record(request.method, request.url.path, response.status_code, elapsed_ms)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Trace-ID"] = trace_id
        response.headers["traceparent"] = traceparent
        return response
