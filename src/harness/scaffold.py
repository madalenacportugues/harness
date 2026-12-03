"""Inicialização automática de novos projetos e geração de spec via IA."""

import json
import os
import stat
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

ENUNCIADO_TEMPLATE = """# Apaga estas linhas de exemplo e cola aqui o enunciado completo do teu projeto.
# Depois de gravares este ficheiro, corre no terminal:
#   uv run harness spec generate .
"""

SPEC_INICIAL_FALLBACK = """project: {nome}
language: {linguagem}
objectives:
  - id: OBJ-01
    text: Implementar a funcionalidade principal de {nome}
constraints:
  - id: CON-01
    text: Garantir tratamento adequado de entradas inválidas
    check:
      type: custom
      how: Verificado por teste automatizado marcado com CON-01
"""

HOOK_POST_COMMIT = """#!/usr/bin/env bash
# Hook local não bloqueante: recolhe evidência e pede sugestões ao agente
if command -v harness >/dev/null 2>&1; then 
    harness review --last-commit || true
fi
"""


def init_project(destino: Path, linguagem: Literal["python", "java", "haskell"]) -> None:
    """Cria a estrutura base do projeto e prepara o ficheiro enunciado.txt."""
    destino.mkdir(parents=True, exist_ok=True)
    nome = destino.name

    (destino / "spec").mkdir(exist_ok=True)
    (destino / "docs").mkdir(exist_ok=True)
    (destino / "src").mkdir(exist_ok=True)
    (destino / "tests").mkdir(exist_ok=True)

    enunciado_file = destino / "enunciado.txt"
    if not enunciado_file.exists():
        enunciado_file.write_text(ENUNCIADO_TEMPLATE, encoding="utf-8")

    spec_file = destino / "spec" / "project.yaml"
    if not spec_file.exists():
        spec_file.write_text(
            SPEC_INICIAL_FALLBACK.format(nome=nome, linguagem=linguagem),
            encoding="utf-8",
        )

    git_hooks = destino / ".git" / "hooks"
    if git_hooks.exists():
        hook_file = git_hooks / "post-commit"
        hook_file.write_text(HOOK_POST_COMMIT, encoding="utf-8")
        hook_file.chmod(hook_file.stat().st_mode | stat.S_IXUSR)


def gerar_spec_do_enunciado(projeto_dir: Path, linguagem: str = "python") -> Path:
    """Lê o enunciado.txt da pasta do projeto e gera o spec/project.yaml via IA."""
    enunciado_file = projeto_dir / "enunciado.txt"
    if not enunciado_file.exists():
        raise FileNotFoundError(f"Ficheiro não encontrado: {enunciado_file}")

    texto_enunciado = enunciado_file.read_text(encoding="utf-8").strip()
    linhas_uteis = [
        linha for linha in texto_enunciado.splitlines() if not linha.strip().startswith("#")
    ]
    if not linhas_uteis:
        raise ValueError(
            "O ficheiro enunciado.txt ainda está vazio ou só tem comentários. "
            "Cola lá o enunciado primeiro!"
        )

    nome_projeto = projeto_dir.resolve().name
    api_url = os.environ.get("EDU_API_URL")
    api_key = os.environ.get("EDU_API_KEY")
    api_channel = os.environ.get("EDU_API_CHANNEL")

    if not api_url or not api_key:
        raise RuntimeError(
            "Variáveis EDU_API_URL e EDU_API_KEY não estão definidas no ambiente."
        )

    prompt = f"""Analisa o seguinte enunciado de um projeto de software e extrai dele:
1. Os objetivos funcionais (com IDs OBJ-01, OBJ-02, etc.).
2. As restrições técnicas ou limites (com IDs CON-01, CON-02, etc.).

Linguagem do projeto: {linguagem}
Nome do projeto: {nome_projeto}

Devolve a resposta estritamente em formato YAML válido, sem blocos de código markdown adicionais, seguindo exatamente esta estrutura:

project: {nome_projeto}
language: {linguagem}
objectives:
  - id: OBJ-01
    text: "..."
constraints:
  - id: CON-01
    text: "..."
    check:
      type: custom
      how: "..."

Enunciado:
{chr(10).join(linhas_uteis)}
"""

    payload = {
        "channel": api_channel,
        "message": prompt,
    }

    req = urllib.request.Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        raw_body = response.read().decode("utf-8")
        # Trata tanto resposta JSON simples como stream SSE (data: {...})
        conteudo = ""
        for linha in raw_body.splitlines():
            if linha.startswith("data:"):
                try:
                    evento = json.loads(linha[5:].strip())
                    conteudo += evento.get("content") or evento.get("text") or ""
                except json.JSONDecodeError:
                    continue
        if not conteudo:
            data = json.loads(raw_body)
            conteudo = data.get("response") or data.get("message") or data.get("content") or ""

    yaml_limpo = conteudo.replace("```yaml", "").replace("```", "").strip()
    if "project:" not in yaml_limpo:
        raise RuntimeError(f"A IA não devolveu um YAML válido:\n{conteudo}")

    spec_dir = projeto_dir / "spec"
    spec_dir.mkdir(parents=True, exist_ok=True)
    spec_file = spec_dir / "project.yaml"
    spec_file.write_text(yaml_limpo + "\n", encoding="utf-8")
    return spec_file