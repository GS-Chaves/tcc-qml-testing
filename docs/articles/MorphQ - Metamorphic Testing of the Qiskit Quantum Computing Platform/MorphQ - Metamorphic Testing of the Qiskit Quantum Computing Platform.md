---
titulo: "MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform"
doi: "10.1109/ICSE48619.2023.00202"
consultado: 2026-09-12
---

# MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.pdf)

## Referência

Matteo Paltenghi; Michael Pradel.
MorphQ: Metamorphic Testing of the Qiskit Quantum Computing Platform.
2023 IEEE/ACM 45th International Conference on Software Engineering (ICSE), 2023. Cópia dos autores: 12 páginas.

DOI: [10.1109/ICSE48619.2023.00202](https://doi.org/10.1109/ICSE48619.2023.00202)
URL: [Registro da editora](https://ieeexplore.ieee.org/document/10172716)

**Versão e acesso:** Registro conferido na IEEE. O PDF não foi liberado na sessão institucional; foi baixada a cópia disponibilizada pelo laboratório dos autores: https://software-lab.org/publications/icse2023_MorphQ.pdf . A paginação local é 1-12.

## Resumo

MorphQ testa a plataforma Qiskit combinando geração de programas válidos com dez transformações metamórficas. Ele executa pares de programas e verifica relações esperadas entre os comportamentos, incluindo diferenças de crash e de distribuições. As transformações têm precondições e podem alterar circuitos ou configurações de execução.

A avaliação quantitativa executou 8.360 pares em 48 horas. Na investigação de alertas de um período mais amplo, os autores relataram 13 bugs de crash, nove confirmados pelos desenvolvedores até a publicação. Portanto, contagem de alertas e contagem de bugs únicos são resultados diferentes.

## Relação com o TCC

Nossa interpretação: fundamenta metamorphic testing como forma de testar sem conhecer previamente cada saída exata. Ajuda a pensar em relações entre execuções e na validação das precondições. A relação entre x e c*x para Amplitude no mapa é uma proposta nossa, não uma relação de encoding avaliada por MorphQ.

**Uso no TCC:** Fundamentação teórica, trabalhos relacionados, metodologia e discussão.

**Relevância:** Alta. Classe B para fundamentar a estratégia e A como referência metodológica. Sua transferência para data encoding requer relações próprias.

## Limites

O alvo é a plataforma Qiskit, não os encoders de uma aplicação QML. Os dez pares com diferenças de distribuição inspecionados pelos autores eram efeitos da aleatoriedade. O trabalho não demonstra detecção geral de erros semânticos silenciosos em encoding; alerta estatístico precisa de investigação.

## Conceitos relacionados

- [Metamorphic testing e geração de testes](../../pesquisa_fundamentacao.md#estrat%C3%A9gias-de-teste)
- [Test oracle problem, transpilation e variabilidade amostral](../../pesquisa_fundamentacao.md#teste-de-software-e-teste-qu%C3%A2ntico)

**Palavras-chave:** metamorphic testing; Qiskit; program generation; oracle problem; false positives.

## Trechos consultados

Abstract, introdução, método da seção III, RQs e resultados da seção V, ameaças e conclusão. Retomar comparador estatístico na p. 6 e falsos positivos na p. 8 da cópia local.
