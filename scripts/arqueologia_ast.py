"""
CLI del Agente de Arqueología de Código AST (Semana 15).
Uso: python scripts/arqueologia_ast.py [--target src/modules/auth/service.py]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.shared.arqueologia import AgenteArqueologiaAST  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Agente de Arqueología de Código AST")
    parser.add_argument(
        "--target",
        default="src/modules/auth/service.py",
        help="Archivo Python a analizar",
    )
    args = parser.parse_args()
    agente = AgenteArqueologiaAST.desde_archivo(Path(args.target))
    print(json.dumps(agente.analizar_estructura(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
