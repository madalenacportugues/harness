"""Interface de linha de comandos principal da harness."""

import tempfile
from pathlib import Path

import typer
import yaml

from harness.ai import ask_ai
from harness.checks import build_matrix, parse_junit, run_pytest
from harness.docs import sync_docs
from harness.evidence import collect_evidence
from harness.review import decidir, run_review
from harness.scaffold import init_project
from harness.spec import Spec

app = typer.Typer(
    name="harness",
    help="Harness de engenharia de software orientada por especificações.",
    no_args_is_help=True,
)
spec_app = typer.Typer(help="Comandos sobre a especificação do projeto.")
docs_app = typer.Typer(help="Documentação gerada a partir da spec.")
app.add_typer(spec_app, name="spec")
app.add_typer(docs_app, name="docs")


def _carregar_spec(caminho: Path) -> Spec:
    """Lê e valida um ficheiro spec/project.yaml."""
    if not caminho.exists():
        typer.secho(f"Especificação não encontrada: {caminho}", fg=typer.colors.RED)
        raise typer.Exit(1)
    try:
        dados = yaml.safe_load(caminho.read_text(encoding="utf-8"))
        return Spec.model_validate(dados)
    except Exception as erro:
        typer.secho(f"Especificação inválida:\n{erro}", fg=typer.colors.RED)
        raise typer.Exit(1) from erro


@app.command("init")
def cmd_init(
    pasta: Path = typer.Argument(..., help="Diretório do novo projeto"),
    lang: str = typer.Option("python", help="Linguagem: python, java ou haskell"),
) -> None:
    """Inicializa um novo projeto configurado com a harness."""
    if lang not in ("python", "java", "haskell"):
        typer.secho("Linguagem inválida. Usa: python, java ou haskell.", fg=typer.colors.RED)
        raise typer.Exit(1)
    init_project(pasta, lang)  # type: ignore[arg-type]
    typer.secho(
        f"Projeto '{pasta}' inicializado com sucesso!\n"
        f"1. Abre '{pasta}/enunciado.txt' e cola o teu enunciado.\n"
        f"2. Corre: uv run harness spec generate {pasta}",
        fg=typer.colors.GREEN,
    )


@spec_app.command("validate")
def spec_validate(
    caminho: Path = typer.Argument(
        Path("spec/project.yaml"),
        help="Caminho para o ficheiro da especificação",
    ),
) -> None:
    """Valida o ficheiro de especificação YAML."""
    spec = _carregar_spec(caminho)
    typer.secho(
        f"Spec válida: {spec.project} ({spec.language}) — "
        f"{len(spec.objectives)} OBJ, {len(spec.constraints)} CON.",
        fg=typer.colors.GREEN,
    )


@spec_app.command("generate")
def spec_generate(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto com o enunciado.txt"),
    lang: str = typer.Option("python", help="Linguagem alvo: python, java ou haskell"),
) -> None:
    """Lê o enunciado.txt da pasta e gera o spec/project.yaml automaticamente com IA."""
    enunciado_path = projeto / "enunciado.txt"
    if not enunciado_path.exists():
        typer.secho(f"Ficheiro de enunciado não encontrado: {enunciado_path}", fg=typer.colors.RED)
        raise typer.Exit(1)

    texto_enunciado = enunciado_path.read_text(encoding="utf-8").strip()
    nome_projeto = projeto.resolve().name

    sistema = (
        "És um arquiteto de software. Converte o enunciado fornecido numa "
        "especificação YAML válida com os campos: project, language, "
        "objectives (lista de {id: OBJ-01, text: ...}) e constraints "
        "(lista de {id: CON-01, text: ..., check: {type: pytest|file_exists|grep|custom, ...}}). "
        "Responde APENAS com YAML válido, sem blocos markdown."
    )
    prompt = f"Nome do projeto: {nome_projeto}\nLinguagem: {lang}\n\nEnunciado:\n{texto_enunciado}"

    try:
        typer.echo("A contactar o agente de IA para gerar a especificação...")
        resposta = ask_ai(sistema, prompt).strip()
        yaml_texto = resposta.removeprefix("```yaml").removeprefix("```").removesuffix("```").strip()

        spec_dir = projeto / "spec"
        spec_dir.mkdir(parents=True, exist_ok=True)
        spec_file = spec_dir / "project.yaml"
        spec_file.write_text(yaml_texto + "\n", encoding="utf-8")
        typer.secho(f"Especificação gerada com sucesso em {spec_file}!", fg=typer.colors.GREEN)
    except Exception as erro:
        typer.secho(f"Erro ao gerar especificação com IA: {erro}", fg=typer.colors.RED)
        raise typer.Exit(1) from erro


