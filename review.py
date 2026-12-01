"""Motor de revisão híbrida: a IA sugere patches, o programador decide."""

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from harness.ai import ask_ai
from harness.docs import render_requirements_doc
from harness.evidence import PacoteEvidencia

from harness.spec import Spec

SYSTEM_REVIEW = """És um revisor sénior de engenharia de software. Analisa a especificação (OBJ/CON), as evidências objetivas (build, lint, testes, docs) e o git diff. Responde APENAS com uma lista JSON válida no formato:
[
    {
        "id": "F-01",
        "severity": "alta|media|baixa",
        "reason": "Explicação clara em português do problema detetado",
        "patch": "--- a/ficheiro.py\\n+++ b/ficheiro.py\\n@@ ... @@\\n..."
    }
]
Se não existirem problemas, responde apenas []. Nunca alteres ficheiros diretamente."""


@dataclass
class SugestaoPatch:
    """Uma sugestão individual devolvida pelo agente de IA."""

    id: str
    severity: str
    reason: str
    patch: str
    status: str = "PENDENTE"  # PENDENTE, APLICADO, IGNORADO


def _pasta_reviews(project_dir: Path) -> Path:
    pasta = project_dir / ".harness" / "reviews"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _guardar(project_dir: Path, sugestoes: list[SugestaoPatch]) -> None:
    """Grava as sugestões em .harness/reviews/latest.json."""
    ficheiro = _pasta_reviews(project_dir) / "latest.json"
    dados = [asdict(s) for s in sugestoes]
    ficheiro.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _carregar(project_dir: Path) -> list[SugestaoPatch]:
    """Lê as sugestões guardadas na última revisão."""
    ficheiro = _pasta_reviews(project_dir) / "latest.json"
    if not ficheiro.exists():
        return []
    dados: list[dict[str, str]] = json.loads(ficheiro.read_text(encoding="utf-8"))
    return [SugestaoPatch(**d) for d in dados]


def run_review(project_dir: Path, spec: Spec, pacote: PacoteEvidencia) -> list[SugestaoPatch]:
    """Pede à IA sugestões de patch e guarda-as em .harness/reviews/latest.json."""
    contexto = (
        f"## Especificação\n{render_requirements_doc(spec)}\n\n"
        f"## Evidências\n"
        f"build_ok={pacote.build_ok} lint_ok={pacote.lint_ok} "
        f"tests_ok={pacote.tests_ok} docs_ok={pacote.docs_ok}\n\n"
        f"## Matriz\n{pacote.matriz}\n\n"
        f"## Logs\n{pacote.logs}\n\n"
        f"## Git diff\n{pacote.diff}\n"
    )
    resposta = ask_ai(SYSTEM_REVIEW, contexto).strip()
    resposta = resposta.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        bruto = json.loads(resposta)
    except json.JSONDecodeError as exc:
        raise ValueError(f"A IA não devolveu JSON válido: {exc}") from exc
    if not isinstance(bruto, list):
        raise ValueError("A IA devolveu JSON que não é uma lista.")

    sugestoes = [
        SugestaoPatch(
            id=str(d["id"]),
            severity=str(d["severity"]),
            reason=str(d["reason"]),
            patch=str(d["patch"]),
        )
        for d in bruto
    ]
    _guardar(project_dir, sugestoes)
    return sugestoes


def decidir(project_dir: Path, sugestao_id: str, aplicar: bool) -> SugestaoPatch:
    """Aplica (git apply) ou ignora uma sugestão e regista a decisão."""
    sugestoes = _carregar(project_dir)
    alvo = next((s for s in sugestoes if s.id == sugestao_id), None)
    if alvo is None:
        raise KeyError(f"Sugestão {sugestao_id} não encontrada.")

    if aplicar:
        patch = alvo.patch if alvo.patch.endswith("\n") else alvo.patch + "\n"
        res = subprocess.run(
            ["git", "apply", "-"],
            cwd=project_dir,
            input=patch,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"git apply falhou:\n{res.stderr}")
        alvo.status = "APLICADO"
    else:
        alvo.status = "IGNORADO"

    _guardar(project_dir, sugestoes)
    return alvo
