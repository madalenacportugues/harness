# ADR-002: Adaptadores Multi-Linguagem com Formato Comum JUnit XML

## Contexto
O enunciado exige que a harness suporte projetos em múltiplas linguagens de programação (Python, Java e Haskell), automatizando a compilação, análise estática e execução de testes sem duplicar a lógica de verificação de requisitos e geração de matrizes de rastreabilidade.

## Alternativas Consideradas
* **Um verificador separado por linguagem:** Cada linguagem teria a sua própria lógica de leitura de resultados e construção da matriz de rastreabilidade. Rejeitada por gerar código duplicado e dificultar a manutenção ou adição de novas linguagens.
* **Parse direto da saída de texto (stdout) dos runners:** Fragilidade elevada, pois pequenas alterações nas mensagens do `pytest`, `mvn test` ou `cabal test` quebram a extração de resultados.

## Decisão
Adotar o padrão **Adapter** (`LanguageAdapter` via `typing.Protocol` em `src/harness/adapters/base.py`), onde cada linguagem (`PythonAdapter`, `JavaAdapter` com Maven Surefire e `HaskellAdapter` com Cabal) encapsula os seus comandos nativos de build/lint/testes e converte os resultados para um contrato único (`EvidenciaTecnica`) apoiado em relatórios **JUnit XML**[cite: 40, 41, 42, 43].

## Consequências
* **Positivas:** O núcleo da harness (`checks.py` e `evidence.py`) mantém-se agnóstico à linguagem alvo e adicionar uma quarta linguagem exige apenas implementar um novo adaptador que emita JUnit XML[cite: 5, 40, 45].
* **Negativas:** Nos ecossistemas Java e Haskell, o mapeamento fino de casos de teste individuais para IDs de requisitos (`OBJ-xx` / `CON-xx`) depende de convenções na geração do XML pelo runner, ao contrário do Python onde existe um plugin nativo (`pytest11`)[cite: 11, 42, 43].