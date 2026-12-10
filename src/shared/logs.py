import json
import logging
import os
import sys
from contextvars import ContextVar

from .observability import span_id_var, trace_id_var

# Id del request en curso; el middleware de main.py lo fija y cada línea de log
# lo incluye, así se puede seguir un request de punta a punta en el log.
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        record.trace_id = trace_id_var.get()
        record.span_id = span_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    """Formateador de logs estructurados en JSON para observabilidad."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "pid": record.process,
            "request_id": getattr(record, "request_id", "-"),
            "trace_id": getattr(record, "trace_id", "-"),
            "span_id": getattr(record, "span_id", "-"),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        return json.dumps(payload, ensure_ascii=False)


def configurar_logging() -> None:
    raiz = logging.getLogger()
    if any(getattr(h, "_comedor", False) for h in raiz.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler._comedor = True
    handler.addFilter(_RequestIdFilter())
    if os.getenv("LOG_FORMAT", "text").lower() == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)-7s [pid %(process)d] [req %(request_id)s] %(name)s: %(message)s"
        ))
    raiz.addHandler(handler)
    raiz.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
