"""Leitura de resultados JUnit XML e construção da matriz de rastreabilidade."""

import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from harness.spec import Spec

_REQ_PATTERN = re.compile(r"(OBJ|CON)[-_](\d+)", re.IGNORECASE)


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
    """Extrai do ficheiro JUnit XML os testes associados a cada requisito (Python, Java e Haskell)."""
    resultados: dict[str, list[ResultadoTeste]] = {}
    raiz = ET.parse(xml_path).getroot()
    for caso in raiz.iter("testcase"):
        falhou = any(caso.find(tag) is not None for tag in ("failure", "error", "skipped"))
        nome = caso.get("name", "?")
        req_ids: set[str] = set()

        # 1. Suporte Python (@pytest.mark.req) via <property name="req" ...>
        for prop in caso.iter("property"):
            if prop.get("name") == "req":
                valor = prop.get("value", "").strip().upper()
                if valor:
                    req_ids.add(valor)

        # 2. Suporte Java / Haskell via nome do teste (ex.: test_OBJ_01_... ou "OBJ-01: ...")
        for prefixo, numero in _REQ_PATTERN.findall(nome):
            req_ids.add(f"{prefixo.upper()}-{numero}")

        for req_id in sorted(req_ids):
            resultados.setdefault(req_id, []).append(ResultadoTeste(nome, not falhou))
    return resultados


def build_matrix(spec: Spec, resultados: dict[str, list[ResultadoTeste]]) -> list[LinhaMatriz]:
    """Cruza os requisitos da spec com os resultados dos testes."""
    linhas: list[LinhaMatriz] = []
    requisitos = [(obj.id, obj.text) for obj in spec.objectives] + [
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