# Guion de Exposición (Alineado 1-a-1 con `presentacion_semanas_12_13.html`)
**Estudiante:** Franz Joe Inga Champi — `20231302G`  
**Pull Request:** https://github.com/francito69/SW707U-CS2-ComedorUni/pull/2

---

## Slide 1 — Portada (`Advanced Refactoring, Verification & Impact Analysis`)
> *"Good evening professor. My name is Franz Joe Inga Champi. Today I will present our sprint progress for Week 12 and Week 13 in Pull Request number 2, from branch `feat/pc3-etapa2` to `main`."*

---

## Slide 2 — `service.py` (`Splitting service.py (+11 -123 lines)`)
> *"For Week 12, we found that `queues/service.py` was a monolithic module with over 540 lines, mixing `turno_dia` queries with `turno` logic. We removed 123 lines of `turno_dia` logic and kept backward-compatible re-exports in lines 11 to 21, so zero callers broke."*

---

## Slide 3 — `shared/db.py` (`Centralized Connection Handling: use_conn`)
> *"Second, database connection handling was duplicated across many functions. To fix this, we created a reusable context manager called `use_conn` in `src/shared/db.py`. It reuses an existing connection or opens and closes a pooled one automatically, preventing connection leaks."*

---

## Slide 4 — `turno_dia_repo.py` (`Cohesive Repository: turno_dia_repo.py`)
> *"Next, we extracted 8 cohesive `turno_dia` functions into a dedicated repository: `src/modules/queues/turno_dia_repo.py`. Every query now uses `use_conn`. This is perfective maintenance that improves modularity and readability."*

---

## Slide 5 — `test_semana12_13_refactoring_verification.py` + Demo en vivo
> *"For Week 13, we did impact analysis and added unit tests in `test_semana12_13_refactoring_verification.py` following the Arrange-Act-Assert pattern with `MagicMock` and `patch`."*
> *(Cambias a la terminal y ejecutas `python -m pytest -q`)*
> *"Now I will run `python -m pytest -q`. As you can see, 74 tests passed and 13 integration tests were skipped, confirming zero regressions. Thank you, professor. I am ready for your questions."*
