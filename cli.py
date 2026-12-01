"""Interface de linha de comandos da harness."""

from pathlib import Path
from typing import Literal, cast

import typer
from harness.ai import ask_ai
from harness.docs import sync_docs
from harness.evidence import collect_evidence
from harness.review import decidir, run_review
from harness.scaffold import init_project

from harness.spec import load_spec

app = typer.Typer(
    help="Harness de engenharia de software assistida por IA.",
    no_args_is_help=True,
)
spec_app = typer.Typer(
    help="Gestão da especificação do projeto.",
    no_args_is_help=True,
)
docs_app = typer.Typer(
    help="Documentação gerada a partir da spec.",
    no_args_is_help=True,
)
app.add_typer(spec_app, name="spec")
app.add_typer(docs_app, name="docs")


@app.command("init")
def cmd_init(
    pasta: Path = typer.Argument(..., help="Diretório do novo projeto"),
    lang: str = typer.Option("python", help="Linguagem: python, java ou haskell"),
) -> None:
    """Inicializa um novo projeto configurado com a harness."""
    if lang not in ("python", "java", "haskell"):
        typer.secho(
            "Linguagem inválida. Usa: python, java ou haskell.",
            fg=typer.colors.RED,
        )
        raise typer.Exit(1)
    init_project(pasta, cast(Literal["python", "java", "haskell"], lang))
    typer.secho(
        f"Projeto '{pasta}' inicializado para {lang}.",
        fg=typer.colors.GREEN,
    )


@spec_app.command("draft")
def spec_draft(
    enunciado: Path = typer.Argument(..., help="Ficheiro .txt/.md com o enunciado"),
    saida: Path = typer.Option(Path("spec/project.yaml"), help="Ficheiro YAML de destino"),
) -> None:
    """Transforma um enunciado em spec/project.yaml com apoio da IA."""
    texto = enunciado.read_text(encoding="utf-8")
    sys_p = (
        "Converte o enunciado num ficheiro YAML válido com os campos: "
        "project, language (python|java|haskell), objectives (id: OBJ-01, text) "
        "e constraints (id: CON-01, text, check: {type: custom, how: ...}). "
        "Responde APENAS com YAML puro."
    )
    yaml_gerado = ask_ai(sys_p, texto).strip().strip("`").removeprefix("yaml").strip()
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(yaml_gerado + "\n", encoding="utf-8")
    typer.secho(
        f"Rascunho guardado em {saida}. Revê e valida com `harness spec validate`.",
        fg=typer.colors.GREEN,
    )


@docs_app.command("sync")
def docs_sync(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto"),
) -> None:
    """Gera docs/REQUIREMENTS.md a partir da spec."""
    spec = load_spec(projeto / "spec" / "project.yaml")
    destino = sync_docs(projeto, spec)
    typer.secho(f"Escrito: {destino}", fg=typer.colors.GREEN)


@app.command("review")
def cmd_review(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto"),
    staged: bool = typer.Option(True, help="Analisar alterações staged (git diff --cached)"),
) -> None:
    """Recolhe evidências e pede sugestões de patch ao agente de IA."""
    spec = load_spec(projeto / "spec" / "project.yaml")
    pacote = collect_evidence(projeto, spec, staged=staged)
    sugestoes = run_review(projeto, spec, pacote)

    if not sugestoes:
        typer.secho("Sem problemas detetados.", fg=typer.colors.GREEN)
        return

    for s in sugestoes:
        typer.secho(f"[{s.id}] ({s.severity}) {s.reason}", fg=typer.colors.YELLOW)
        typer.echo(s.patch)
        typer.echo()


@app.command("decide")
def cmd_decide(
    sugestao_id: str = typer.Argument(..., help="ID da sugestão, ex.: F-01"),
    aplicar: bool = typer.Option(False, "--apply/--ignore", help="Aplicar ou ignorar a sugestão"),
    projeto: Path = typer.Option(Path("."), help="Pasta do projeto"),
) -> None:
    """Aplica ou ignora uma sugestão guardada pelo `harness review`."""
    try:
        s = decidir(projeto, sugestao_id, aplicar)
    except (KeyError, RuntimeError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED)
        raise typer.Exit(1) from exc
    typer.secho(f"{s.id}: {s.status}", fg=typer.colors.GREEN)
