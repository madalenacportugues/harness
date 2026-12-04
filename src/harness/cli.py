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
from harness.scaffold import ensure_language_scaffold, init_project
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

    caminhos = {
        "python": (f"{pasta}/code/", f"{pasta}/tests/"),
        "java": (f"{pasta}/src/main/java/", f"{pasta}/src/test/java/"),
        "haskell": (f"{pasta}/src/", f"{pasta}/test/"),
    }
    pasta_codigo, pasta_testes = caminhos[lang]

    typer.secho(
        f"Projeto '{pasta}' ({lang}) inicializado com sucesso!\n"
        f"1. Abre '{pasta}/enunciado.txt' e cola o teu enunciado.\n"
        f"2. Coloca os ficheiros de código dentro da pasta '{pasta_codigo}'.\n"
        f"3. Coloca os ficheiros de testes dentro da pasta '{pasta_testes}'.\n"
        f"4. Corre: uv run harness spec generate {pasta}",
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
    lang: str | None = typer.Option(None, help="Linguagem alvo: python, java ou haskell"),
) -> None:
    """Lê o enunciado.txt da pasta e gera o spec/project.yaml automaticamente com IA."""
    if lang is not None and lang not in ("python", "java", "haskell"):
        typer.secho("Linguagem inválida. Usa: python, java ou haskell.", fg=typer.colors.RED)
        raise typer.Exit(1)

    enunciado_path = projeto / "enunciado.txt"
    if not enunciado_path.exists():
        typer.secho(f"Ficheiro de enunciado não encontrado: {enunciado_path}", fg=typer.colors.RED)
        raise typer.Exit(1)

    # Ignora linhas vazias e comentários (#) do template inicial
    linhas_uteis = [
        linha
        for linha in enunciado_path.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.strip().startswith("#")
    ]
    if not linhas_uteis:
        typer.secho(
            f"O ficheiro {enunciado_path} ainda está vazio ou só tem comentários.",
            fg=typer.colors.RED,
        )
        raise typer.Exit(1)

    # Lê a linguagem já configurada pelo `init` (se existir) como fallback
    spec_file = projeto / "spec" / "project.yaml"
    lang_existente = "python"
    if spec_file.exists():
        dados_existentes = yaml.safe_load(spec_file.read_text(encoding="utf-8")) or {}
        if dados_existentes.get("language") in ("python", "java", "haskell"):
            lang_existente = dados_existentes["language"]

    nome_projeto = projeto.resolve().name
    texto_enunciado = "\n".join(linhas_uteis)

    regra_lang = (
        f"Usa obrigatoriamente 'language: {lang}'."
        if lang
        else (
            "Identifica a linguagem pedida no enunciado ('python', 'java' ou 'haskell' em minúsculas). "
            f"Se o enunciado não especificar nenhuma dessas três linguagens, usa '{lang_existente}'."
        )
    )

    sistema = (
        "És um arquiteto de software. Analisa o enunciado fornecido e extrai os objetivos "
        "funcionais (OBJ-01, OBJ-02, ...) e as restrições verificáveis (CON-01, CON-02, ...).\n"
        f"{regra_lang}\n"
        "Responde APENAS com YAML válido (sem blocos ```yaml), seguindo exatamente este esquema:\n"
        f"project: {nome_projeto}\n"
        "language: python | java | haskell\n"
        "objectives:\n"
        "  - id: OBJ-01\n"
        '    text: "Descrição do objetivo"\n'
        "constraints:\n"
        "  - id: CON-01\n"
        '    text: "Descrição da restrição"\n'
        "    check:\n"
        "      type: custom\n"
        '      how: "Verificado por teste automatizado marcado com CON-01"\n'
        "Regras obrigatórias: não inventes campos extra; language tem de ser exatamente "
        "'python', 'java' ou 'haskell'; check.type tem de ser 'custom', 'max_length' ou 'range'; "
        "todos os textos têm de ter pelo menos 5 caracteres."
    )
    prompt = f"Enunciado:\n{texto_enunciado}"

    try:
        typer.echo("A contactar o agente de IA para extrair objetivos e restrições...")
        resposta = ask_ai(sistema, prompt).strip()
        yaml_texto = resposta.removeprefix("```yaml").removeprefix("```").removesuffix("```").strip()

        # Valida o YAML com o Pydantic (spec.py) antes de gravar o ficheiro
        dados = yaml.safe_load(yaml_texto)
        if lang:
            dados["language"] = lang
        spec_validada = Spec.model_validate(dados)

        spec_dir = projeto / "spec"
        spec_dir.mkdir(parents=True, exist_ok=True)
        spec_file.write_text(
            yaml.safe_dump(spec_validada.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

        # Garante a estrutura de pastas/build (ex.: pom.xml + src/main/java para Java)
        ensure_language_scaffold(projeto, spec_validada.language)
        if spec_validada.language != "python":
            for pasta_py in ("code", "tests"):
                p = projeto / pasta_py
                if p.exists() and not any(p.iterdir()):
                    p.rmdir()

        typer.secho(
            f"Especificação gerada e validada em {spec_file} ({spec_validada.language}) — "
            f"{len(spec_validada.objectives)} OBJ, {len(spec_validada.constraints)} CON!",
            fg=typer.colors.GREEN,
        )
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
    """Corre os testes através do adaptador da linguagem e apresenta a matriz de rastreabilidade."""
    spec = _carregar_spec(projeto / "spec" / "project.yaml")
    pacote = collect_evidence(projeto, spec)
    linhas = pacote.matriz

    if not pacote.build_ok:
        typer.secho("\nErro de compilação/build:", fg=typer.colors.RED)
        typer.echo(pacote.logs)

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