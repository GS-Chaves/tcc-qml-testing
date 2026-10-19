# TCC - Testes de interfaces clássico-quânticas em QML

Repositório de desenvolvimento do Trabalho de Conclusão de Curso, destinado a reunir a implementação experimental, os testes, as configurações e os registros dos experimentos, além dos artigos de apoio à pesquisa.

## Tema

**Título provisório:** Avaliação de estratégias de teste para interfaces clássico-quânticas em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa proposta:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?

O título e a pergunta acima foram transcritos do documento de tema fornecido pelo autor (`Tema-do-TCC.txt`). O tema ainda é provisório.

## Estado do projeto

O projeto contém implementações de Basis, Angle e Amplitude em Qiskit, dez mutantes controlados, três controles equivalentes e um procedimento de qualificação em simulação ideal. O ambiente usa Python 3.13 e dependências registradas em `uv.lock`.

O [README dos encoders](src/qml_encoding/encoders/README.md) explica o uso. Os [contratos](docs/encoder-contracts.md) documentam as representações, os defeitos e as condições das evidências. A [avaliação da POC original](docs/encoder-poc-review.md) registra os problemas identificados antes desta implementação.

A qualificação verifica os objetos que serão usados na pesquisa. Estratégias de teste, datasets e protocolo de comparação experimental ainda precisam ser definidos.

## Organização

A redação da monografia é realizada no **Overleaf**. O **GitHub** concentra o desenvolvimento da implementação experimental e a organização dos materiais de apoio à pesquisa.

| Pasta | Finalidade |
| --- | --- |
| `src/` | Código do projeto. |
| `tests/` | Testes e verificações das implementações. |
| `experiments/` | Configurações, execução e registros dos experimentos. |
| `docs/` | [Guia da fundamentação](docs/pesquisa_fundamentacao.md), registro das buscas e documentação do projeto. |
| `docs/articles/` | [Artigos e fichamentos](docs/articles/README.md), com uma pasta por artigo. |
| `docs/pesquisa_fundamentacao.excalidraw.md` | [Mapa editável da fundamentação](docs/pesquisa_fundamentacao.excalidraw.md). |
| `docs/pesquisa_fundamentacao.excalidraw.svg` | [Prévia do mapa](docs/pesquisa_fundamentacao.excalidraw.svg). |

## Fundamentação teórica

Abra esta pasta como um vault no Obsidian com o plugin Excalidraw para editar o mapa e navegar pelas referências clicáveis. O arquivo `.excalidraw.md` preserva o desenho original e os metadados necessários ao plugin. A versão SVG permite visualizar o desenho; use o [índice de artigos](docs/articles/README.md) para acessar PDFs e fichamentos pelo GitHub.

![Mapa da fundamentação teórica](docs/pesquisa_fundamentacao.excalidraw.svg)

## Desenvolvimento

### Com Docker

Tenha Docker e Docker Compose instalados e o motor Docker em execução. No macOS,
abra o Docker Desktop. Python e uv são instalados na imagem; não precisam estar
instalados no computador.

Na raiz do repositório, construa a imagem e execute a qualificação:

```sh
docker compose build
docker compose run --rm app
```

O comando padrão grava `qualification.json`, `qualification.csv` e `manifest.json`
em `experiments/encoder-qualification/docker-run/`. A pasta `experiments/` é
compartilhada com o computador, então os resultados permanecem após a remoção do
container. A qualificação termina ao concluir e propaga seu código de saída.

Cada execução exige uma pasta nova. Para escolher outro nome ou passar opções:

```sh
docker compose run --rm app qualify-encoders \
  --output experiments/encoder-qualification/revisao-pr-01
```

A imagem também inclui as ferramentas de desenvolvimento:

```sh
docker compose run --rm app pytest -v
docker compose run --rm app ruff check .
docker compose run --rm app ruff format --check .
docker compose run --rm app mypy
```

Para experimentar os exemplos do [README dos encoders](src/qml_encoding/encoders/README.md),
abra o interpretador com `docker compose run --rm app python`. Use `exit()` para sair.
Após alterar código, testes ou dependências, execute `docker compose build` novamente.

A imagem usa Python 3.13 e instala as dependências de execução e desenvolvimento
do `uv.lock` com `uv sync --frozen`. O Dockerfile segue a
[integração oficial do uv com Docker](https://docs.astral.sh/uv/guides/integration/docker/).
O histórico Git fica fora da imagem: os campos `git_commit`, `git_branch` e
`git_dirty` dos relatórios serão `null`. A proveniência registra as versões do
ambiente e os hashes dos arquivos Python do pacote; nesse modo, não inclui hashes
dos testes, do `pyproject.toml`, do `uv.lock` ou de `.python-version`.

### Com Python local

Na raiz do repositório:

```sh
uv sync --frozen
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv build
uv run qualify-encoders --output experiments/encoder-qualification/my-run
```

O último comando exige uma pasta nova e produz evidências em JSON e CSV. O manifesto final contém os hashes dos arquivos. O código de saída é 1 quando a qualificação falha. Uma execução anterior não é sobrescrita.

Registrar as decisões metodológicas e técnicas em `docs/`. Novos experimentos devem documentar as dependências e os comandos necessários para reproduzi-los.

Cada execução experimental deverá ser acompanhada de sua configuração, versão do código, ambiente, dados utilizados, sementes aleatórias quando aplicáveis e resultados observados. Resultados esperados e hipóteses devem ser identificados separadamente dos resultados medidos.

## Entregas propostas

- Implementação dos experimentos para avaliar estratégias de teste na interface de codificação de dados.
- Comparação das estratégias de teste com base nas métricas e no protocolo experimental a serem definidos.
- Relatório ou roteiro relacionando os tipos de falha investigados à capacidade de detecção observada para cada estratégia de teste.

Essas entregas orientam o planejamento e ainda dependem da definição e validação da metodologia. Não representam resultados já obtidos.

## Decisões metodológicas pendentes

- Avaliar a representatividade do catálogo sintético e decidir se o recorte inicial de três encoders e até cinco qubits deve ser ampliado.
- Selecionar as estratégias de teste e as métricas de avaliação.
- Definir o protocolo experimental sobre a base já qualificada e decidir sobre integrações com ferramentas de teste.
- Esclarecer se o ruído quântico fará parte dos experimentos e como será distinguido de defeitos na implementação da codificação de dados.

Esses pontos permanecem em aberto. A discussão sobre ruído quântico não altera, por si só, o foco da pergunta de pesquisa nas falhas da interface de codificação.
