"""
Profiling baseline de rutas críticas del dominio (Semana 10 / Sección 6).
Ejecutar: python scripts/profile_baseline.py
"""
import cProfile
import io
import pstats
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.modules.queues.domain.fsm import EstadoTurno, EventoTurno, transicionar  # noqa: E402
from src.modules.queues.service import calcular_turno_asignado  # noqa: E402


def bench_fsm(iteraciones: int = 5000) -> float:
    t0 = time.perf_counter()
    for _ in range(iteraciones):
        regla1 = transicionar(EstadoTurno.ESPERANDO, EventoTurno.LLAMAR)
        transicionar(regla1.nuevo_estado, EventoTurno.CONFIRMAR_PRESENCIA)
    return (time.perf_counter() - t0) * 1000.0


def bench_calculo_turno(iteraciones: int = 10000) -> float:
    t0 = time.perf_counter()
    for i in range(1, iteraciones + 1):
        calcular_turno_asignado((i % 500) + 1, 500)
    return (time.perf_counter() - t0) * 1000.0


def main() -> None:
    pr = cProfile.Profile()
    pr.enable()
    fsm_ms = bench_fsm()
    turno_ms = bench_calculo_turno()
    pr.disable()

    buf = io.StringIO()
    ps = pstats.Stats(pr, stream=buf).sort_stats("tottime")
    ps.print_stats(10)

    print("=== Profiling Baseline ComedorUNI ===")
    print(f"FSM (5000 ciclos x 3 transiciones): {fsm_ms:.3f} ms")
    print(f"calcular_turno_asignado (10000 llamadas): {turno_ms:.3f} ms")
    print("\nTop 10 funciones por tottime:")
    print(buf.getvalue())


if __name__ == "__main__":
    main()
