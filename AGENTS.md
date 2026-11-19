# Harness de Engenharia de Software
Projeto académico (grupo de 2). Harness em Python que transforma um enunciado numa
spec
formal (`OBJ-xx` / `CON-xx`), recolhe evidência por commit e pede à IA sugestões
de
patch.
## Comandos Principais
- Testes: `uv run pytest`
- Lint e formatação: `uv run ruff check --fix && uv run ruff format`
- Verificação de tipos: `uv run mypy src`
- Verificar projeto demo: `uv run harness check examples/gestor-notas`
## Regras Obrigatórias
- Tipagem estrita em todas as funções (`mypy --strict`) e docstrings nas funções
públicas.
- Seguir Conventional Commits: `feat(spec): ...`, `fix(cli): ...`, `docs(adr):
...`.
- Modo híbrido: a IA sugere patches, mas NUNCA altera ficheiros sozinha.
- Explicar sempre em português claro o propósito de cada alteração.