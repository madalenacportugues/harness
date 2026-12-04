# Harness — Práticas e Engenharia de Software
Uma ferramenta de linha de comandos desenvolvida em Python para apoiar o desenvolvimento de projetos, automatizando a validação de requisitos, a recolha de evidências, a rastreabilidade entre especificações e testes e a revisão de código assistida por Inteligência Artificial.


## 1. Objetivos
- Transformar requisitos em especificações estruturadas e verificáveis.
- Garantir rastreabilidade entre objetivos, restrições e testes automatizados.
- Automatizar verificações de qualidade e recolha de evidências.
- Disponibilizar revisão de código assistida por IA, mantendo o controlo humano.
- Suportar projetos desenvolvidos em diferentes linguagens através de adaptadores.
- Manter a documentação sincronizada com a especificação: Garantir que os documentos técnicos do projeto (REQUIREMENTS.md) refletem sempre o estado atual dos requisitos sem necessidade de atualização manual.
- Impor critérios objetivos de aceitação (Quality Gates): Bloquear a aprovação do projeto sempre que existam requisitos sem cobertura de testes (SEM TESTE) ou falhas de execução.


## 2. Linguagens suportadas
A Harness suporta diferentes linguagens através de adaptadores modulares:

   - Python: Utilizado como linguagem principal por omissão (--lang python), com suporte nativo para recolha de evidências via pytest (incluindo mapeamento de requisitos com @pytest.mark.req(...)), análise estática/linting e resolução automática de caminhos através de pyproject.toml.

   - Java: Suportado através do adaptador dedicado (--lang java), permitindo estruturar projetos, executar compilação, correr suítes de testes automatizados (como JUnit) e mapear os resultados para a Matriz de Rastreabilidade.

   - Haskell: Suportado através do adaptador funcional (--lang haskell), permitindo validar a compilação do código, executar testes unitários/propriedades e recolher evidências para verificação dos objetivos e restrições da especificação.

Cada adaptador encapsula os comandos específicos de compilação, execução de testes e extração de métricas da respetiva linguagem, mantendo exatamente o mesmo fluxo de trabalho (init, spec generate, docs sync, check, review, apply/ignore) independentemente da tecnologia escolhida.


## 3. Pré-requisitos e Ferramentas por Linguagem

- **Core da Harness (Python):**
  - **Python:** Versão 3.11 ou superior instalada no sistema (ex.: Python 3.12)[cite: 1, 2].
  - **Gestor de pacotes `uv`:** Necessário para gerir o ambiente virtual, dependências e executar os comandos através de `uv run harness ...`[cite: 1, 2].

- **Adaptador Java (Projetos Java):**
  - **JDK (Java Development Kit):** Versão 17 ou superior (conforme estipulado no `pom.xml`)[cite: 1, 2].
  - **Apache Maven:** Necessário para a gestão de dependências, compilação e execução dos testes automatizados JUnit via Surefire Plugin[cite: 1, 2].

- **Adaptador Haskell (Projetos Haskell):**
  - **GHC (Glasgow Haskell Compiler) & Cabal:** Necessários para a compilação estática, gestão de pacotes e execução da suíte de testes (`Spec.hs`) definida no ficheiro `.cabal`[cite: 1, 2].

- **Configuração da API de IA (IAedu):**
  - Variáveis de ambiente configuradas (no ficheiro `.env` ou no ambiente do sistema) com os três parâmetros de ligação obrigatórios à plataforma IAedu — `url` (endpoint da API), `key` (chave de autenticação) e `channel` (identificador do canal/agente institucional) — necessários para permitir que os comandos `spec generate` e `review` comuniquem com o modelo de IA[cite: 1, 2].

- **Docker (Opcional / Isolamento):**
  - Recomendado caso se pretenda correr a validação num contentor isolado ou testar projetos em linguagens adicionais (como Java ou Haskell) sem necessidade de instalar localmente os respetivos compiladores e runtimes; para projetos Python locais, basta o ambiente `uv`[cite: 1, 2].


## 4. Fluxo de Comandos por Ordem de Execução

1. **Inicializar a estrutura do projeto:**
   `uv run harness init <nome-pasta> [--lang python|java|haskell]`
   Cria a pasta do projeto com as pastas `spec/`, `docs/`, o ficheiro `enunciado.txt` e a estrutura específica da linguagem escolhida *(Nota: Se omitir a flag `--lang`, o projeto é inicializado automaticamente em Python)*:
   - **Python (`--lang python`):** Cria os diretórios `code/`, `tests/` e o ficheiro `pyproject.toml`.
   - **Java (`--lang java`):** Cria os diretórios `src/main/java/`, `src/test/java/` e o ficheiro de build Maven `pom.xml` (configurado com Java 17 e JUnit 5).
   - **Haskell (`--lang haskell`):** Cria os diretórios `src/`, `app/`, `test/`, os módulos iniciais (`src/Lib.hs`, `app/Main.hs`, `test/Spec.hs`) e o ficheiro `<nome-pasta>.cabal`.

