# TCC - Testes de interfaces clássico-quânticas em QML

Este repositório reúne os materiais do TCC: artigos e fichamentos, planejamento dos experimentos e espaço para o código, os testes e os resultados.

## Tema

**Título provisório:** Avaliação de estratégias de teste para interfaces clássico-quânticas em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa proposta:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?

O título e a pergunta vêm do documento `Tema-do-TCC.txt` e ainda são provisórios.

## Estado do projeto

O escopo definido em 02/10/2026 prevê três encoders — Basis, Angle com rotações RY e Amplitude —, dados sintéticos e implementação em Python com Qiskit. Os testes observarão o vetor de estado em simulação ideal. O [protocolo experimental](docs/metodologia_experimental.md) descreve o estudo e os parâmetros que ainda dependem do piloto. A implementação e a coleta de resultados estão pendentes.

## Organização

A monografia é escrita no **Overleaf**. O código e os materiais de apoio ficam no **GitHub**.

| Pasta | Finalidade |
| --- | --- |
| `src/` | Código do projeto. |
| `tests/` | Testes e verificações das implementações. |
| `experiments/` | Configurações, execução e registros dos experimentos. |
| `docs/` | [Protocolo experimental](docs/metodologia_experimental.md), [guia da fundamentação](docs/pesquisa_fundamentacao.md), registro das buscas e documentação do projeto. |
| `docs/articles/` | [Artigos e fichamentos](docs/articles/README.md), com uma pasta por artigo. |
| `docs/pesquisa_fundamentacao.excalidraw.md` | [Mapa editável da fundamentação](docs/pesquisa_fundamentacao.excalidraw.md). |
| `docs/pesquisa_fundamentacao.excalidraw.svg` | [Prévia do mapa](docs/pesquisa_fundamentacao.excalidraw.svg). |

## Fundamentação teórica

Os PDFs e fichamentos estão no [índice de artigos](docs/articles/README.md).

Para editar o mapa abaixo, abra esta pasta como um vault no Obsidian com o plugin Excalidraw. O arquivo `.excalidraw.md` guarda o desenho e os metadados do plugin; o SVG permite consultá-lo pelo GitHub.

![Mapa da fundamentação teórica](docs/pesquisa_fundamentacao.excalidraw.svg)

## Desenvolvimento

Registre as decisões metodológicas e técnicas em `docs/`. Ao implementar os experimentos, inclua as dependências e os comandos de execução.

Cada execução deve registrar a configuração, a versão do código, o ambiente, as entradas, as sementes aleatórias usadas e os resultados. Identifique as hipóteses e os resultados esperados para distingui-los do que foi medido.

## Entregas propostas

- Código dos experimentos e das suítes de teste para a interface de codificação de dados.
- Comparação das suítes conforme as métricas e o protocolo, após os ajustes do piloto.
- Relatório ou roteiro que relacione os tipos de falha à detecção observada em cada suíte.

As entregas estão previstas no planejamento e dependem da implementação e da validação do protocolo no piloto.

## Metodologia e próximos passos

O [protocolo de 02/10/2026](docs/metodologia_experimental.md) propõe comparar três suítes: exemplos explícitos, propriedades com geração de entradas e relações metamórficas. A avaliação mede a detecção de defeitos de implementação, sem ruído físico ou amostragem por shots. O protocolo explica essa escolha e a revisão da proposta anterior de incluir ruído.

O piloto deve definir o catálogo de mutantes, a configuração dos geradores, as versões das dependências, as tolerâncias, os orçamentos e o número de repetições. Essas escolhas precisam estar registradas e fixadas antes da avaliação final. O planejamento registra 18/10/2026 como prazo de conclusão do TCC.
