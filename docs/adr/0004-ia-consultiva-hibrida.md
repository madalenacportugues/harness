# ADR-004: Agente de IA em Modo Consultivo (Híbrido)
## Contexto
Modelos de linguagem são não determinísticos e podem introduzir regressões subtis
ou
contornar restrições alterando testes em vez de corrigir o código.
## Alternativas Consideradas
- **Correção automática (autofix):** O agente aplica alterações diretamente nos
ficheiros.
Rejeitada por perda de controlo humano e dificuldade em auditar decisões.
## Decisão
O agente de IA (API edu) recebe apenas o `git diff`, a especificação
(`spec/project.yaml`) e as
evidências objetivas, devolvendo sugestões estruturadas sob a forma de patches. O
programador decide explicitamente quais aplicar (`harness apply`) ou rejeitar
(`harness
ignore`).
## Consequências
- **Positivas:** Rastreabilidade total, aprendizagem ativa da equipa e segurança
contra
alterações indevidas.
- **Negativas:** Exige um passo manual de revisão antes de integrar código,
equilibrado
pelo bloqueio objetivo na CI.