@spec_app.command("draft")
def spec_draft(
    descricao: str = typer.Argument(..., help="Descrição em linguagem natural do projeto"),
    saida: Path = typer.Option(Path("spec/project.yaml"), help="Ficheiro YAML de destino"),
    lang: str = typer.Option("python", help="Linguagem alvo: python, java ou haskell"),
) -> None:
    """Gera um rascunho de spec/project.yaml a partir de texto livre."""
    if lang not in ("python", "java", "haskell"):
        typer.secho("Linguagem inválida. Usa: python, java ou haskell.", fg=typer.colors.RED)
        raise typer.Exit(1)
    sistema = (
        "És um arquiteto de software. Converte a descrição fornecida numa "
        "especificação YAML válida com os campos: project, language, "
        "objectives (lista de {id: OBJ-01, text: ...}) e constraints "
        "(lista de {id: CON-01, text: ..., check: {type: pytest|file_exists|grep, ...}}). "
        "Responde APENAS com YAML válido, sem blocos markdown."
    )
    resposta = ask_ai(sistema, f"Linguagem alvo: {lang}\n\nDescrição:\n{descricao}").strip()
    rascunho = resposta.removeprefix("```yaml").removeprefix("```").removesuffix("```").strip()
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(rascunho, encoding="utf-8")
    typer.secho(f"Rascunho escrito em {saida}.", fg=typer.colors.GREEN)


@docs_app.command("sync")
def docs_sync(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto"),
) -> None:
    """Gera ou atualiza docs/REQUIREMENTS.md a partir da spec."""
    spec = _carregar_spec(projeto / "spec" / "project.yaml")
    destino = sync_docs(projeto, spec)
    typer.secho(f"Documentação sincronizada: {destino}", fg=typer.colors.GREEN)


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


@app.command("review")
def cmd_review(
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto a rever"),
) -> None:
    """Recolhe evidências e pede sugestões de patch ao agente de IA."""
    spec = _carregar_spec(projeto / "spec" / "project.yaml")
    pacote = collect_evidence(projeto, spec)
    sugestoes = run_review(projeto, spec, pacote)
    if not sugestoes:
        typer.secho("Nenhum problema detetado pelo revisor.", fg=typer.colors.GREEN)
        return
    for s in sugestoes:
        typer.echo(f"[{s.id}] ({s.severity}) {s.reason}")
        typer.echo(s.patch)


def _executar_decisao(
    sugestao_id: str,
    aplicar: bool,
    projeto: Path,
) -> None:
    """Aplica ou ignora uma sugestão guardada e mostra o resultado."""
    try:
        alvo = decidir(projeto, sugestao_id, aplicar)
        typer.secho(f"Sugestão {alvo.id}: {alvo.status}", fg=typer.colors.GREEN)
    except Exception as erro:
        typer.secho(f"Erro ao processar {sugestao_id}: {erro}", fg=typer.colors.RED)
        raise typer.Exit(1) from erro


@app.command("apply")
def cmd_apply(
    sugestao_id: str = typer.Argument(..., help="ID da sugestão (ex.: F-01)"),
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto"),
) -> None:
    """Aplica uma sugestão de patch validada com git apply."""
    _executar_decisao(sugestao_id, True, projeto)


@app.command("ignore")
def cmd_ignore(
    sugestao_id: str = typer.Argument(..., help="ID da sugestão (ex.: F-01)"),
    projeto: Path = typer.Argument(Path("."), help="Pasta do projeto"),
) -> None:
    """Marca uma sugestão de patch como ignorada."""
    _executar_decisao(sugestao_id, False, projeto)