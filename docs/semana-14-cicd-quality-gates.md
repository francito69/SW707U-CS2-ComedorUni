# Avance Semana 14 — Pipeline CI/CD, Quality Gates, Legacy y Characterization Tests

## 1. Automatización CI/CD y Quality Gates (`.github/workflows/ci.yml`)
Se implementó un pipeline automatizado en **GitHub Actions** que se ejecuta en cada `push` y `pull_request`, bloqueando fusiones si falla cualquiera de los 4 **Quality Gates**:

| Quality Gate | Herramienta | Criterio | Resultado Local |
|---|---|---|---|
| **1. Sintaxis y Estilo (PEP8)** | `flake8` | 0 errores críticos en `src/`, `tests/` y PEP8 estricto en módulos nuevos | **0 errores** |
| **2. Seguridad Estática (SAST)** | `bandit -ll` | 0 vulnerabilidades de severidad Media o Alta en `src/` y `scripts/` | **0 hallazgos** |
| **3. Pruebas y Cobertura** | `pytest` + `pytest-cov` | Suite completa + generación de `coverage.xml` | **78 passed, 15 skipped** |
| **4. Umbral de Cobertura** | `scripts/verify_quality_gate.py` | Cobertura >= 85.0% en dominio, configuración y quality gate | **PASSED (>= 85%)** |

---

## 2. Desarrollo Guiado por Pruebas (TDD: Red → Green → Refactor)
El script `scripts/verify_quality_gate.py` se construyó siguiendo TDD estricto:
1. **RED:** Se escribieron primero las 4 pruebas unitarias en `tests/test_semana14_quality_gate.py` (caso exitoso, frontera exacta `85.0%` para eliminar mutantes `<` vs `<=`, cobertura insuficiente `40%`, y archivo XML inexistente) verificando el fallo inicial (`ModuleNotFoundError`).
2. **GREEN:** Se implementó `scripts/verify_quality_gate.py` con soporte CLI (`--xml`, `--min`) logrando `4 passed`.
3. **REFACTOR:** Se verificó cumplimiento de `flake8`, `bandit -ll` y la suite completa (`78 passed, 15 skipped`).

---

## 3. Legacy, Characterization Tests y Contenedorización (FastAPI + Docker)
- **Registro de arquitectura legada (`legacy/README.md`):** Documenta las 3 evoluciones clave desde la Etapa I (JWT → sesiones `sid` en Redis; proceso único → 6 workers con Redis Pub/Sub y leader lock; OAuth genérico → WebView institucional + biometría).
- **Characterization Tests (`tests/test_caracterizacion_queues.py`):** Fijan el comportamiento matemático de `calcular_turno_asignado` antes de futuras modernizaciones.
- **FastAPI + Docker (`Dockerfile`, `docker-compose.yml`, `run.py`):** Contenedor `python:3.12-slim` para FastAPI/Uvicorn multi-worker y servicios base containerizados (`postgres:15`, `redis:7`, `rabbitmq:3-management`).
