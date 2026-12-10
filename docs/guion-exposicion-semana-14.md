# Sprint Review Script — Week 14: CI/CD, Quality Gates & Containerization

**Project:** ComedorUni (`SW707U-CS2-ComedorUni`)  
**Repository:** https://github.com/francito69/SW707U-CS2-ComedorUni  
**Branch / PR:** `feat/semana14-cicd-quality-gates` → `main` (**PR #3 — Merged**)  
**Estimated Duration:** 4–5 minutes (Sprint Review format)

---

## 1. Opening (30 sec)

### 🎤 Script (English)
> "Good morning. For this sprint, our goal was to automate quality assurance and standardize deployment for **ComedorUni** by implementing a **CI/CD pipeline with 4 Quality Gates** in GitHub Actions, applying **TDD**, adding **Characterization Tests** for legacy logic, and containerizing the stack with **Docker**."

### 🇪🇸 Traducción exacta (Español)
> "Buenos días. Para este sprint, nuestro objetivo fue automatizar el aseguramiento de la calidad y estandarizar el despliegue de **ComedorUni** implementando un **pipeline de CI/CD con 4 Quality Gates** en GitHub Actions, aplicando **TDD**, agregando **Characterization Tests** para la lógica legada y contenedorizando el stack con **Docker**."

---

## 2. GitHub Actions — Automated CI Pipeline (1 min)
![GitHub Actions List](assets/semana14_actions_list.png)
![Workflow ci.yml](assets/semana14_code_ci_yml.png)

### 🎤 Script (English)
> "Here in the **Actions** tab of our GitHub repository, every `push` or `pull_request` to `main` or `feat/**` automatically triggers the **`CI Quality Gates (SW707U)`** workflow defined in `.github/workflows/ci.yml`. As highlighted, all recent runs are green, confirming that our automated checks run on every commit."

### 🇪🇸 Traducción exacta (Español)
> "Aquí en la pestaña **Actions** de nuestro repositorio en GitHub, cada `push` o `pull_request` hacia `main` o `feat/**` dispara automáticamente el workflow **`CI Quality Gates (SW707U)`** definido en `.github/workflows/ci.yml`. Como se resalta, todas las ejecuciones recientes están en verde, confirmando que nuestras verificaciones automáticas corren en cada commit."

---

## 3. Inside the 4 Quality Gates (1.5 min)
![4 Quality Gates Detail](assets/semana14_quality_gates.png)
![Script verify_quality_gate.py](assets/semana14_code_verify_gate.png)

### 🎤 Script (English)
> "Opening the latest workflow run, we can see the **`quality-gates`** job executing our **4 Quality Gates** in sequence. A merge is blocked if any gate fails:
> 1. **Quality Gate 1 — Flake8:** Verifies 0 critical syntax errors and strict PEP8 compliance.
> 2. **Quality Gate 2 — Bandit SAST:** Scans `src/` and `scripts/` for Medium and High severity vulnerabilities — **0 findings**.
> 3. **Quality Gate 3 — Pytest + Coverage XML:** Runs the full test suite (**78 passed, 15 skipped**) and generates `coverage.xml`.
> 4. **Quality Gate 4 — Coverage Threshold (`>= 85%`):** Runs `scripts/verify_quality_gate.py`, which parses `coverage.xml` and exits with code `1` if coverage drops below **85.0%**."

### 🇪🇸 Traducción exacta (Español)
> "Abriendo la última ejecución del workflow, podemos ver el job **`quality-gates`** ejecutando nuestros **4 Quality Gates** en secuencia. Un merge queda bloqueado si cualquiera de las puertas falla:
> 1. **Quality Gate 1 — Flake8:** Verifica 0 errores críticos de sintaxis y cumplimiento estricto de PEP8.
> 2. **Quality Gate 2 — Bandit SAST:** Escanea `src/` y `scripts/` en busca de vulnerabilidades de severidad Media y Alta — **0 hallazgos**.
> 3. **Quality Gate 3 — Pytest + Coverage XML:** Ejecuta toda la suite de pruebas (**78 passed, 15 skipped**) y genera `coverage.xml`.
> 4. **Quality Gate 4 — Umbral de Cobertura (`>= 85%`):** Ejecuta `scripts/verify_quality_gate.py`, el cual parsea `coverage.xml` y termina con código `1` si la cobertura cae por debajo del **85.0%**."

---

## 4. Pull Request #3 Merged — TDD, Characterization Tests & Docker (1.5 min)
![PR #3 Merged](assets/semana14_pr3_merged.png)
![TDD Tests test_semana14_quality_gate.py](assets/semana14_code_tdd_tests.png)

### 🎤 Script (English)
> "Finally, here is **Pull Request #3**, which merged `feat/semana14-cicd-quality-gates` into `main` after passing all CI checks. In this PR we delivered:
> - **TDD & AAA Pattern:** We built `verify_quality_gate.py` test-first in `tests/test_semana14_quality_gate.py`, including a boundary test at `85.0%`.
> - **Legacy & Characterization Tests:** We documented architecture decisions in `legacy/README.md` and locked down `calcular_turno_asignado` in `tests/test_caracterizacion_queues.py`.
> - **Docker Containerization:** We packaged the FastAPI/Uvicorn backend with `Dockerfile` and `docker-compose.yml` (`postgres:15`, `redis:7`, `rabbitmq:3-management`). Thank you!"

### 🇪🇸 Traducción exacta (Español)
> "Finalmente, aquí está el **Pull Request #3**, el cual fusionó `feat/semana14-cicd-quality-gates` hacia `main` después de pasar todas las verificaciones de CI. En este PR entregamos:
> - **TDD y Patrón AAA:** Construimos `verify_quality_gate.py` guiado por pruebas en `tests/test_semana14_quality_gate.py`, incluyendo una prueba de frontera en `85.0%`.
> - **Legacy y Characterization Tests:** Documentamos las decisiones de arquitectura en `legacy/README.md` y aseguramos `calcular_turno_asignado` en `tests/test_caracterizacion_queues.py`.
> - **Contenedorización con Docker:** Empaquetamos el backend FastAPI/Uvicorn con `Dockerfile` y `docker-compose.yml` (`postgres:15`, `redis:7`, `rabbitmq:3-management`). ¡Muchas gracias!"
