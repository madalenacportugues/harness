"""Interface comum para adaptadores de linguagens de programação."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class EvidenciaTecnica:
    """Resultado objetivo da compilação, análise estática e testes."""

    build_ok: bool
    lint_ok: bool
    tests_ok: bool
    junit_xml: Path | None
    logs: str


class LanguageAdapter(Protocol):
    """Contrato que qualquer linguagem suportada pela harness deve cumprir."""

    def collect(self, project_dir: Path, work_dir: Path) -> EvidenciaTecnica:
        """Executa build, linter e testes no diretório do projeto."""
        ...
