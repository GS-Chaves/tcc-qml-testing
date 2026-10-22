# TCC - Testes de interfaces clássico-quânticas em QML

Este repositório reúne os materiais do TCC: artigos e fichamentos, planejamento dos experimentos e espaço para o código, os testes e os resultados.

## Tema

**Título provisório:** Avaliação de estratégias de teste para interfaces clássico-quânticas em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa proposta:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?

O título e a pergunta vêm do documento `Tema-do-TCC.txt` e ainda são provisórios.

## Estado do projeto

O projeto contém implementações de Basis, Angle e Amplitude em Qiskit, 17 mutantes sintéticos, três controles equivalentes, as suítes S1/S2/S3 e um executor de campanha em simulação ideal. O ambiente usa Python 3.13 e dependências registradas em `uv.lock`.

O [README dos encoders](src/qml_encoding/encoders/README.md) explica o uso. Os [contratos](docs/encoder-contracts.md) documentam as representações, os defeitos e as condições das evidências. A [avaliação da POC original](docs/encoder-poc-review.md) registra os problemas identificados antes desta implementação.

Os circuitos seguem a ordem de qubits do TCC e do vetor nativo do Qiskit: em Basis e Angle, a entrada de índice `i` atua em `q(n-1-i)`; em Amplitude, a componente de índice `j` ocupa a amplitude de índice `j`. Por exemplo, Basis `[1, 0]` aplica X em q1 e prepara `|10>`, com vetor `[0, 0, 1, 0]`, diretamente em `Statevector.from_instruction` e em `logical_statevector`.

A qualificação verifica os objetos usados na pesquisa. A comparação usa exemplos fixos (S1), entradas geradas com classes estruturadas e sorteio uniforme (S2) e relações metamórficas (S3). O executor registra planos pareados, orçamento de chamadas, elegibilidade por dimensão e controles. O [guia das suítes](docs/suites-s1-s2-s3.md) descreve suas regras; o [guia da campanha](docs/campanha_experimental.md) explica a coleta e os artefatos. A validação do mecanismo e uma execução de piloto não substituem a avaliação final do TCC.

A [campanha de 22/10/2026](results/2026-10-22/README.md) foi concluída com piloto separado e configuração congelada: 24.960 tentativas finais, 80 sementes, sem falsos positivos nos controles ou timeout. A análise distingue resultados medidos, interpretações e limites; os dados brutos estão preservados para reconstrução dos relatórios.

## Organização

A monografia é escrita no **Overleaf**. O código e os materiais de apoio ficam no **GitHub**.

| Pasta | Finalidade |
| --- | --- |
| `src/` | Código do projeto. |
| `tests/` | Testes e verificações das implementações. |
| `configs/` | Configuração do piloto e configuração final produzida pela calibração. |
| `experiments/` | Configurações, execução e registros dos experimentos. |
| `results/` | Evidências arquivadas e análises de campanhas concluídas. |
| `docs/` | [Protocolo experimental](docs/metodologia_experimental.md), [guia da fundamentação](docs/pesquisa_fundamentacao.md), registro das buscas e documentação do projeto. |
| `docs/articles/` | [Artigos e fichamentos](docs/articles/README.md), com uma pasta por artigo. |
| `docs/pesquisa_fundamentacao.excalidraw.md` | [Mapa editável da fundamentação](docs/pesquisa_fundamentacao.excalidraw.md). |
| `docs/pesquisa_fundamentacao.excalidraw.svg` | [Prévia do mapa](docs/pesquisa_fundamentacao.excalidraw.svg). |

## Fundamentação teórica

Os PDFs e fichamentos estão no [índice de artigos](docs/articles/README.md).

Para editar o mapa abaixo, abra esta pasta como um vault no Obsidian com o plugin Excalidraw. O arquivo `.excalidraw.md` guarda o desenho e os metadados do plugin; o SVG permite consultá-lo pelo GitHub.

![Mapa da fundamentação teórica](docs/pesquisa_fundamentacao.excalidraw.svg)

## Desenvolvimento

### Com Docker

Tenha Docker e Docker Compose instalados e o motor Docker em execução. No macOS,
abra o Docker Desktop. Python e uv são instalados na imagem; não precisam estar
instalados no computador.

Na raiz do repositório, construa a imagem e execute a qualificação:

