"""Quality Gate de cobertura para el pipeline CI/CD (Semana 14)."""

import argparse
import sys
import xml.etree.ElementTree as ET  # nosec B405


def verificar_cobertura(xml_path: str = "coverage.xml", umbral_minimo: float = 85.0) -> None:
    """Parsea coverage.xml y termina con exit(1) si la cobertura es menor al umbral."""
    try:
        tree = ET.parse(xml_path)  # nosec B314
        root = tree.getroot()
        line_rate = float(root.attrib.get("line-rate", 0.0))
        cobertura_porcentaje = line_rate * 100.0

        print(
            f"[QUALITY GATE] Cobertura calculada: {cobertura_porcentaje:.2f}% "
            f"(Umbral requerido: {umbral_minimo:.2f}%)"
        )

        if cobertura_porcentaje < umbral_minimo:
            print(
                f"[QUALITY GATE FAILED] La cobertura de {cobertura_porcentaje:.2f}% "
                f"es menor al umbral del {umbral_minimo:.2f}%. Build rechazado."
            )
            sys.exit(1)

        print("[QUALITY GATE PASSED] Todas las métricas de cobertura fueron superadas.")
        sys.exit(0)
    except Exception as exc:
        print(f"[ERROR] No se pudo procesar el archivo de cobertura {xml_path}: {exc}")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verifica el umbral mínimo de cobertura en coverage.xml.")
    parser.add_argument("--xml", default="coverage.xml", help="Ruta al archivo coverage.xml")
    parser.add_argument("--min", dest="umbral", type=float, default=85.0, help="Umbral mínimo (%)")
    args = parser.parse_args()
    verificar_cobertura(xml_path=args.xml, umbral_minimo=args.umbral)


if __name__ == "__main__":
    main()