2. **Preparar os ficheiros base do projeto:**
   - Colar o texto completo do problema em `<nome-pasta>/enunciado.txt`.
   - **Para Python:**
     - Colocar o código fonte em `<nome-pasta>/code/<modulo>.py`.
     - Colocar os testes em `<nome-pasta>/tests/test_<modulo>.py`.
   - **Para Java:**
     - Colocar as classes de código fonte em `<nome-pasta>/src/main/java/<Classe>.java`.
     - Colocar os testes JUnit em `<nome-pasta>/src/test/java/<Classe>Test.java`.
   - **Para Haskell:**
     - Colocar os módulos e funções da biblioteca em `<nome-pasta>/src/<Modulo>.hs` (e o ponto de entrada em `<nome-pasta>/app/Main.hs`).
     - Colocar os testes unitários e de propriedades em `<nome-pasta>/test/Spec.hs`.

3. **Gerar a especificação a partir do enunciado:**
   `uv run harness spec generate <nome-pasta>`
   Lê o `enunciado.txt` e cria `<nome-pasta>/spec/project.yaml` com os objetivos (`OBJ-xx`) e restrições (`CON-xx`).

4. **Sincronizar a documentação de requisitos:**
   `uv run harness docs sync <nome-pasta>`
   Gera e atualiza o ficheiro `<nome-pasta>/docs/REQUIREMENTS.md` com base na especificação.

5. **Executar a verificação e a Matriz de Rastreabilidade:**
   `uv run harness check <nome-pasta>`
   Corre o build, a análise estática/lint e a suíte de testes da linguagem respetiva, cruzando os resultados com o `project.yaml`. Mostra cada requisito como `OK`, `FALHA` ou `SEM TESTE` e indica se a verificação passou ou falhou:
   - **Python:** Executa o linter e corre `pytest`, recolhendo as marcas `@pytest.mark.req("OBJ-xx")` / `@pytest.mark.req("CON-xx")` e gerando o relatório JUnit XML.
   - **Java:** Executa `mvn test` (compilação Maven e execução JUnit 5 via Surefire), extraindo os relatórios XML de testes gerados em `target/surefire-reports/` para validar os requisitos mapeados.
   - **Haskell:** Executa `cabal build` e `cabal test` para validar a compilação estática e os resultados da suíte de testes definida no `.cabal`, mapeando as evidências para a matriz.

6. **Pedir análise e sugestões de correção à IA (com Níveis de Gravidade):**
   `uv run harness review <nome-pasta>`
   Analisa o código fonte (`.py`, `.java` ou `.hs`), os testes, a especificação e os erros do `check`, devolvendo uma lista numerada de sugestões (`F-01`, `F-02`, ...), classificadas pelo respetivo nível de **gravidade** (`CRITICAL`, `ERROR`, `WARNING`, `INFO`), acompanhadas de explicação e patch em formato diff.

7. **Decidir sobre cada sugestão (Aplicar ou Ignorar):**
   - Para aplicar a correção automaticamente no código/testes (independentemente da linguagem):
     `uv run harness apply F-01 <nome-pasta>`
   - Para ignorar a sugestão sem alterar nenhum ficheiro:
     `uv run harness ignore F-01 <nome-pasta>`

8. **Revalidar o projeto após as alterações:**
   `uv run harness check <nome-pasta>`
   Volta a executar a verificação e a Matriz de Rastreabilidade para confirmar se as correções aplicadas resolveram os problemas. Caso ainda existam erros ou requisitos sem cobertura (`SEM TESTE`), repete-se o ciclo `check` -> `review` -> `apply` até que todos os testes passem e todos os objetivos e restrições surjam a `OK` (Verificação PASSOU).


## 5. Regras obrigatórias de estrutura para correta utilização da Harness
Para que a harness e o pytest recolham, importem e validem o projeto sem erros, é obrigatório cumprir as seguintes regras:

   - Extensão dos ficheiros: Tanto os ficheiros de código fonte (em code/) como os ficheiros de testes (em tests/) têm de terminar em .py.

   -  Prefixo dos ficheiros de teste: Todos os ficheiros dentro de tests/ têm de começar obrigatoriamente por test_ (ex.: test_carrinho.py, test_conta.py) para serem detetados automaticamente pelo pytest.

   - Correspondência exata no import: O nome do módulo importado no topo do ficheiro de testes tem de ser exatamente igual ao nome do ficheiro de código dentro de code/ (sem o .py).

   ?? Etiquetas de rastreabilidade nos testes: Cada função de teste deve incluir os decoradores @pytest.mark.req("OBJ-01") ou @pytest.mark.req("CON-01") correspondentes aos IDs gerados em spec/project.yaml. Um mesmo teste pode acumular várias etiquetas @pytest.mark.req(...).


