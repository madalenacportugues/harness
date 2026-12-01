"""Recolha estruturada de evidências de engenharia de software."""

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from harness.adapters.base import LanguageAdapter
from harness.adapters.haskell import HaskellAdapter
from harness.adapters.java import JavaAdapter
from harness.adapters.python import PythonAdapter
from harness.docs import check_docs_up_to_date

from harness.checks import LinhaMatriz, build_matrix, parse_junit
from harness.spec import Spec


@dataclass
class PacoteEvidencia:
    """Conjunto completo de provas objetivas recolhidas num dado momento."""

    build_ok: bool
    lint_ok: bool
    tests_ok: bool
    docs_ok: bool
    matriz: list[LinhaMatriz]
    diff: str
    logs: str


def _obter_adaptador(linguagem: str) -> LanguageAdapter:
    adaptadores: dict[str, LanguageAdapter] = {
        "python": PythonAdapter(),
        "java": JavaAdapter(),
        "haskell": HaskellAdapter(),
    }
    return adaptadores[linguagem]


def _git_diff(project_dir: Path, staged: bool) -> str:
    cmd = ["git", "diff", "--cached"] if staged else ["git", "diff", "HEAD"]
    res = subprocess.run(cmd, cwd=project_dir, capture_output=True, text=True, check=False)
    return res.stdout


def collect_evidence(project_dir: Path, spec: Spec, staged: bool = True) -> PacoteEvidencia:
    """Recolhe build, lint, testes, estado da documentação e diff Git."""
    adaptador = _obter_adaptador(spec.language)
    with tempfile.TemporaryDirectory() as tmp:
        ev = adaptador.collect(project_dir, Path(tmp))
        resultados = parse_junit(ev.junit_xml) if ev.junit_xml else {}
    matriz = build_matrix(spec, resultados)
    docs_ok = check_docs_up_to_date(project_dir, spec)
    diff = _git_diff(project_dir, staged=staged)
    return PacoteEvidencia(
        build_ok=ev.build_ok,
        lint_ok=ev.lint_ok,
        tests_ok=ev.tests_ok,
        docs_ok=docs_ok,
        matriz=matriz,
        diff=diff,
        logs=ev.logs,
    )
