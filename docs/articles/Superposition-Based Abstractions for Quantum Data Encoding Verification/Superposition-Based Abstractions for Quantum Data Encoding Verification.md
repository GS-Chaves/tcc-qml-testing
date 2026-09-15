---
titulo: "Superposition-Based Abstractions for Quantum Data Encoding Verification"
doi: "10.1049/qtc2.70002"
consultado: 2026-09-12
---

# Superposition-Based Abstractions for Quantum Data Encoding Verification

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.pdf)

## Referência

Arun Govindankutty; Sudarshan K. Srinivasan.
Superposition-Based Abstractions for Quantum Data Encoding Verification.
IET Quantum Communication, 6(1), e70002, 1-11, 2025.

DOI: [10.1049/qtc2.70002](https://doi.org/10.1049/qtc2.70002)
URL: [Registro da editora](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/qtc2.70002)

**Versão e acesso:** PDF da editora em acesso aberto, CC BY 4.0, baixado pelo Opera/CAPES. Publicação online em 26/04/2025.

## Resumo

O artigo verifica formalmente uma família específica de circuitos de encoding baseada no esquema de Cortese e Braje. Usa abstrações de superposição e portas para traduzir o circuito Qiskit para vetores de bits e verificar três propriedades com o solver SMT Z3. Os autores apresentam um argumento de correção que relaciona essas propriedades à especificação do esquema.

Os experimentos variam o tamanho do circuito e introduzem falhas em portas Hadamard e conexões de controlled-swap. Nos casos avaliados, o método distingue circuitos corretos dos alterados e produz contraexemplos. O maior circuito abstrato considerado tem 8.191 qubits de entrada; esse resultado não corresponde a simular seu vetor de estado completo.

## Relação com o TCC

Nossa interpretação: é a referência mais próxima do objeto do TCC, pois trata diretamente da correção de encoding. Mostra como explicitar a semântica esperada e relacionar propriedades a erros concretos. Também impede afirmar genericamente que não existem trabalhos sobre verificação de encoding.

**Uso no TCC:** Justificativa, fundamentação teórica, trabalhos relacionados e metodologia.

**Relevância:** Alta. Classe A pela proximidade com a correção de data encoding. O recorte técnico estreito deve acompanhar qualquer uso de seus resultados.

## Limites

O esquema estudado é específico, com portas e estrutura exploradas pela abstração. O resultado não se transfere automaticamente a Basis, Angle e Amplitude nem compara PBT, testes metamórficos e assertions. É verificação formal, cuja relação com os testes experimentais do TCC deve ser explicada.

## Conceitos relacionados

- [Especificação e verificação de circuitos de encoding](../../pesquisa_fundamentacao.md#data-encoding)
- [Portas omitidas/inseridas e conexões incorretas](../../pesquisa_fundamentacao.md#falhas-em-data-encoding)
- [Propriedades de correção e referência para oráculos](../../pesquisa_fundamentacao.md#teste-de-software-e-teste-qu%C3%A2ntico)

**Palavras-chave:** quantum data encoding; formal verification; superposition abstraction; SMT; Z3.

## Trechos consultados

Abstract, introdução/contribuições, contexto do esquema, seções 4-5 sobre propriedades e correção, resultados 6 e conclusão 7. Retomar processo e prova nas pp. 7-8 e cenários de erro na p. 9.
