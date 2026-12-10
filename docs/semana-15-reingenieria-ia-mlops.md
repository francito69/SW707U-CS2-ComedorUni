# Avance Semana 15 — Arqueología de Código, Reingeniería y MLOps

## 1. Arqueología de Código AST (`scripts/arqueologia_ast.py`)
Se implementó `AgenteArqueologiaAST` para inspeccionar módulos reales de ComedorUNI mediante el árbol de sintaxis abstracta (`ast` de Python), extrayendo:
- Clases, funciones síncronas/asíncronas y parámetros.
- Complejidad Ciclomática (McCabe) por función.
- Cobertura de docstrings y anotaciones de retorno, identificando candidatos prioritarios de refactorización.

## 2. Monitoreo MLOps de Data Drift y Concept Drift (`src/shared/mlops_monitor.py`)
El sistema utiliza **DeepFace (Facenet)** en `src/modules/auth/biometric.py` para validación biométrica facial. Para gobernar este modelo en producción se implementó `MonitorDriftMLOps` (`biometric_drift_monitor`):
- **Data Drift:** Detecta desviaciones en la distancia facial promedio respecto al baseline (`|distancia_promedio - 0.60| > 0.35`), causadas por cambios de iluminación, cámaras o perfiles de entrada $P(X)$.
- **Concept Drift:** Detecta caídas en la tasa de aprobación respecto a la esperada (`|tasa_aprobacion - 0.85| > 0.20`), reflejando degradación de $P(Y|X)$.
- **Exposición REST:** Endpoint `GET /mlops/drift` en `src/main.py` devolviendo el estado (`SIN_DATOS`, `ESTABLE`, `DRIFT_DETECTADO`), latencia promedio y alertas.

## 3. Verificación Automatizada
- Suite unitaria en `tests/test_semana15_mlops_archeology.py` (arqueología AST sobre `fsm.py`, detección de candidatos legacy, estado estable vs. Data/Concept Drift y prueba del endpoint `GET /mlops/drift`).
- Cumple las **3 Reglas de Oro del Mantenimiento + IA**: (1) Refactorización respaldada por pruebas, (2) Observabilidad estadística y monitoreo de Drift sobre modelos dinámicos, y (3) Human-in-the-Loop en el rediseño.

---

## 4. Sprint Review Talking Points (English)
> "For Week 15, we applied **Code Archaeology** and **MLOps Observability** to ComedorUNI. First, we built `AgenteArqueologiaAST` (`scripts/arqueologia_ast.py`) to extract classes, parameters, cyclomatic complexity, and refactoring candidates from our codebase as structured JSON. Second, since our authentication module uses **DeepFace (Facenet)** for facial verification, we implemented `MonitorDriftMLOps` (`src/shared/mlops_monitor.py`) to track facial distance (**Data Drift**) and approval rate (**Concept Drift**) in real time, exposed through `GET /mlops/drift`. Finally, every component is backed by automated unit tests in `tests/test_semana15_mlops_archeology.py` and passes all CI Quality Gates."
