"""Interface de linha de comandos da harness."""

import tempfile
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from harness.checks import build_matrix, parse_junit, run_pytest
from harness.spec import Spec, load_spec

app = typer.Typer(
    help="Harness de práticas de engenharia de software.",
    no_args_is_help=True,
)
spec_app = typer.Typer(
    help="Comandos sobre a especificação do projeto.",
    no_args_is_help=True,
)
app.add_typer(spec_app, name="spec")


def _carregar_spec(caminho: Path) -> Spec:
    """Carrega a spec ou termina com uma mensagem de erro legível."""
    try:
        return load_spec(caminho)
    except FileNotFoundError as erro:
        typer.secho(f"Ficheiro não encontrado: {caminho}", fg=typer.colors.RED)
        raise typer.Exit(1) from erro
    except yaml.YAMLError as erro:
        typer.secho(f"YAML inválido: {erro}", fg=typer.colors.RED)
        raise typer.Exit(1) from erro
    except ValidationError as erro:
        typer.secho("Spec inválida:", fg=typer.colors.RED)
        for e in erro.errors():
            local = ".".join(str(x) for x in e["loc"])
            typer.echo(f"  - {local}: {e['msg']}")
        raise typer.Exit(1) from erro


@spec_app.command("validate")
def spec_validate(
    caminho: Path = typer.Argument(
        Path("spec/project.yaml"),
        help="Caminho para o ficheiro da especificação",
    ),
) -> None:
    """Valida o ficheiro de especificação YAML."""
    spec = _carregar_spec(caminho)
    n_obj, n_con = len(spec.objectives), len(spec.constraints)
    typer.secho(
        f"Spec válida ({spec.language}): {n_obj} objetivos, {n_con} restrições.",
        fg=typer.colors.GREEN,
    )


@app.command("check")
def check(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto a verificar"),
) -> None:
    """Corre os testes e apresenta a matriz de rastreabilidade."""
    spec = _carregar_spec(projeto / "spec" / "project.yaml")
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "resultados.xml"
        run_pytest(projeto, xml)
        resultados = parse_junit(xml) if xml.exists() else {}
    linhas = build_matrix(spec, resultados)
    typer.echo("\nMatriz de Rastreabilidade:")
    for linha in linhas:
        cor = typer.colors.GREEN if linha.status == "OK" else typer.colors.RED
        estado = typer.style(f"{linha.status:<10}", fg=cor)
        typer.echo(f"  {linha.req_id:<8} {estado} {', '.join(linha.tests)}")
    if any(linha.status != "OK" for linha in linhas):
        typer.secho("\nVerificação FALHOU.", fg=typer.colors.RED)
        raise typer.Exit(1)
    typer.secho("\nTodos os requisitos estão cobertos e a passar.", fg=typer.colors.GREEN)
