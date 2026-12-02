# Harness — Engenharia de Software Orientada por Especificações

Ferramenta de linha de comandos (CLI) para inicializar projetos, validar especificações formais em YAML, sincronizar documentação, executar verificações de rastreabilidade e realizar revisões assistidas por IA com aplicação controlada de *patches*.

---

## Pré-requisitos e Instalação

* **Python 3.12+**
* **[uv](https://docs.astral.sh/uv/)** (gestor de ambientes e dependências)
* **Git** (necessário para recolha de *diffs* e aplicação de sugestões)

Para instalar as dependências do projeto localmente:

```bash
uv sync
```

## Configuração da Chave de IA

Os comandos assistidos por IA (`spec draft` e `review`) utilizam a plataforma IAedu. Antes de os executar, define as seguintes variáveis de ambiente no terminal (sem nunca as guardar no repositório):

```bash
export EDU_API_KEY="key-edu"
export EDU_API_URL="endpoint-edu"
export EDU_API_CHANNEL="channel-edu"
```