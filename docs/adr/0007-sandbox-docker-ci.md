# ADR-007: Contentor Docker e CI como Ponto de Controlo; Hook Local Não Bloqueante

## Contexto
O enunciado exige um ambiente de execução reproduzível e isolado, bem como integração contínua (CI) que impeça a integração de código defeituoso. Simultaneamente, o fluxo local de trabalho com revisão assistida por IA não deve interromper o programador durante commits intermédios.

## Alternativas Consideradas
* **Git hooks locais bloqueantes (`pre-commit` rígido):** Impedem o commit se qualquer teste falhar ou se a API de IA estiver indisponível. Rejeitada porque frustra o desenvolvimento incremental (WIP) e pode ser contornada localmente com `git commit --no-verify`.
* **Máquina Virtual (VM) completa:** Garante isolamento forte, mas é pesada, lenta a arrancar e difícil de distribuir e reproduzir no GitHub Actions.

## Decisão
Adotar uma arquitetura de controlo em duas camadas:
1. **Ambiente local ágil:** Hook `post-commit` não bloqueante que recolhe evidências e solicita sugestões de patch ao agente sem travar o commit.
2. **Barreira objetiva remota e isolada:** Contentor `Docker` leve (`python:3.12-slim` + `uv sync --frozen`) para reprodutibilidade local/remota e pipeline no **GitHub Actions** (`.github/workflows/ci.yml`) que bloqueia qualquer *push* ou *Pull Request* que falhe `ruff`, `mypy`, `pytest` ou `harness check`.

## Consequências
* **Positivas:** Ambiente idêntico em qualquer máquina, desenvolvimento local fluido sem bloqueios por falhas de rede da API e garantia determinística de qualidade antes da integração.
* **Negativas:** Exige aguardar pela execução da pipeline no GitHub Actions para validação formal antes do *merge*.