# ADR-005: Especificação Formal com YAML e Validação em Pydantic

## Contexto
A harness precisa de ler um contrato formal (`spec/project.yaml`) que defina os objetivos funcionais (`OBJ-xx`) e as restrições verificáveis (`CON-xx`) de cada projeto[cite: 1, 34]. É essencial que erros de escrita, campos desconhecidos, identificadores duplicados ou intervalos numéricos invertidos sejam detetados antes da execução de testes ou revisões[cite: 1, 34, 43].

## Alternativas Consideradas
- **JSON sem validação de esquema:** Menos legível para edição manual por humanos e propenso a erros silenciosos quando existem gralhas nos nomes dos campos.
- **Validação manual com dicionários Python:** Código repetitivo, mais difícil de manter e sem garantia automática de tipagem estrita.

## Decisão
Adotar ficheiros **YAML** validados rigorosamente através de modelos **Pydantic** configurados com `extra="forbid"`, validação de padrões nos identificadores (`OBJ-\d{2,}` e `CON-\d{2,}`) e validadores de integridade (`@model_validator`) para garantir IDs únicos e intervalos consistentes[cite: 1, 34, 44].

## Consequências
- **Positivas:** Especificação legível por humanos, rejeição imediata de erros de configuração com mensagens claras ao utilizador e compatibilidade total com `mypy --strict`[cite: 1, 34, 40].
- **Negativas:** Obriga a atualizar os modelos Pydantic sempre que forem criados novos tipos de restrições verificáveis.