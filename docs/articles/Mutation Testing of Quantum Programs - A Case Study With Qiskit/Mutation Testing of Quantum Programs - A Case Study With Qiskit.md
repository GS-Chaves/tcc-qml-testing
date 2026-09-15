---
titulo: "Mutation Testing of Quantum Programs: A Case Study With Qiskit"
doi: "10.1109/TQE.2022.3195061"
consultado: 2026-09-12
---

# Mutation Testing of Quantum Programs: A Case Study With Qiskit

[Voltar à fundamentação](../../pesquisa_fundamentacao.md) - [Abrir mapa](../../../pesquisa_fundamentacao.excalidraw.md) - [Ler PDF local](Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.pdf)

## Referência

Daniel Fortunato; José Campos; Rui Abreu.
Mutation Testing of Quantum Programs: A Case Study With Qiskit.
IEEE Transactions on Quantum Engineering, volume 3, artigo 2500517, 1-17, 2022.

DOI: [10.1109/TQE.2022.3195061](https://doi.org/10.1109/TQE.2022.3195061)
URL: [Registro da editora](https://ieeexplore.ieee.org/document/9844849)

**Versão e acesso:** PDF da editora em acesso aberto, CC BY 4.0. Registro consultado via CAPES e download pela página pública da IEEE, no Opera. Publicação em 29/07/2022.

## Resumo

Os autores propõem cinco operadores de mutação quântica envolvendo portas e medições e os implementam no QMutPy, extensão do MutPy. Avaliam 24 programas do Qiskit-Aqua, incluindo componentes clássicos, híbridos e quânticos, comparando operadores clássicos e quânticos.

O estudo mostra mutantes sobreviventes apesar de alta cobertura e analisa se sua detecção ocorre por assertions ou erros de execução. Experimentos adicionais em programas específicos mostram melhorias após ampliar cobertura e assertions. Os operadores quânticos geraram 696 mutantes; não houve mutantes quânticos em todos os 24 programas.

## Relação com o TCC

Nossa interpretação: sustenta mutation testing como instrumento para avaliar as suítes candidatas do TCC. Ajuda a separar execução de código, observação do comportamento e detecção. Pode orientar operadores iniciais, mas as falhas de encoding devem ser justificadas também por contratos e evidência de falhas reais.

**Uso no TCC:** Fundamentação teórica, metodologia, trabalhos relacionados e discussão.

**Relevância:** Alta. Classe A para operacionalizar a avaliação. Exige definir explicitamente denominadores, equivalentes, inválidos e timeouts no nosso protocolo.

## Limites

O estudo usa uma versão histórica do Qiskit-Aqua e não compara estratégias para os três encoders do TCC. Sua agregação de mutation score é uma média por operador, com exclusão de mutantes incompetentes e uma variante restrita aos exercitados. Não é automaticamente igual à fórmula simplificada do mapa. Também não comprova que qualquer mutante represente um bug real.

## Conceitos relacionados

- [Operadores, sobreviventes, mutation score e custo](../../pesquisa_fundamentacao.md#mutation-testing)
- [Assertions, cobertura e falhas por exceção](../../pesquisa_fundamentacao.md#teste-de-software-e-teste-qu%C3%A2ntico)

**Palavras-chave:** mutation testing; QMutPy; Qiskit; quantum gates; measurement; test adequacy.

## Trechos consultados

Abstract, introdução, operadores, método/RQs e ameaças da seção III, resultados IV, melhorias V e conclusão VII. Retomar métricas na p. 6, detecção nas pp. 10-11 e melhorias nas pp. 12-14.
