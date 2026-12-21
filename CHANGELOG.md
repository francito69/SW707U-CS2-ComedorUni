# Changelog — ComedorUNI (`SW707U-CS2-ComedorUni`)

## [2.0.1] — Limpieza Pública y Estandarización Documental
### Corregido / Mejorado
- **Exposición pública y privacidad:**
  - Eliminado el enlace externo de video antiguo (`YouTube`) en `README.md`.
  - Limpiado parámetro de seguimiento (`t=`) en el enlace de Figma.
  - Añadido aviso explícito de prototipo académico independiente (no afiliado oficialmente a la UNI) y nota de privacidad biométrica en `README.md` y `docs/README.md`.
  - Sustituida la redacción `"login/scraping"` por descripción neutral de integración demostrativa en WebView.
- **Integridad documental y código:**
  - Corregidos 3 enlaces rotos en `README.md` y `docs/README.md` (`guion-exposicion-10min.md`, `guion-exposicion-sw707.md`, `prompts-figma-make.md`).
  - Estandarizado el código del curso (`SW603` / `SW707` → `SW707U`) en `src/main.py`, `README.md` y `docs/README.md`.
  - Ajustada la documentación de workers por defecto (`BACKEND_WORKERS:-4`) y aclarado que `postgres/postgres` y `guest/guest` son solo para desarrollo local.

## [2.0.0] — Examen Final (Semana 16)
### Agregado / Evolucionado
- **Semana 15–16 (Reingeniería, IA y MLOps):**
  - Arqueología estática de código mediante AST (`scripts/arqueologia_ast.py`, `AgenteArqueologiaAST`).
  - Monitor MLOps de Data Drift y Concept Drift para Facenet (`src/shared/mlops_monitor.py`) expuesto en `GET /mlops/drift`.
  - Documentación final alineada a la Sección 18 (`docs/DocumentoTecnicoFinal.md`) y guía de defensa con las 13 preguntas orientadoras (`docs/guion-exposicion-final-v2.md`).
- **Cierre de brechas S1–S14 (`v1.3.0`):**
  - `CircuitBreaker` + Exponential Backoff (`src/shared/resilience.py`).
  - Métricas RED + trazas W3C `traceparent` (`src/shared/observability.py`).
  - Internacionalización `es`/`en` (`src/shared/i18n.py`).
  - Scripts de profiling (`scripts/profile_baseline.py`) y complejidad McCabe (`scripts/medir_complejidad.py`).
- **Semana 14 (`v1.2.0`):**
  - Pipeline CI/CD en `.github/workflows/ci.yml` (`flake8`, `bandit -ll`, `pip-audit`, `pytest-cov`, `verify_quality_gate.py >= 85%`) y Characterization Tests.
- **PC3 / Semanas 12–13 (`v1.1.0`):**
  - FSM table-driven (`src/modules/queues/domain/fsm.py`), configuración externalizada (`src/config/settings.py`), Feature Flags (`src/config/flags.py`), logs JSON y refactorización de `turno_dia_repo.py` + `use_conn`.

## [1.0.0] — Examen Parcial (Línea Base)
- Monolito modular FastAPI con contratos DbC, programación defensiva, concurrencia (`SELECT ... FOR UPDATE`), PostgreSQL, Redis y RabbitMQ.
