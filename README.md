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

## 2. Arquitetura


## 3. Linguagens suportadas
A Harness suporta diferentes linguagens através de adaptadores modulares:

   - Python: Utilizado como linguagem principal por omissão (--lang python), com suporte nativo para recolha de evidências via pytest (incluindo mapeamento de requisitos com @pytest.mark.req(...)), análise estática/linting e resolução automática de caminhos através de pyproject.toml.

   - Java: Suportado através do adaptador dedicado (--lang java), permitindo estruturar projetos, executar compilação, correr suítes de testes automatizados (como JUnit) e mapear os resultados para a Matriz de Rastreabilidade.

   - Haskell: Suportado através do adaptador funcional (--lang haskell), permitindo validar a compilação do código, executar testes unitários/propriedades e recolher evidências para verificação dos objetivos e restrições da especificação.

Cada adaptador encapsula os comandos específicos de compilação, execução de testes e extração de métricas da respetiva linguagem, mantendo exatamente o mesmo fluxo de trabalho (init, spec generate, docs sync, check, review, apply/ignore) independentemente da tecnologia escolhida.

## 4. Pré-requisitos
- Python: Versão 3.11 ou superior instalada no sistema (ex.: Python 3.12).

- Gestor de pacotes uv: Necessário para gerir o ambiente virtual e executar os comandos através de uv run harness ....

- Configuração da API de IA (IAedu): Variáveis de ambiente configuradas (no ficheiro .env ou no ambiente do sistema) com os três parâmetros de ligação à plataforma IAedu — url (endpoint da API), key (chave de autenticação) e channel (identificador do canal/agente institucional) — necessários para permitir que os comandos spec generate e review comuniquem com o modelo de IA.

- Docker (Opcional / Isolamento): Recomendado caso se pretenda correr a validação num contentor isolado ou testar projetos em linguagens adicionais (como Java ou Haskell) sem instalar compiladores localmente; para projetos Python locais, basta o ambiente uv.

## 5. Fluxo de comandos por ordem de execução
1. Inicializar a estrutura do projeto: 
    **uv run harness init <nome-pasta> [--lang python|java|haskell]** : Cria a pasta do projeto com os diretórios code/, tests/, spec/, docs/, o ficheiro enunciado.txt e o pyproject.toml. (Nota: Se omitir a flag --lang, o projeto é inicializado automaticamente em Python.)

2. Preparar os ficheiros base do projeto:
    - Colar o texto do problema em <nome-pasta>/enunciado.txt.
    - Colocar o código fonte em <nome-pasta>/code/<modulo>.py.
    - Colocar os testes em <nome-pasta>/tests/test_<modulo>.py

3. Gerar a especificação a partir do enunciado:
    **uv run harness spec generate <nome-pasta>** : Lê o enunciado.txt e cria <nome-pasta>/spec/project.yaml com os objetivos (OBJ-xx) e restrições (CON-xx)

4. Sincronizar a documentação de requisitos:
    **uv run harness docs sync <nome-pasta>** : Gera e atualiza o ficheiro <nome-pasta>/docs/REQUIREMENTS.md com base na especificação.

5. Executar a verificação e a Matriz de Rastreabilidade:
    **uv run harness check <nome-pasta>** : Corre o build, o lint e o pytest, cruzando os resultados com o project.yaml. Mostra cada requisito como OK, FALHA ou SEM TESTE e indica se a verificação passou ou falhou.

6. Pedir análise e sugestões de correção à IA:
    **uv run harness review <nome-pasta>** : Analisa o código, os testes, a especificação e os erros do check, devolvendo uma lista numerada de sugestões (F-01, F-02, ...) com explicação e patch em formato diff.

7. Decidir sobre cada sugestão (Aplicar ou Ignorar):
    - Para aplicar a correção automaticamente no código/testes:
        **uv run harness apply F-01 <nome-pasta>** 
    - Para ignorar a sugestão sem alterar nenhum ficheiro:
        **uv run harness ignore F-01 <nome-pasta>**

8. Revalidar o projeto após as alterações:
    **uv run harness check <nome-pasta>** : Volta a executar a verificação e a Matriz de Rastreabilidade para confirmar se as correções aplicadas resolveram os problemas. Caso ainda existam erros ou requisitos sem cobertura (SEM TESTE), repete-se o ciclo check -> review -> apply até que todos os testes passem e todos os objetivos e restrições surjam a OK (Verificação PASSOU).


## 6. Regras obrigatórias de estrutura para correta utilização da Harness
Para que a harness e o pytest recolham, importem e validem o projeto sem erros, é obrigatório cumprir as seguintes regras:

   - Extensão dos ficheiros: Tanto os ficheiros de código fonte (em code/) como os ficheiros de testes (em tests/) têm de terminar em .py.

   -  Prefixo dos ficheiros de teste: Todos os ficheiros dentro de tests/ têm de começar obrigatoriamente por test_ (ex.: test_carrinho.py, test_conta.py) para serem detetados automaticamente pelo pytest.

   - Correspondência exata no import: O nome do módulo importado no topo do ficheiro de testes tem de ser exatamente igual ao nome do ficheiro de código dentro de code/ (sem o .py).

   ?? Etiquetas de rastreabilidade nos testes: Cada função de teste deve incluir os decoradores @pytest.mark.req("OBJ-01") ou @pytest.mark.req("CON-01") correspondentes aos IDs gerados em spec/project.yaml. Um mesmo teste pode acumular várias etiquetas @pytest.mark.req(...).

## Configuração da Chave de IA

Os comandos assistidos por IA (`spec draft` e `review`) utilizam a plataforma IAedu. Antes de os executar, define as seguintes variáveis de ambiente no terminal (sem nunca as guardar no repositório):

```bash
export EDU_API_KEY="key-edu"
export EDU_API_URL="endpoint-edu"
export EDU_API_CHANNEL="channel-edu"
```

FALTA A GRAVIDADE DOS ERROS
falta especificar para as diferentes linguagens
falta ler tudo