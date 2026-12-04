"""Motor de revisão híbrida: a IA sugere patches, o programador decide."""

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from harness.ai import ask_ai
from harness.docs import render_requirements_doc
from harness.evidence import PacoteEvidencia
from harness.spec import Spec

SYSTEM_REVIEW = """És um revisor sénior de engenharia de software. Analisa a especificação (OBJ/CON), os ficheiros reais do projeto, as evidências objetivas (build, lint, testes, docs) e o git diff. Responde APENAS com uma lista JSON válida no formato:
[
    {
        "id": "F-01",
        "severity": "alta|media|baixa",
        "reason": "Explicação clara em português do problema detetado",
        "patch": "--- a/code/ficheiro.py\\n+++ b/code/ficheiro.py\\n@@ -1,3 +1,4 @@\\n..."
    }
]
Usa exclusivamente os caminhos reais fornecidos na secção Ficheiros do Projeto (ex.: code/carrinho.py ou tests/test_carrinho.py) e inclui números de linha exatos nos cabeçalhos @@. Se não existirem problemas, responde apenas []. Nunca alteres ficheiros diretamente."""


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


def _listar_codigo_projeto(project_dir: Path) -> str:
    """Devolve os caminhos reais e o conteúdo dos ficheiros .py do projeto para a IA não alucinar nomes."""
    blocos: list[str] = []
    for pasta in ("code", "tests"):
        base = project_dir / pasta
        if base.exists():
            for ficheiro in sorted(base.rglob("*.py")):
                rel = ficheiro.relative_to(project_dir)
                conteudo = ficheiro.read_text(encoding="utf-8")
                blocos.append(f"### {rel}\n```python\n{conteudo}\n```")
    return "\n\n".join(blocos)


def run_review(project_dir: Path, spec: Spec, pacote: PacoteEvidencia) -> list[SugestaoPatch]:
    """Pede à IA sugestões de patch e guarda-as em .harness/reviews/latest.json."""
    contexto = (
        f"## Especificação\n{render_requirements_doc(spec)}\n\n"
        f"## Ficheiros do Projeto\n{_listar_codigo_projeto(project_dir)}\n\n"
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


import difflib


def _encontrar_ficheiro_real(project_dir: Path, patch: str) -> Path:
    """Localiza o ficheiro real mesmo que o diff tenha caminho relativo ou nome errado."""
    candidatos = []
    for linha in patch.splitlines():
        if linha.startswith(("--- a/", "+++ b/")):
            candidatos.append(linha[6:].strip())

    for c in candidatos:
        if (project_dir / c).exists():
            return project_dir / c
        if (project_dir / "code" / c).exists():
            return project_dir / "code" / c

    # Procura nos ficheiros .py reais pelo nome de função/classe mencionado no diff
    palavras_chave = [
        l[1:].strip().split("(")[0]
        for l in patch.splitlines()
        if l.startswith((" ", "-", "@@")) and ("def " in l or "class " in l)
    ]
    for pasta in ("code", "tests"):
        base = project_dir / pasta
        if base.exists():
            for f in sorted(base.rglob("*.py")):
                conteudo = f.read_text(encoding="utf-8")
                if any(pk and pk in conteudo for pk in palavras_chave):
                    return f

    raise FileNotFoundError("Nenhum ficheiro correspondente encontrado para o patch.")


def _aplicar_hunks_fuzzy(ficheiro: Path, patch: str) -> None:
    """Aplica os hunks do diff por semelhança de linhas, sem depender de git apply."""
    linhas_ficheiro = ficheiro.read_text(encoding="utf-8").splitlines()
    linhas_patch = patch.splitlines()
    i = 0

    while i < len(linhas_patch):
        if not linhas_patch[i].startswith("@@"):
            i += 1
            continue

        hunk: list[str] = []
        j = i + 1
        while j < len(linhas_patch) and not linhas_patch[j].startswith(("@@", "--- a/", "+++ b/")):
            hunk.append(linhas_patch[j])
            j += 1

        # Separa o que existia antes (' ' e '-') do que deve ficar depois (' ' e '+')
        antes = [l[1:] for l in hunk if l.startswith((" ", "-"))]
        depois = [l[1:] for l in hunk if l.startswith((" ", "+"))]

        if antes:
            n = len(antes)
            melhor_idx = -1
            melhor_score = 0.0
            bloco_antes_str = "\n".join(antes)

            # Janela deslizante para encontrar a zona mais parecida no ficheiro real
            for idx in range(max(1, len(linhas_ficheiro) - n + 1)):
                janela = "\n".join(linhas_ficheiro[idx : idx + n])
                score = difflib.SequenceMatcher(None, bloco_antes_str, janela).ratio()
                if score > melhor_score:
                    melhor_score = score
                    melhor_idx = idx

            if melhor_idx != -1 and melhor_score >= 0.45:
                linhas_ficheiro[melhor_idx : melhor_idx + n] = depois
            else:
                raise RuntimeError(f"Não foi possível alinhar o bloco no ficheiro {ficheiro.name}.")

        i = j

    ficheiro.write_text("\n".join(linhas_ficheiro) + "\n", encoding="utf-8")


def decidir(project_dir: Path, sugestao_id: str, aplicar: bool) -> SugestaoPatch:
    """Aplica ou ignora uma sugestão e regista a decisão."""
    sugestoes = _carregar(project_dir)
    alvo = next((s for s in sugestoes if s.id == sugestao_id), None)
    if alvo is None:
        raise KeyError(f"Sugestão {sugestao_id} não encontrada.")

    if aplicar:
        ficheiro = _encontrar_ficheiro_real(project_dir, alvo.patch)
        _aplicar_hunks_fuzzy(ficheiro, alvo.patch)
        alvo.status = "APLICADO"
    else:
        alvo.status = "IGNORADO"

    _guardar(project_dir, sugestoes)
    return alvo
