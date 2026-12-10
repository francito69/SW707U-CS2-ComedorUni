"""
Analizador de Complejidad Ciclomática (McCabe) sobre src/ (Semana 12).
Uso: python scripts/medir_complejidad.py [--max 15]
"""
import argparse
import ast
import sys
from pathlib import Path
from typing import List, Tuple

BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.ExceptHandler,
    ast.IfExp,
    ast.comprehension,
)


def cyclomatic_complexity(node: ast.AST) -> int:
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)
    return complexity


def analyze_directory(src_dir: Path) -> List[Tuple[int, str, str]]:
    results: List[Tuple[int, str, str]] = []
    for py_file in sorted(src_dir.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        rel = py_file.relative_to(src_dir.parent).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cc = cyclomatic_complexity(node)
                results.append((cc, rel, node.name))
    results.sort(reverse=True)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Medir complejidad ciclomática McCabe")
    parser.add_argument("--src", default="src", help="Directorio fuente")
    parser.add_argument("--top", type=int, default=10, help="Top funciones a mostrar")
    parser.add_argument("--max", type=int, default=20, help="Umbral máximo permitido")
    args = parser.parse_args()

    src_dir = Path(args.src)
    results = analyze_directory(src_dir)
    if not results:
        print("No se encontraron funciones.")
        return 0

    avg = sum(r[0] for r in results) / len(results)
    high = [r for r in results if r[0] > 10]
    print(f"Funciones analizadas: {len(results)} | Complejidad promedio: {avg:.2f} | >10: {len(high)}")
    print(f"Top {args.top} funciones más complejas:")
    for cc, file_path, fn_name in results[: args.top]:
        print(f"  CC={cc:2d}  {file_path}::{fn_name}")

    exceeded = [r for r in results if r[0] > args.max]
    if exceeded:
        print(f"ALERTA: {len(exceeded)} función(es) superan el umbral --max {args.max}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
