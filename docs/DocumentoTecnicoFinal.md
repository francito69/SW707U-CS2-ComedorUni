# Documento Técnico Final — ComedorUNI (`SW707U-CS2-ComedorUni`)

**Curso:** Construcción de Software II (`SW707U`) — FIIS UNI  
**Grupo:** 3 (Fernández Dueñas Yazid Elio, Inga Champi Franz Joe)  
**Versión:** `v2.0.0 FINAL`

---

## 1. Resumen de la evolución desde el parcial
Desde la línea base `v1.0.0` (Examen Parcial), el sistema evolucionó de un monolito modular funcional con pruebas de concurrencia y contratos hacia una plataforma observable, verificable y automatizada con CI/CD:
- **PC3 / Semanas 12–13 (`v1.1.0`):** FSM table-driven (`src/modules/queues/domain/fsm.py`), configuración externalizada (`src/config/settings.py`), Feature Flags (`src/config/flags.py`), logs JSON y refactorización de `turno_dia_repo.py` + `use_conn`.
- **Semana 14 (`v1.2.0`):** Pipeline CI/CD en `.github/workflows/ci.yml` con 4 Quality Gates (`flake8`, `bandit -ll`, `pytest-cov`, `verify_quality_gate.py >= 85%`) y Characterization Tests.
- **Cierre de brechas S1–S14 (`v1.3.0`):** Circuit Breaker + Exponential Backoff (`src/shared/resilience.py`), métricas RED + trazas W3C `traceparent` (`src/shared/observability.py`), i18n `es`/`en` (`src/shared/i18n.py`), profiling baseline (`scripts/profile_baseline.py`), complejidad McCabe (`scripts/medir_complejidad.py`) y `pip-audit` en CI.
- **Semana 15–16 (`v2.0.0 FINAL`):** Arqueología AST (`scripts/arqueologia_ast.py`), monitor MLOps de Data/Concept Drift (`src/shared/mlops_monitor.py`) expuesto en `GET /mlops/drift`, y paquete de defensa final.

## 2. Arquitectura inicial y arquitectura evolucionada
- **Inicial (`v1.0.0`):** Monolito modular FastAPI con `src/modules/{auth,menu,queues,reassignment,notifications,tracking,config}`, PostgreSQL, Redis (sesiones, leader lock, WS Pub/Sub) y RabbitMQ. Documentado en `docs/c4/` y `docs/arquitectura-4plus1.md`.
- **Evolucionada (`v1.3.0`):** Introducción de puertos y adaptadores en `src/modules/queues/domain/` (`puertos.py`, `casos_uso.py`, `fsm.py`) e `infraestructura/` (`adaptador_memoria.py`, `adaptador_postgres.py`), repositorio separado `turno_dia_repo.py`, y capa transversal en `src/shared/` (`resilience.py`, `observability.py`, `i18n.py`, `contratos.py`, `validacion.py`).

## 3. Estados, tablas y configuración
- **FSM Table-Driven:** `EstadoTurno`, `EventoTurno` y tabla `TRANSICIONES` en `src/modules/queues/domain/fsm.py` con validación estricta mediante `TransicionInvalidaError`.
- **Configuración externalizada:** `Settings` inmutable en `src/config/settings.py` cargada desde variables de entorno (`.env.example`).
- **Feature Flags:** `src/config/flags.py` (`enable_turno_prueba`, `enable_biometric_verify`, `enable_push_notifications`, `enable_inactivity_auto_cancel`).
- **i18n / l10n:** `src/shared/i18n.py` con soporte `es` (por defecto) y `en` mediante cabecera `Accept-Language`.

## 4. Distribución e integración
- **API REST & WebSockets:** FastAPI (`src/main.py`) con OpenAPI exportado en `config/openapi.yaml` (`scripts/export_openapi.py`) y bus WebSocket distribuido sobre Redis Pub/Sub (`src/shared/ws_bus.py`) para 6 workers.
- **Mensajería asíncrona:** RabbitMQ (`aio-pika` en `src/shared/rabbitmq.py`) para notificaciones push (`modules/notifications/consumer.py`) y tracking (`modules/tracking/consumer.py`).
- **Contenedorización:** `Dockerfile`, `docker-compose.yml` y `deployment/docker-compose.prod.yml`.

