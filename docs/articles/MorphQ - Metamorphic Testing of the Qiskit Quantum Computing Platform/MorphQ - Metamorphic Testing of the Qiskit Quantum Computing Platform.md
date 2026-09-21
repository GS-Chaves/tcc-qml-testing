---
titulo: "MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform"
doi: "10.1109/ICSE48619.2023.00202"
consultado: 2026-09-12
---

# MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.pdf)

## Referência

Matteo Paltenghi; Michael Pradel.
MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform.
2023 IEEE/ACM 45th International Conference on Software Engineering (ICSE), 2023. Cópia dos autores: 12 páginas.

DOI: [10.1109/ICSE48619.2023.00202](https://doi.org/10.1109/ICSE48619.2023.00202)
URL: [Registro da editora](https://ieeexplore.ieee.org/document/10172716)

**Versão:** [Cópia disponibilizada pelo laboratório dos autores](https://software-lab.org/publications/icse2023_MorphQ.pdf), com paginação de 1 a 12. O registro editorial está disponível na IEEE.

## Resumo

MorphQ testa a plataforma Qiskit combinando geração de programas válidos com dez transformações metamórficas. Ele executa pares de programas e verifica relações esperadas entre os comportamentos, incluindo diferenças de crash e de distribuições. As transformações têm precondições e podem alterar circuitos ou configurações de execução.

A avaliação quantitativa executou 8.360 pares em 48 horas. Na investigação de alertas de um período mais amplo, os autores relataram 13 bugs de crash, nove confirmados pelos desenvolvedores até a publicação. Portanto, contagem de alertas e contagem de bugs únicos são resultados diferentes.

## Relação com o TCC

MorphQ exemplifica o uso de relações entre execuções quando não se conhece uma saída exata para cada entrada. No teste de encoders, essas relações dependem da codificação e de suas precondições. A relação entre x e c*x para Amplitude, apresentada no mapa, é uma hipótese de teste do TCC e não foi avaliada por MorphQ.

**Uso no TCC:** Fundamentação teórica, trabalhos relacionados, metodologia e discussão.

**Relevância:** Apresenta uma aplicação concreta de testes metamórficos em Qiskit, útil para pensar em relações entre execuções quando não há uma saída exata conhecida para cada entrada.

## Conceitos relacionados

- [Metamorphic testing e geração de testes](../../pesquisa_fundamentacao.md#estrat%C3%A9gias-de-teste)
- [Test oracle problem, transpilation e variabilidade amostral](../../pesquisa_fundamentacao.md#teste-de-software-e-teste-qu%C3%A2ntico)

**Palavras-chave:** metamorphic testing; Qiskit; program generation; oracle problem; false positives.

## Trechos consultados

Abstract, introdução, método da seção III, RQs e resultados da seção V, ameaças e conclusão. Detalhes: comparador estatístico na p. 6 e falsos positivos na p. 8 da cópia local.
