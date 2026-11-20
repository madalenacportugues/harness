# ADR-003: Rastreabilidade de Requisitos via Plugin Pytest e JUnit XML

## Contexto
A harness precisa de verificar automaticamente se todos os objetivos (`OBJ-xx`) e restrições (`CON-xx`) definidos na especificação têm testes associados e se esses testes passam.

## Alternativas Consideradas
- **Convenção de nomes nos testes (ex: `test_OBJ_01_...`):** Frágil, limita a liberdade de nomear os testes e dificulta associar múltiplos requisitos a um mesmo teste.
- **Parser estático de código AST:** Mais complexo de manter e não garante que os testes foram efetivamente executados.

## Decisão
Desenvolver um plugin `pytest` que regista o marcador `@pytest.mark.req("ID")`, injeta o identificador nas propriedades do relatório padrão **JUnit XML** (`--junitxml`) e constrói a matriz de rastreabilidade (`OK`, `FALHA`, `SEM TESTE`) a partir desse relatório.

## Consequências
- **Positivas:** Formato padrão independente da linguagem/framework de testes, integração limpa com `pytest` e bloqueio automático no CI quando algum requisito fica sem cobertura ou falha.
- **Negativas:** Exige que os testes executem com o plugin ativo para emitir a propriedade `req` no XML.