## 5. Observabilidad
- **Logs estructurados:** `src/shared/logs.py` (`JsonFormatter` activado con `LOG_FORMAT=json`) con `request_id`, `trace_id` y `span_id`.
- **Métricas RED:** `MetricsRegistry` en `src/shared/observability.py` expuesto en `GET /metrics` (`requests_total`, `errors_total`, `error_rate`, `duration_ms_avg`, `duration_ms_p95`, `duration_ms_max`).
- **Trazas distribuidas:** Propagación y generación de cabecera W3C `traceparent` y `X-Trace-ID` en `src/shared/http_errores.py`.

## 6. Profiling y optimización
- **Baseline:** `scripts/profile_baseline.py` (`cProfile` + `time.perf_counter`) sobre rutas críticas (`FSM.transicionar`, `calcular_turno_asignado`).
- **Optimizaciones aplicadas:** Pool `minconn = maxconn` en PostgreSQL (`src/shared/db.py`), traslado de I/O síncrono fuera del event loop (`run_in_threadpool`), y benchmarks de carga con Locust (`benchmarks/locustfile.py`).

## 7. Refactorización y deuda técnica
- **Deuda eliminada:**
  1. Duplicación de apertura/cierre de conexiones en `queues/service.py` → `use_conn()` en `src/shared/db.py`.
  2. Módulo monolítico `queues/service.py` → extracción cohesiva de `src/modules/queues/turno_dia_repo.py` con re-exportación compatible.
- **Medición:** `scripts/medir_acoplamiento.py` y `scripts/medir_complejidad.py` (Complejidad Ciclomática McCabe).

## 8. Mantenimiento y análisis de impacto
1. **Preventivo:** `use_conn` en `src/shared/db.py` (evita fugas de conexiones del pool).
2. **Perfectivo:** Extracción de `turno_dia_repo.py` (mejora cohesión y reduce tamaño de `service.py`).
3. **Adaptativo:** `CircuitBreaker` + `retry_with_backoff` en `src/shared/push.py` y soporte `Accept-Language` en `src/shared/i18n.py`.
4. **Correctivo:** Fix en cálculo de turno al salir y volver a entrar a la cola (`39ee1dc`).
- **Análisis de impacto:** Verificado en `docs/semana-12-13-refactorizacion-y-verificacion.md` y protegido por `tests/test_semana12_13_refactoring_verification.py`.

## 9. Ingeniería reversa
- Documentación de arquitectura recuperada y formalizada en `docs/c4/` (Niveles 1–4), `docs/arquitectura-4plus1.md` y registro histórico en `legacy/README.md` (evolución de JWT → sesiones `sid` en Redis, proceso único → 6 workers, OAuth → WebView + biometría).

## 10. Reingeniería y estrategia de modernización
- **Characterization Tests:** `tests/test_caracterizacion_queues.py` fija el comportamiento matemático de `calcular_turno_asignado` previo a migraciones.
- **Migración incremental:** Desacoplamiento hacia arquitectura hexagonal (`domain/puertos.py` + `infraestructura/`) permitiendo pruebas en memoria (`RepositorioTurnosMemoria`) sin depender de PostgreSQL.
- **Arqueología AST y MLOps (Semana 15):** `scripts/arqueologia_ast.py` (`AgenteArqueologiaAST`) para recuperación estructural desde AST y `src/shared/mlops_monitor.py` (`MonitorDriftMLOps`) para detección de **Data Drift** y **Concept Drift** sobre el modelo biométrico **Facenet**, expuesto en `GET /mlops/drift`.

## 11. Pruebas y regresión
- Suite automatizada en `tests/` (`99 passed, 15 skipped` verificados con `python -m pytest -q`) cubriendo contratos DbC, programación defensiva, excepciones, concurrencia, resiliencia (`CircuitBreaker` + backoff), FSM, i18n, observabilidad, MLOps drift, characterization tests y quality gates TDD.
- Pipeline CI/CD en `.github/workflows/ci.yml` bloquea merges ante fallos de `flake8`, `bandit -ll`, `pytest` o cobertura `< 85.0%`.

## 12. Métricas antes/después
- **Cobertura de dominio/config/quality gate:** ≥ 85.0% validado automáticamente por `scripts/verify_quality_gate.py`.
- **Hallazgos SAST (`bandit -ll`):** 0 vulnerabilidades Media/Alta.
- **Errores críticos de sintaxis (`flake8`):** 0 errores.
- **Métricas de complejidad y profiling:** Reportadas por `scripts/medir_complejidad.py` y `scripts/profile_baseline.py`.

## 13. Conclusiones y lecciones aprendidas
- La combinación de contratos DbC, programación defensiva, bloqueo pesimista (`SELECT ... FOR UPDATE`), FSM table-driven y Quality Gates automatizados permite evolucionar el sistema de forma segura sin regresiones en producción.
