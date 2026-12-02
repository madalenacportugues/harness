# ADR-006: Geração de Projetos com Templates Próprios em vez de Copier

## Contexto
A harness precisa de inicializar novos projetos (`harness init`) com uma estrutura padronizada de pastas (`spec/`, `docs/`, `src/`, `tests/`), um ficheiro de especificação base (`spec/project.yaml`) e o Git hook local de revisão para diferentes linguagens (Python, Java e Haskell).

## Alternativas Consideradas
* **Copier / Cookiecutter:** Ferramentas externas poderosas para scaffolding, mas introduzem dependências adicionais, sintaxe própria de configuração (`copier.yml`) e complexidade extra para projetos académicos simples.
* **Cópia direta de pastas estáticas:** Simples, mas exige duplicar ficheiros quase idênticos para cada linguagem e não permite parametrizar facilmente o nome do projeto nem a linguagem alvo.

## Decisão
Implementar um gerador leve e autocontido em Python (`src/harness/scaffold.py`) baseado em strings parametrizadas e `Jinja2` para gerar os ficheiros iniciais da estrutura do projeto e instalar o hook `.git/hooks/post-commit`.

## Consequências
* **Positivas:** Controlo total sobre os ficheiros gerados, zero dependências externas complexas no fluxo de `init` e facilidade de manutenção e teste.
* **Negativas:** Não suporta atualização automática de templates em projetos já existentes (`copier update`), limitação documentada como trabalho futuro.