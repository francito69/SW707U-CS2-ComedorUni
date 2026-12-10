from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.shared.arqueologia import AgenteArqueologiaAST
from src.shared.mlops_monitor import MonitorDriftMLOps, biometric_drift_monitor


def test_arqueologia_ast_analiza_modulo_real():
    target = Path("src/modules/queues/domain/fsm.py")
    agente = AgenteArqueologiaAST.desde_archivo(target)
    reporte = agente.analizar_estructura()

    assert reporte["origen"] == "src/modules/queues/domain/fsm.py"
    assert len(reporte["run_id"]) == 8
    assert "EstadoTurno" in reporte["clases_detectadas"]
    assert "EventoTurno" in reporte["clases_detectadas"]
    assert "dataclasses" in reporte["dependencias"]
    assert reporte["metrics"]["max_cyclomatic_complexity"] >= 1
    assert 0.0 <= reporte["metrics"]["coupling_score"] <= 1.0
    nombres = [f["nombre"] for f in reporte["funciones"]]
    assert "transicionar" in nombres


def test_arqueologia_ast_detecta_candidatos_refactor():
    codigo = """
import math

def funcion_legacy(x, y):
    if x > 0:
        if y > 0:
            return x + y
    return 0
"""
    agente = AgenteArqueologiaAST(codigo, nombre_origen="legacy.py")
    reporte = agente.analizar_estructura()
    assert reporte["total_funciones"] == 1
    assert reporte["dependencias"] == ["math"]
    assert reporte["funciones"][0]["complejidad_ciclomatica"] == 3
    assert any(s["motivo"] == "sin_tipo_retorno" for s in reporte["refactor_suggestions"])


def test_arqueologia_ast_syntax_error():
    agente = AgenteArqueologiaAST("def roto(:", nombre_origen="roto.py")
    with pytest.raises(ValueError, match="Error de sintaxis"):
        agente.analizar_estructura()


def test_monitor_drift_sin_datos_y_muestra_insuficiente():
    monitor = MonitorDriftMLOps(min_samples=5)
    rep0 = monitor.evaluar_drift()
    assert rep0.total_evaluaciones == 0
    assert rep0.estado == "SIN_DATOS"

    monitor.registrar(aprobado=False, distancia=1.5, latencia_ms=100.0)
    rep1 = monitor.evaluar_drift()
    assert rep1.total_evaluaciones == 1
    assert rep1.alerta_drift is False
    assert rep1.estado == "MUESTRA_INSUFICIENTE"


def test_monitor_drift_validacion_negativos():
    monitor = MonitorDriftMLOps()
    with pytest.raises(ValueError):
        monitor.registrar(aprobado=True, distancia=-0.1, latencia_ms=10.0)
    with pytest.raises(ValueError):
        monitor.registrar(aprobado=True, distancia=0.5, latencia_ms=-1.0)


def test_monitor_drift_estable():
    monitor = MonitorDriftMLOps(
        tasa_esperada=0.80,
        tolerancia_tasa=0.20,
        distancia_baseline=0.60,
        tolerancia_distancia=0.30,
        min_samples=5,
    )
    for _ in range(8):
        monitor.registrar(aprobado=True, distancia=0.55, latencia_ms=120.0)
    for _ in range(2):
        monitor.registrar(aprobado=False, distancia=0.75, latencia_ms=130.0)

    rep = monitor.evaluar_drift()
    assert rep.total_evaluaciones == 10
    assert rep.tasa_aprobacion == 0.8
    assert rep.alerta_data_drift is False
    assert rep.alerta_concept_drift is False
    assert rep.alerta_drift is False
    assert rep.estado == "ESTABLE"


def test_monitor_drift_detecta_data_y_concept_drift():
    monitor = MonitorDriftMLOps(
        tasa_esperada=0.85,
        tolerancia_tasa=0.20,
        distancia_baseline=0.60,
        tolerancia_distancia=0.30,
        min_samples=5,
    )
    for _ in range(5):
        monitor.registrar(aprobado=False, distancia=1.40, latencia_ms=200.0)

    rep = monitor.evaluar_drift()
    assert rep.alerta_data_drift is True
    assert rep.alerta_concept_drift is True
    assert rep.alerta_drift is True
    assert rep.estado == "DRIFT_DETECTADO"


def test_endpoints_mlops_drift_y_arqueologia():
    biometric_drift_monitor.reset()
    for _ in range(5):
        biometric_drift_monitor.registrar(aprobado=True, distancia=0.58, latencia_ms=95.0)
    client = TestClient(app)

    resp = client.get("/mlops/drift")
    assert resp.status_code == 200
    body = resp.json()
    assert body["modelo"] == "Facenet"
    assert body["total_evaluaciones"] == 5
    assert body["estado"] == "ESTABLE"

    arq = client.get("/mlops/arqueologia?modulo=queues/fsm")
    assert arq.status_code == 200
    assert "EstadoTurno" in arq.json()["clases_detectadas"]

    bad = client.get("/mlops/arqueologia?modulo=../../etc/passwd")
    assert bad.status_code == 400
    biometric_drift_monitor.reset()
