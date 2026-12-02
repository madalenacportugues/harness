"""Geração e validação de documentação sincronizada com a especificação."""

from pathlib import Path

from harness.spec import Spec


def render_requirements_doc(spec: Spec) -> str:
    """Gera o conteúdo Markdown oficial dos requisitos do projeto."""
    linhas = [
        f"# Especificação Funcional — {spec.project}",
        "",
        f"**Linguagem alvo:** `{spec.language}`",
        "",
        "## Objetivos (`OBJ`)",
    ]
    for obj in spec.objectives:
        linhas.append(f"- **{obj.id}:** {obj.text}")
    linhas.extend(["", "## Restrições Verificáveis (`CON`)"])
    if not spec.constraints:
        linhas.append("- *(Sem restrições adicionais definidas)*")
    else:
        for con in spec.constraints:
            linhas.append(f"- **{con.id}:** {con.text} (`{con.check.type}`)")
    linhas.append("")
    return "\n".join(linhas)


def sync_docs(project_dir: Path, spec: Spec) -> Path:
    """Escreve o ficheiro docs/REQUIREMENTS.md a partir da spec atual."""
    destino = project_dir / "docs" / "REQUIREMENTS.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(render_requirements_doc(spec), encoding="utf-8")
    return destino


def check_docs_up_to_date(project_dir: Path, spec: Spec) -> bool:
    """Verifica se docs/REQUIREMENTS.md existe e reflete exatamente a spec."""
    destino = project_dir / "docs" / "REQUIREMENTS.md"
    if not destino.exists():
        return False
    return destino.read_text(encoding="utf-8") == render_requirements_doc(spec)
