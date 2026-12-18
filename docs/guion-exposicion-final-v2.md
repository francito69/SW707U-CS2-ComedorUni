# Guion de Exposición y Defensa Final — ComedorUNI (`v2.0.0 FINAL`)

**Curso:** Construcción de Software II (`SW707U`) — Semana 16 (Examen Final)  
**Duración:** 20 min exposición + 15 min defensa técnica  
**Repositorio:** `SW707U-CS2-ComedorUni`

---

## 1. Estructura de Exposición (20 minutos)

1. **Contexto y evolución `v1.0 PARCIAL → v2.0 FINAL` (3 min):**
   - De monolito modular con contratos y concurrencia básica a plataforma observable, resiliente, automatizada con CI/CD y monitoreo MLOps.
2. **Construcción robusta y resiliencia (5 min):**
   - FSM table-driven (`src/modules/queues/domain/fsm.py`), configuración externalizada (`src/config/settings.py`), Feature Flags (`src/config/flags.py`), Circuit Breaker + Exponential Backoff (`src/shared/resilience.py`) e i18n `es`/`en` (`src/shared/i18n.py`).
3. **Observabilidad, Calidad y CI/CD (5 min):**
   - Métricas RED + trazas W3C `traceparent` (`src/shared/observability.py`), pipeline `.github/workflows/ci.yml` (`flake8`, `bandit -ll`, `pip-audit`, `pytest-cov`, `verify_quality_gate.py >= 85%`), profiling y complejidad McCabe.
4. **Ingeniería reversa, reingeniería y MLOps (4 min):**
   - Arqueología AST (`scripts/arqueologia_ast.py`) y detección de Data/Concept Drift para Facenet (`src/shared/mlops_monitor.py`, `GET /mlops/drift`).
5. **Demo en vivo y cierre (3 min):**
   - Ejecución de `python -m pytest -q` (`99 passed, 15 skipped`) y consulta a `/mlops/drift` / `/metrics`.

---

## 2. Respuestas a las 13 Preguntas Orientadoras (Sección 21)

1. **¿Por qué seleccionaron esta tecnología o dependencia?**  
   - **FastAPI + Pydantic:** tipado estático, validación automática de contratos de entrada/salida y generación OpenAPI (`config/openapi.yaml`).  
   - **PostgreSQL + Redis + RabbitMQ:** consistencia transaccional (`SELECT ... FOR UPDATE`), locks/PubSub distribuido para 6 workers y mensajería asíncrona tolerante a fallos.
2. **¿Qué problema de runtime encontraron y cómo lo demostraron?**  
   - Sobrecupo o doble asignación de turnos bajo concurrencia simultánea y fallos transitorios en dependencias externas; demostrado mediante pruebas de concurrencia y tests de `CircuitBreaker` en `tests/`.
3. **¿Qué contrato protege esta operación?**  
   - Contratos DbC (precondiciones/postcondiciones e invariantes de estado) en `src/modules/queues/domain/fsm.py` y esquemas Pydantic en los endpoints de API.
4. **¿Qué ocurre ante una entrada inválida?**  
   - Programación defensiva en bordes de API y dominio: rechazo temprano con errores estructurados (`422`/`400`), mensajes internacionalizados (`src/shared/i18n.py`) y sin mutar estado persistente.
5. **¿Dónde se produce la condición de carrera?**  
   - En la reserva/validación concurrente de turnos del comedor cuando múltiples peticiones leen el mismo cupo disponible antes de confirmar.
6. **¿Cómo reprodujeron la falla concurrente?**  
   - Mediante pruebas automatizadas concurrentes en `tests/` verificando serialización con bloqueo pesimista (`SELECT ... FOR UPDATE`) y `use_conn`.
7. **¿Por qué escogieron esa estrategia de resiliencia?**  
   - `CircuitBreaker` con estados `CLOSED/OPEN/HALF_OPEN` + Exponential Backoff (`src/shared/resilience.py`) para evitar fallos en cascada cuando un servicio externo (ej. notificaciones o biometría) se degrada.
8. **¿Cómo detectarían el problema en producción?**  
   - Mediante logs JSON estructurados, métricas RED (Rate, Errors, Duration), trazas W3C `traceparent` (`src/shared/observability.py`) y el endpoint `GET /mlops/drift` para degradación del modelo biométrico.
9. **¿Qué métrica demuestra la mejora de rendimiento?**  
   - Latencia p95 y tiempos de ejecución medidos con `scripts/profile_baseline.py`, junto con la reducción de complejidad ciclomática medida por `scripts/medir_complejidad.py`.
10. **¿Qué comportamiento garantizan que no cambió después de refactorizar?**  
    - Los flujos críticos de colas y reservas están protegidos por *characterization tests* (`tests/test_caracterizacion_queues.py`) y la suite completa (`99 passed, 15 skipped`).
11. **¿Qué cambio representa mantenimiento correctivo, preventivo, perfectivo o adaptativo?**  
    - **Correctivo:** manejo seguro de conexiones (`use_conn`) y estados inválidos.  
    - **Preventivo:** Quality Gates en CI (`.github/workflows/ci.yml`), `bandit -ll`, `pip-audit` y `verify_quality_gate.py >= 85%`.  
    - **Perfectivo:** refactorización de `turno_dia_repo.py` y FSM table-driven.  
    - **Adaptativo:** i18n `es`/`en` y monitor MLOps `/mlops/drift`.
12. **¿Cómo recuperaron la arquitectura del componente existente?**  
    - Mediante ingeniería reversa estática con `scripts/arqueologia_ast.py` (`AgenteArqueologiaAST`), extrayendo dependencias y complejidad desde el AST de Python, complementado con diagramas C4 en `docs/c4/`.
13. **¿Por qué escogieron esa estrategia de reingeniería?**  
    - Evolución incremental (*Strangler / refactorización guiada por pruebas*) respaldada por *characterization tests* y Quality Gates, evitando reescrituras riesgosas.