## 6. Configuração da Chave de IA

Os comandos assistidos por IA (`spec draft` e `review`) utilizam a plataforma IAedu. Antes de os executar, define as seguintes variáveis de ambiente no terminal (sem nunca as guardar no repositório):

```bash
export EDU_API_KEY="https://api.iaedu.pt/agent-chat//api/v1/agent/cmor5objoex9gfp01vm7p95jh/stream"
export EDU_API_URL="sk-usr-nw3vd0krzfnqg2saxvgz3exsgib39dma2up"
export EDU_API_CHANNEL="cmx8yxh4h0aaii901kv6ka6qb"
```

## 7. Sistema de Gravidade dos Erros nas Revisões (`review`)
Quando o comando `harness review` analisa o código, as sugestões e falhas identificadas pelo agente de IA são classificadas de acordo com critérios estritos de severidade:
- **`CRITICAL` (Crítico):** Falhas bloqueantes de segurança, corrupção de dados ou quebras estruturais que impedem a compilação/execução do programa (ex.: erros de sintaxe, erros de tipagem estática em Haskell, falhas de compilação Maven em Java ou exceções fatais em Python).
- **`ERROR` (Erro / Alto):** Requisitos obrigatórios por cumprir, testes automatizados com resultado `FALHA` ou objetivos/restrições totalmente sem cobertura (`SEM TESTE`), bloqueando o sucesso do `check`.
- **`WARNING` (Aviso / Médio):** Inconsistências de implementação, desvios de padrões de qualidade, casos-limite não tratados ou avisos de linting recomendados para melhoria do código.
- **`INFO` (Informação / Baixa):** Sugestões cosméticas, de estilo ou melhorias opcionais de refatoração.


## 8. Regras Obrigatórias de Estrutura para Correta Utilização da Harness
Para que a harness e os adaptadores recolham, compilem e validem o projeto sem erros, é obrigatório cumprir as seguintes regras específicas de cada linguagem:

### Regras para Python (`--lang python`)
- **Extensão e localização dos ficheiros:** Tanto os ficheiros de código fonte (em `code/`) como os ficheiros de testes (em `tests/`) têm de terminar em `.py`.
- **Prefixo dos ficheiros de teste:** Todos os ficheiros dentro de `tests/` têm de começar obrigatoriamente por `test_` (ex.: `test_carrinho.py`, `test_conta.py`) para serem detetados automaticamente pelo `pytest`.
- **Correspondência exata no import:** O nome do módulo importado no topo do ficheiro de testes tem de ser exatamente igual ao nome do ficheiro de código dentro de `code/` (sem o `.py`).
- **Etiquetas de rastreabilidade nos testes:** Cada função de teste deve incluir os decoradores `@pytest.mark.req("OBJ-01")` ou `@pytest.mark.req("CON-01")` correspondentes aos IDs gerados em `spec/project.yaml`. Um mesmo teste pode acumular várias etiquetas `@pytest.mark.req(...)`.

### ☕ Regras para Java (`--lang java`)
- **Estrutura padrão Maven:** O código fonte tem de estar em `src/main/java/` e os testes automatizados em `src/test/java/`, respeitando a declaração de `package` caso exista.
- **Convenção de nomes dos testes:** As classes de teste JUnit 5 têm de terminar em `Test.java` (ex.: `CalculadoraTest.java`) ou começar por `Test` para serem executadas automaticamente pelo `maven-surefire-plugin`.
- **Rastreabilidade nos testes:** Os métodos de teste JUnit (`@Test`) devem associar os identificadores dos requisitos (`OBJ-xx` / `CON-xx`) através das anotações ou convenções suportadas pelo adaptador Java para que o relatório Surefire XML os mapeie na Matriz de Rastreabilidade.

### λ Regras para Haskell (`--lang haskell`)
- **Estrutura de módulos e ficheiros:** Os módulos da biblioteca têm de residir em `src/` (com a primeira letra em maiúscula, ex.: `src/Lib.hs`), o ponto de entrada em `app/Main.hs` e a suíte de testes em `test/Spec.hs`.
- **Exposição de módulos no `.cabal`:** Qualquer novo módulo criado em `src/` tem de ser adicionado à secção `exposed-modules:` do ficheiro `<nome-projeto>.cabal` para poder ser importado pelos testes.
- **Rastreabilidade e execução:** Os casos de teste definidos em `test/Spec.hs` (executados via `cabal test`) devem identificar explicitamente os requisitos (`OBJ-xx` / `CON-xx`) nas suas descrições/propriedades e terminar com código de saída `0` em caso de sucesso.

