"""
Monitoreo MLOps de Data Drift y Concept Drift para verificación biométrica (Semana 15).
Observa el desempeño del modelo Facenet en producción sin bloquear el flujo principal.
"""
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque


@dataclass(frozen=True)
class EvaluacionBiometrica:
    timestamp: float
    aprobado: bool
    distancia: float
    latencia_ms: float


@dataclass(frozen=True)
class RegistroDriftMLOps:
    timestamp: float
    modelo: str
    total_evaluaciones: int
    tasa_aprobacion: float
    distancia_promedio: float
    latencia_promedio_ms: float
    alerta_data_drift: bool
    alerta_concept_drift: bool
    alerta_drift: bool
    estado: str


class MonitorDriftMLOps:
    """Detecta Data Drift (distancia facial) y Concept Drift (tasa de aprobación)."""

    def __init__(
        self,
        modelo: str = "Facenet",
        tasa_esperada: float = 0.85,
        tolerancia_tasa: float = 0.20,
        distancia_baseline: float = 0.60,
        tolerancia_distancia: float = 0.35,
        min_samples: int = 5,
        max_samples: int = 500,
    ):
        if min_samples < 1:
            raise ValueError("min_samples debe ser >= 1")
        self.modelo = modelo
        self.tasa_esperada = tasa_esperada
        self.tolerancia_tasa = tolerancia_tasa
        self.distancia_baseline = distancia_baseline
        self.tolerancia_distancia = tolerancia_distancia
        self.min_samples = min_samples
        self._lock = threading.Lock()
        self._evaluaciones: Deque[EvaluacionBiometrica] = deque(maxlen=max_samples)

    def registrar(self, aprobado: bool, distancia: float, latencia_ms: float) -> None:
        if distancia < 0 or latencia_ms < 0:
            raise ValueError("distancia y latencia_ms deben ser >= 0")
        ev = EvaluacionBiometrica(
            timestamp=time.time(),
            aprobado=bool(aprobado),
            distancia=float(distancia),
            latencia_ms=float(latencia_ms),
        )
        with self._lock:
            self._evaluaciones.append(ev)

    def evaluar_drift(self) -> RegistroDriftMLOps:
        with self._lock:
            items = list(self._evaluaciones)

        total = len(items)
        if total == 0:
            return RegistroDriftMLOps(
                timestamp=time.time(),
                modelo=self.modelo,
                total_evaluaciones=0,
                tasa_aprobacion=0.0,
                distancia_promedio=0.0,
                latencia_promedio_ms=0.0,
                alerta_data_drift=False,
                alerta_concept_drift=False,
                alerta_drift=False,
                estado="SIN_DATOS",
            )

        aprobados = sum(1 for e in items if e.aprobado)
        tasa_actual = round(aprobados / total, 4)
        dist_prom = round(sum(e.distancia for e in items) / total, 4)
        lat_prom = round(sum(e.latencia_ms for e in items) / total, 3)

        if total < self.min_samples:
            return RegistroDriftMLOps(
                timestamp=time.time(),
                modelo=self.modelo,
                total_evaluaciones=total,
                tasa_aprobacion=tasa_actual,
                distancia_promedio=dist_prom,
                latencia_promedio_ms=lat_prom,
                alerta_data_drift=False,
                alerta_concept_drift=False,
                alerta_drift=False,
                estado="MUESTRA_INSUFICIENTE",
            )

        data_drift = abs(dist_prom - self.distancia_baseline) > self.tolerancia_distancia
        concept_drift = abs(tasa_actual - self.tasa_esperada) > self.tolerancia_tasa
        alerta = data_drift or concept_drift
        estado = "DRIFT_DETECTADO" if alerta else "ESTABLE"

        return RegistroDriftMLOps(
            timestamp=time.time(),
            modelo=self.modelo,
            total_evaluaciones=total,
            tasa_aprobacion=tasa_actual,
            distancia_promedio=dist_prom,
            latencia_promedio_ms=lat_prom,
            alerta_data_drift=data_drift,
            alerta_concept_drift=concept_drift,
            alerta_drift=alerta,
            estado=estado,
        )

    def reset(self) -> None:
        with self._lock:
            self._evaluaciones.clear()


biometric_drift_monitor = MonitorDriftMLOps()
