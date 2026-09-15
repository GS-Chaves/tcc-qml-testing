---
titulo: "A Taxonomy of Real Faults for Hybrid Quantum-Classical Software Architectures"
doi: "10.1145/3788677"
consultado: 2026-09-12
---

# A Taxonomy of Real Faults for Hybrid Quantum-Classical Software Architectures

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.pdf)

## Referência

Avner Bensoussan; Gunel Jahangirova; Mohammad Reza Mousavi.
A Taxonomy of Real Faults for Hybrid Quantum-Classical Software Architectures.
ACM Transactions on Software Engineering and Methodology, 35(9), artigo 291, 1-30, 2026.

DOI: [10.1145/3788677](https://doi.org/10.1145/3788677)
URL: [Registro da editora](https://dl.acm.org/doi/10.1145/3788677)

**Versão e acesso:** PDF final da editora, CC BY 4.0, pelo Opera/CAPES. Publicação online em 21/08/2026, fascículo de setembro. O rótulo PREPRINT no catálogo CAPES não corresponde ao status final confirmado na ACM.

## Resumo

O trabalho constrói uma taxonomia empírica para arquiteturas híbridas quântico-clássicas. Os autores examinam mais de 5 mil issues, filtram 529 e selecionam 133 falhas do GitHub. Complementam a mineração com 11 entrevistas, que acrescentam 52 relatos, e uma etapa de validação por survey.

A taxonomia final tem sete categorias e 47 subcategorias: parametrização, conceitualização, API, otimização, circuito quântico, medição e GPU. A combinação de fontes revela problemas que não apareciam no GitHub, especialmente os de conceitualização.

## Relação com o TCC

Nossa interpretação: é a principal referência para aproximar nosso modelo de falhas de problemas observados em sistemas híbridos. Parametrização, processamento de dados e integração de APIs oferecem pontos de partida para inspecionar casos concretos antes de propor mutantes de encoding.

**Uso no TCC:** Justificativa, fundamentação teórica, trabalhos relacionados e metodologia.

**Relevância:** Alta. Classe A para interfaces e modelo de falhas. Ajuda a evitar uma avaliação baseada apenas em alterações arbitrárias de portas.

## Limites

As 133 falhas mineradas e os 52 relatos têm origens diferentes e não são todos falhas de encoding. A taxonomia não valida automaticamente nossos exemplos de troca de features, escala ou normalização. O recorte depende das fontes públicas, dos critérios de seleção e dos especialistas; não é uma amostra de prevalência de todos os sistemas híbridos.

## Conceitos relacionados

- [Interfaces, parametrização, otimização e APIs](../../pesquisa_fundamentacao.md#arquitetura-h%C3%ADbrida-e-qml)
- [Modelo de falhas e necessidade de validar exemplos](../../pesquisa_fundamentacao.md#falhas-em-data-encoding)
- [Justificativa empírica para selecionar falhas controladas](../../pesquisa_fundamentacao.md#mutation-testing)

**Palavras-chave:** hybrid quantum-classical software; real faults; taxonomy; API; parametrisation; QML.

## Trechos consultados

Abstract, introdução/RQs, método da seção 4, resultados 5, discussão 6, ameaças 7 e conclusão 8. Retomar Tabelas 3-5, pp. 17-18, e aplicações metodológicas, pp. 25-26.
