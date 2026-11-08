# TCC - Testes de interfaces clássico-quânticas em QML

Este repositório reúne os materiais do TCC: artigos e fichamentos, protocolo experimental, implementações dos encoders, suítes de teste e evidências da campanha concluída em 22/10/2026.

## Tema

**Título provisório:** Avaliação de estratégias de teste para interfaces clássico-quânticas em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa proposta:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?

O título e a pergunta vêm do documento `Tema-do-TCC.txt` e ainda são provisórios.

## Estado do projeto

O projeto contém implementações de Basis, Angle e Amplitude em Qiskit, um catálogo de 17 operadores de mutação sintéticos, três controles equivalentes, as suítes S1/S2/S3 e um executor de campanha em simulação ideal. O ambiente usa Python 3.13 e dependências registradas em `uv.lock`. As [dez melhorias do instrumento experimental](docs/campanha_experimental.md#dez-melhorias-implementadas) estão implementadas e verificadas.

O [README dos encoders](src/qml_encoding/encoders/README.md) explica o uso. Os [contratos](docs/encoder-contracts.md) documentam as representações, os defeitos e as condições das evidências.

Os circuitos seguem a ordem de qubits do TCC e do vetor nativo do Qiskit: em Basis e Angle, a entrada de índice `i` atua em `q(n-1-i)`; em Amplitude, a componente de índice `j` ocupa a amplitude de índice `j`. Por exemplo, Basis `[1, 0]` aplica X em q1 e prepara `|10>`, com vetor `[0, 0, 1, 0]`, diretamente em `Statevector.from_instruction` e em `logical_statevector`.

A qualificação verifica os objetos usados na pesquisa. A comparação usa exemplos fixos (S1), entradas geradas com classes estruturadas e sorteio uniforme (S2) e relações metamórficas (S3). O executor registra planos pareados, orçamento de chamadas, elegibilidade por dimensão e controles. O [guia das suítes](docs/suites-s1-s2-s3.md) descreve suas regras; o [guia da campanha](docs/campanha_experimental.md) explica a coleta e os artefatos. A validação do software e a avaliação experimental das suítes têm registros distintos.

A [campanha de 22/10/2026](results/2026-10-22/README.md) foi concluída com piloto separado e configuração congelada. A grade principal contém 15 estratos: Basis e Angle com 1 a 4 qubits e Amplitude com dimensões 2, 3, 4, 5, 8, 9 e 16. O limite de cinco qubits aceito pela implementação não foi incluído nesta comparação.

| Etapa | Estado registrado em 22/10/2026 |
| --- | --- |
| Validação do software | 702 testes aprovados; análise estática, formatação, verificação de tipos e construção dos pacotes aprovadas. |
| Qualificação complementar | 545/545 casos aprovados; 49 entradas inválidas rejeitadas com a exceção esperada e 15 entradas válidas aceitas com estado correto. |
| Piloto | Cinco sementes, 1.560 tentativas e teto de 12 chamadas por suíte, variante, estrato e semente. |
| Coleta final | 80 sementes distintas do piloto, 24.960 tentativas e 305.327 chamadas; teto de 16 chamadas por suíte, variante, estrato e semente. |
| Controles da coleta final | 7.200 tentativas, nenhum falso positivo ou resultado incompleto; nenhum timeout na coleta final. |

Uma tentativa executa uma suíte contra uma variante em um estrato e uma semente; não equivale a um caso individual nem a uma falha independente. Das 86 combinações de operador de mutação e dimensão, 74 foram elegíveis, 11 foram excluídas por equivalência comprovada e uma por duplicidade comprovada.

S1 e S2 detectaram todos os mutantes elegíveis em todas as configurações e sementes desta coleta. S3 também detectou todos em Basis e Angle, mas apresentou sobreviventes em Amplitude. Em particular, a perda de sinais preserva as relações de escala positiva e permutação usadas por S3, embora viole o contrato do encoder. Esse resultado evidencia uma limitação dessas relações, sem estabelecer superioridade geral de uma estratégia.

Os [resultados e limites da análise](results/2026-10-22/README.md), a [tabela por estrato](results/2026-10-22/report.md) e o [registro de validação](results/2026-10-22/validation.json) estão versionados. O código executado corresponde à revisão `7720991`; a configuração final foi congelada em `59fe797`. As alterações posteriores até esta atualização do README abrangem apenas configurações, documentação e evidências. As contagens acima descrevem aquela execução, não uma nova execução a cada atualização documental.

## Organização

A monografia é escrita no **Overleaf**. O código e os materiais de apoio ficam no **GitHub**.

| Pasta | Finalidade |
| --- | --- |
| `src/` | Código do projeto. |
| `tests/` | Testes e verificações das implementações. |
| `configs/` | Configuração do piloto e configuração final produzida pela calibração. |
| `experiments/` | Saídas locais das execuções, ignoradas pelo Git; as evidências da campanha concluída foram arquivadas em `results/`. |
| `results/` | Evidências versionadas, dados brutos compactados, hashes e análises de campanhas concluídas. |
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

### Nova campanha: piloto, calibração e avaliação final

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
completude e interpretação. Os comandos acima iniciam uma nova coleta. Para
inspecionar a campanha já concluída ou reconstruir seus relatórios sem repetir
os encoders, siga as [instruções de reprodução das evidências arquivadas](results/2026-10-22/README.md#evidências-e-reprodução).
O arquivo `results/2026-10-22/evidence.tar.gz` contém os registros completos do
piloto, da coleta final e da qualificação, além das verificações complementares;
`checksums.json` registra os hashes para conferir sua integridade.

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

## Entregas disponíveis

- Implementações dos três encoders, suítes S1/S2/S3 e testes do instrumento experimental.
- Protocolo operacional, qualificação dos mutantes por dimensão, piloto separado e configuração final congelada com justificativas.
- Comparação de detecção, chamadas e tempo por suíte e estrato, com diferenças pareadas entre S2/S3 e eficácia fixa de S1.
- Relatórios de sobreviventes, controles e limitações, com dados brutos, manifestos e hashes para auditoria e reconstrução da síntese.

## Limites do estudo e continuidade

Os resultados se restringem a uma implementação por encoder, ao catálogo
sintético, à grade de até quatro qubits e à simulação ideal. Não avaliam treino,
acurácia de modelos QML, ruído, hardware quântico ou escalabilidade. O empate de
S1/S2 em 100% caracteriza um efeito de teto neste catálogo e não demonstra
equivalência geral. Repetir o corpus em 80 sementes não amplia a diversidade de
operadores de mutação; a regra de planejamento estimou 89 sementes e atingiu o
teto logístico de 80, sem garantia de precisão estatística.

A campanha separada de mutantes que aceitam entradas proibidas, mencionada no
[protocolo experimental](docs/metodologia_experimental.md), não foi executada.
As 49 verificações de rejeição de entradas inválidas qualificam o encoder de
referência e não substituem essa campanha.

A continuidade do trabalho envolve concluir a discussão acadêmica e a conclusão
da monografia a partir das evidências disponíveis. Ampliação do catálogo, novas
relações metamórficas, a campanha de aceitação indevida ou avaliações com ruído
e hardware constituem extensões a planejar separadamente. Mudanças de protocolo
exigem novo piloto, nova configuração congelada e registros próprios, preservando
os resultados de 22/10/2026.
