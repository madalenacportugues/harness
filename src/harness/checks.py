"""Leitura de resultados JUnit XML e construção da matriz de rastreabilidade."""

import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from harness.spec import Spec


@dataclass
class ResultadoTeste:
    """Resultado individual de um caso de teste."""

    name: str
    passed: bool


@dataclass
class LinhaMatriz:
    """Linha da matriz de rastreabilidade: requisito, estado e testes associados."""

    req_id: str
    text: str
    status: str  # "OK", "FALHA" ou "SEM TESTE"
    tests: list[str] = field(default_factory=list)


def run_pytest(project_dir: Path, xml_path: Path) -> None:
    """Executa o pytest no projeto alvo e exporta o relatório em JUnit XML."""
    subprocess.run(
        [sys.executable, "-m", "pytest", f"--junitxml={xml_path}", "-q"],
        cwd=project_dir,
        check=False,
    )


def parse_junit(xml_path: Path) -> dict[str, list[ResultadoTeste]]:
    """Extrai do ficheiro JUnit XML os testes associados a cada requisito."""
    resultados: dict[str, list[ResultadoTeste]] = {}
    raiz = ET.parse(xml_path).getroot()
    for caso in raiz.iter("testcase"):
        falhou = any(caso.find(tag) is not None for tag in ("failure", "error", "skipped"))
        nome = caso.get("name", "?")
        for prop in caso.iter("property"):
            if prop.get("name") == "req":
                req_id = prop.get("value", "")
                resultados.setdefault(req_id, []).append(ResultadoTeste(nome, not falhou))
    return resultados

def build_matrix(
    spec: Spec, resultados: dict[str, list[ResultadoTeste]]
) -> list[LinhaMatriz]:
    """Cruza os requisitos da spec com os resultados dos testes."""
    linhas: list[LinhaMatriz] = []
    requisitos = [
        (obj.id, obj.text) for obj in spec.objectives
    ] + [
        (con.id, con.text) for con in spec.constraints
    ]
    for req_id, text in requisitos:
        testes = resultados.get(req_id, [])
        nomes = [t.name for t in testes]
        if not testes:
            estado = "SEM TESTE"
        elif all(t.passed for t in testes):
            estado = "OK"
        else:
            estado = "FALHA"
        linhas.append(LinhaMatriz(req_id=req_id, text=text, status=estado, tests=nomes))
    return linhas