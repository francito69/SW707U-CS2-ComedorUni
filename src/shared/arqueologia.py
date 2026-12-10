"""
Agente de Arqueología de Código AST (Semana 15).
Recupera estructura, dependencias (coupling), complejidad ciclomática (McCabe)
y sugerencias de refactorización con formato trazable estilo MLOps.
"""
import ast
import uuid
from pathlib import Path
from typing import Any, Dict, List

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


def _cc(node: ast.AST) -> int:
    c = 1
    for child in ast.walk(node):
        if isinstance(child, BRANCH_NODES):
            c += 1
        elif isinstance(child, ast.BoolOp):
            c += max(0, len(child.values) - 1)
    return c


def _extraer_dependencias(tree: ast.AST) -> List[str]:
    deps = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                deps.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod:
                deps.add(mod)
            elif node.level > 0:
                deps.add("." * node.level)
    return sorted(deps)


class AgenteArqueologiaAST:
    """Analizador estático AST para recuperación de diseño y detección de deuda."""

    def __init__(self, source: str, nombre_origen: str = "<modulo>"):
        self.source = source
        self.nombre_origen = nombre_origen

    @classmethod
    def desde_archivo(cls, path: Path) -> "AgenteArqueologiaAST":
        return cls(path.read_text(encoding="utf-8"), nombre_origen=path.as_posix())

    def analizar_estructura(self) -> Dict[str, Any]:
        try:
            tree = ast.parse(self.source)
        except SyntaxError as exc:
            raise ValueError(f"Error de sintaxis en {self.nombre_origen}: {exc.msg}") from exc

        funciones: List[Dict[str, Any]] = []
        sugerencias: List[Dict[str, str]] = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cc = _cc(node)
                tiene_docstring = ast.get_docstring(node) is not None
                tiene_retorno = node.returns is not None
                params = [a.arg for a in node.args.args if a.arg != "self"]
                funciones.append({
                    "nombre": node.name,
                    "asincrona": isinstance(node, ast.AsyncFunctionDef),
                    "parametros": params,
                    "complejidad_ciclomatica": cc,
                    "tiene_docstring": tiene_docstring,
                    "tiene_anotacion_retorno": tiene_retorno,
                })
                if cc > 10:
                    sugerencias.append({
                        "funcion": node.name,
                        "motivo": f"CC={cc} > 10",
                        "accion": "Extract Method / Replace Conditional with Polymorphism",
                    })
                if not tiene_retorno:
                    sugerencias.append({
                        "funcion": node.name,
                        "motivo": "sin_tipo_retorno",
                        "accion": "Agregar anotación de tipo de retorno",
                    })

        clases = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        dependencias = _extraer_dependencias(tree)
        max_cc = max((f["complejidad_ciclomatica"] for f in funciones), default=0)
        avg_cc = round(
            sum(f["complejidad_ciclomatica"] for f in funciones) / len(funciones), 2
        ) if funciones else 0.0
        coupling_score = round(min(1.0, len(dependencias) / 15.0), 2)

        return {
            "run_id": uuid.uuid4().hex[:8],
            "origen": self.nombre_origen,
            "clases_detectadas": clases,
            "dependencias": dependencias,
            "total_funciones": len(funciones),
            "metrics": {
                "max_cyclomatic_complexity": max_cc,
                "avg_cyclomatic_complexity": avg_cc,
                "coupling_score": coupling_score,
            },
            "funciones": funciones,
            "refactor_suggestions": sugerencias,
        }
