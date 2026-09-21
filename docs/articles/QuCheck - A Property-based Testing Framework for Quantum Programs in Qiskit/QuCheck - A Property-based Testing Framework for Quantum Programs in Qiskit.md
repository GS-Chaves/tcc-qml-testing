---
titulo: "QuCheck: A Property-based Testing Framework for Quantum Programs in Qiskit"
doi: "10.1145/3815169"
consultado: 2026-09-12
---

# QuCheck: A Property-based Testing Framework for Quantum Programs in Qiskit

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.pdf)

## Referência

Gabriel Pontolillo; Mohammad Reza Mousavi; Marek Grzesiuk.
QuCheck: A Property-based Testing Framework for Quantum Programs in Qiskit.
ACM Transactions on Quantum Computing, 7(4), artigo 24, 1-32, 2026.

DOI: [10.1145/3815169](https://doi.org/10.1145/3815169)
URL: [Registro da editora](https://dl.acm.org/doi/10.1145/3815169)

**Versão:** PDF da editora, CC BY 4.0. Publicado online em 10/08/2026; o fascículo é datado de dezembro de 2026.

## Resumo

QuCheck implementa property-based testing em Qiskit com geradores de entradas, precondições e assertions. A avaliação usa cinco algoritmos de 2 a 10 qubits, mutantes e versões equivalentes, variando propriedades, entradas e shots. Os autores investigam detecção de falhas, falsos positivos, custo e comparação com QSharpCheck.

Nas configurações mais completas, relatam mutation score médio de 0,90 e falsos positivos entre 0 e 0,06. O número de propriedades apresenta associação positiva com a detecção; mais shots ajudam a reduzir falsos positivos. Esses números pertencem ao conjunto e às configurações avaliadas.

## Relação com o TCC

QuCheck oferece uma estratégia candidata para testar os encoders: gerar entradas sob precondições e verificar propriedades semânticas. A avaliação também considera shots, falsos positivos e versões equivalentes. As propriedades de RY presentes no mapa são exemplos de aplicação ao recorte do TCC; elas não foram avaliadas nesse artigo.

**Uso no TCC:** Fundamentação teórica, trabalhos relacionados e metodologia.

**Relevância:** Oferece uma implementação de property-based testing em Qiskit e critérios para avaliar detecção de falhas, falsos positivos e custo. Esses elementos ajudam a planejar os testes dos encoders.

## Conceitos relacionados

- [Property-based testing, assertions e relações metamórficas](../../pesquisa_fundamentacao.md#estrat%C3%A9gias-de-teste)
- [Oráculos estatísticos, shots e falsos positivos](../../pesquisa_fundamentacao.md#teste-de-software-e-teste-qu%C3%A2ntico)
- [Avaliação com mutantes e versões equivalentes](../../pesquisa_fundamentacao.md#mutation-testing)

**Palavras-chave:** property-based testing; Qiskit; statistical assertions; mutation analysis; shots.

## Trechos consultados

Abstract, introdução e RQs, seções 3-5, resultados da seção 6, ameaças e conclusão. Detalhes: assertions e limites nas pp. 9-11, propriedades nas pp. 12-15 e resultados na p. 22.
