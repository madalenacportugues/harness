"""Inicialização automática de novos projetos geridos pela harness."""

import stat
from pathlib import Path
from typing import Literal

SPEC_INICIAL = """project: {nome} 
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
    """Cria a estrutura base de um novo projeto com spec, docs e Git hook."""
    destino.mkdir(parents=True, exist_ok=True)
    nome = destino.name
    (destino / "spec").mkdir(exist_ok=True)
    (destino / "docs").mkdir(exist_ok=True)
    (destino / "src").mkdir(exist_ok=True)
    (destino / "tests").mkdir(exist_ok=True)

    spec_file = destino / "spec" / "project.yaml"
    if not spec_file.exists():
        spec_file.write_text(SPEC_INICIAL.format(nome=nome, linguagem=linguagem), encoding="utf-8")

    git_hooks = destino / ".git" / "hooks"
    if git_hooks.exists():
        hook_file = git_hooks / "post-commit"
        hook_file.write_text(HOOK_POST_COMMIT, encoding="utf-8")
        hook_file.chmod(hook_file.stat().st_mode | stat.S_IXUSR)
