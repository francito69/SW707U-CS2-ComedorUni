import pytest
from src.modules.queues.service import calcular_turno_asignado


def test_calcular_turno_asignado_primeros_turnos():
    raciones_max = 100
    assert calcular_turno_asignado(1, raciones_max) == 1
    assert calcular_turno_asignado(10, raciones_max) == 1
    assert calcular_turno_asignado(11, raciones_max) == 2


def test_calcular_turno_asignado_ultimos_turnos():
    raciones_max = 100
    assert calcular_turno_asignado(95, raciones_max) == 10
    assert calcular_turno_asignado(100, raciones_max) == 10


def test_calcular_turno_asignado_capacidad_pequena():
    raciones_max = 5
    assert calcular_turno_asignado(1, raciones_max) == 1
    assert calcular_turno_asignado(3, raciones_max) == 3


@pytest.mark.parametrize(
    "posicion,raciones_max,esperado",
    [
        # Fronteras inferiores y transición de bloque con raciones_max = 100 (batch = 10)
        (1, 100, 1),
        (10, 100, 1),
        (11, 100, 2),
        (90, 100, 9),
        (91, 100, 10),
        (100, 100, 10),
        # Raciones no múltiplo de 10 (raciones_max = 25 -> batch = ceil(2.5) = 3)
        (1, 25, 1),
        (3, 25, 1),
        (4, 25, 2),
        (25, 25, 9),
        # Capacidad mínima (raciones_max = 1 -> batch = 1)
        (1, 1, 1),
    ],
)
def test_calcular_turno_asignado_bva_ep(posicion, raciones_max, esperado):
    """BVA + EP sobre calcular_turno_asignado (VV Quality Engineering)."""
    assert calcular_turno_asignado(posicion, raciones_max) == esperado