```sh
docker compose build --build-arg SOURCE_COMMIT="$(git rev-parse HEAD)"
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
O histórico Git fica fora da imagem. O argumento `SOURCE_COMMIT` informa a revisão
de origem no build, registrada em `source_revision.json`; os hashes das fontes
identificam o conteúdo efetivamente executado. Um commit informado não comprova
que o checkout estava limpo. Os campos de proveniência indisponíveis permanecem
explicitamente ausentes ou nulos no manifesto.

### Campanha: piloto, calibração e avaliação final

O piloto usa cinco sementes, teto de 12 chamadas por suíte e estrato, e timeout
de dez segundos por tentativa, conforme `configs/campaign-pilot.json`. Cada
execução exige uma pasta nova ou vazia. S3 consome duas chamadas por par
aplicável; S1 pode esgotar sua lista antes do teto. Os custos efetivos ficam
registrados, sem duplicar casos fixos para completar o orçamento.

```sh
docker compose run --rm app run-campaign \
  --config configs/campaign-pilot.json --output experiments/campaign/pilot
docker compose run --rm app calibrate-campaign \
  --pilot experiments/campaign/pilot --output configs/campaign-final-local.json
docker compose run --rm app run-campaign \
  --config configs/campaign-final-local.json --pilot experiments/campaign/pilot \
  --output experiments/campaign/final
```

O Compose monta `configs/`, preservando a configuração calibrada fora do container.
A calibração exige um piloto completo e gera a configuração congelada com sementes
diferentes, acompanhada de `campaign-final-local.decision.json`. A configuração
versionada `campaign-final.json` pertence ao piloto arquivado de 22/10; o nome
`-local` evita sobrescrevê-la ao realizar uma nova coleta. A execução final exige
o diretório do piloto, confere seu manifesto, recalcula a decisão de calibração e
verifica a igualdade de fontes e ambiente. Revise a decisão e suas justificativas
antes da coleta. Mudanças no protocolo exigem novo piloto e nova configuração,
preservando a execução anterior; os resultados finais não orientam esses ajustes.

Os artefatos incluem configuração, manifesto, elegibilidade, planos, resultados
por chamada e tentativa, além dos relatórios derivados. Consulte
[campanha experimental](docs/campanha_experimental.md) para os critérios de
completude e interpretação. Os comandos descrevem o fluxo reproduzível; a
existência deles não comprova que uma execução foi concluída ou validada.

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

O último comando exige uma pasta nova e produz evidências em JSON e CSV. O manifesto final contém os hashes dos arquivos. O código de saída é 1 quando a qualificação falha. Uma execução anterior não é sobrescrita. Para a campanha local, use `uv run run-campaign` e `uv run calibrate-campaign` com os mesmos argumentos do exemplo Docker.

Registrar as decisões metodológicas e técnicas em `docs/`. Novos experimentos devem documentar as dependências e os comandos necessários para reproduzi-los.

Cada execução deve registrar a configuração, a versão do código, o ambiente, as entradas, as sementes aleatórias usadas e os resultados. Identifique as hipóteses e os resultados esperados para distingui-los do que foi medido.

## Entregas propostas

- Código dos experimentos e das suítes de teste para a interface de codificação de dados.
- Comparação das suítes conforme as métricas e o protocolo, após os ajustes do piloto.
- Relatório ou roteiro que relacione os tipos de falha à detecção observada em cada suíte.

O código implementa o mecanismo das entregas; as conclusões comparativas dependem da validação do protocolo, do piloto e da coleta final registrada.

## Metodologia e próximos passos

- Avaliar a representatividade do catálogo sintético e decidir se o recorte inicial de três encoders e até cinco qubits deve ser ampliado.
- Validar os controles, a completude dos dados e os limites de orçamento e timeout no piloto.
- Congelar a configuração final, mantendo sementes distintas do piloto e justificativas para os parâmetros.
- Analisar detecção e custo por encoder, dimensão e família, com comparação pareada entre S2/S3 e eficácia fixa de S1.
- Delimitar as conclusões à simulação ideal e ao catálogo sintético; ruído e hardware exigem outro protocolo.

O piloto deve apoiar a revisão do catálogo, dos geradores, das tolerâncias, do orçamento e das repetições. Essas escolhas precisam estar registradas e fixadas antes da avaliação final, preservando as evidências de qualquer alteração.
