"""Pruebas unitarias TDD (patrón AAA) para el Quality Gate de cobertura (Semana 14)."""

import pytest

from scripts.verify_quality_gate import verificar_cobertura


def test_quality_gate_passes_when_coverage_exceeds_threshold(tmp_path):
    # Arrange
    xml_file = tmp_path / "coverage.xml"
    xml_file.write_text('<?xml version="1.0" ?><coverage line-rate="0.88"></coverage>', encoding="utf-8")

    # Act & Assert
    with pytest.raises(SystemExit) as exc:
        verificar_cobertura(str(xml_file), umbral_minimo=85.0)
    assert exc.value.code == 0


def test_quality_gate_passes_at_exact_boundary_threshold(tmp_path):
    # Arrange (boundary test: kills '<' vs '<=' mutant)
    xml_file = tmp_path / "coverage.xml"
    xml_file.write_text('<?xml version="1.0" ?><coverage line-rate="0.85"></coverage>', encoding="utf-8")

    # Act & Assert
    with pytest.raises(SystemExit) as exc:
        verificar_cobertura(str(xml_file), umbral_minimo=85.0)
    assert exc.value.code == 0


def test_quality_gate_fails_when_coverage_below_threshold(tmp_path):
    # Arrange
    xml_file = tmp_path / "coverage.xml"
    xml_file.write_text('<?xml version="1.0" ?><coverage line-rate="0.40"></coverage>', encoding="utf-8")

    # Act & Assert
    with pytest.raises(SystemExit) as exc:
        verificar_cobertura(str(xml_file), umbral_minimo=85.0)
    assert exc.value.code == 1


def test_quality_gate_fails_when_xml_missing(tmp_path):
    # Arrange
    missing = tmp_path / "does_not_exist.xml"

    # Act & Assert
    with pytest.raises(SystemExit) as exc:
        verificar_cobertura(str(missing), umbral_minimo=85.0)
    assert exc.value.code == 1
