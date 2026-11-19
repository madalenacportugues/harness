# ADR-001: Implementação da Harness em Python
## Contexto
A harness precisa de orquestrar ferramentas externas, validar ficheiros de
especificação,
analisar resultados de testes e comunicar com a API edu. A equipa tem pouca
experiência prévia em programação, pelo que a legibilidade e a curva de
aprendizagem são
fatores críticos.
## Alternativas Consideradas
- **Haskell:** Sistema de tipos muito expressivo, mas curva de aprendizagem
elevada e
tempos de compilação longos para uma ferramenta de orquestração.
- **Go / Rust:** Excelente desempenho, mas maior verbosidade para manipulação
rápida de
YAML, XML e templates.
## Decisão
Implementar a harness em **Python 3.12+**, utilizando **Pydantic** para validação
de
esquemas e **Typer** para a interface de linha de comandos.
## Consequências
- **Positivas:** Desenvolvimento rápido, chamadas HTTP com a biblioteca padrão e
ferramentas maduras
(`pytest`, `ruff`, `mypy`).
- **Negativas:** Tipagem dinâmica por omissão, mitigada pela ativação obrigatória
de `mypy`
em modo `strict`.