# TCC - Testes de interfaces clássico-quânticas em QML

Repositório de desenvolvimento do Trabalho de Conclusão de Curso, destinado a reunir a implementação experimental, os testes, as configurações e os registros dos experimentos, além dos artigos de apoio à pesquisa.

## Tema

**Título provisório:** Avaliação de estratégias de teste para interfaces clássico-quânticas em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa proposta:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?

O título e a pergunta acima foram transcritos do documento de tema fornecido pelo autor (`Tema-do-TCC.txt`). O tema ainda é provisório.

## Estado do projeto

Estrutura inicial para organizar o desenvolvimento. Linguagem, bibliotecas, estratégias de teste, conjuntos de dados e protocolo experimental ainda precisam ser definidos. Não há implementação ou resultados experimentais neste estágio.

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

Registrar as decisões metodológicas e técnicas em `docs/`. Ao implementar os primeiros experimentos, documentar as dependências e os comandos necessários para reproduzi-los.

Cada execução experimental deverá ser acompanhada de sua configuração, versão do código, ambiente, dados utilizados, sementes aleatórias quando aplicáveis e resultados observados. Resultados esperados e hipóteses devem ser identificados separadamente dos resultados medidos.

## Entregas propostas

- Implementação dos experimentos para avaliar estratégias de teste na interface de codificação de dados.
- Comparação das estratégias de teste com base nas métricas e no protocolo experimental a serem definidos.
- Relatório ou roteiro relacionando os tipos de falha investigados à capacidade de detecção observada para cada estratégia de teste.

Essas entregas orientam o planejamento e ainda dependem da definição e validação da metodologia. Não representam resultados já obtidos.

## Decisões metodológicas pendentes

- Delimitar as técnicas de codificação e as falhas que serão investigadas.
- Selecionar as estratégias de teste e as métricas de avaliação.
- Definir o ambiente de desenvolvimento e o protocolo experimental.
- Esclarecer se o ruído quântico fará parte dos experimentos e como será distinguido de defeitos na implementação da codificação de dados.

Esses pontos permanecem em aberto. A discussão sobre ruído quântico não altera, por si só, o foco da pergunta de pesquisa nas falhas da interface de codificação.
