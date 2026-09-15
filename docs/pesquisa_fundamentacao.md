# Fundamentação teórica

**Tema:** Avaliação de estratégias de teste de software para mecanismos de data encoding em aplicações híbridas de Quantum Machine Learning.

**Pergunta de pesquisa:** Quão eficazes são diferentes estratégias de teste de software para detectar falhas em mecanismos de data encoding de aplicações híbridas de Quantum Machine Learning?

**[Abrir o mapa principal](../pesquisa_fundamentacao.excalidraw.md)**

O mapa organiza os conceitos. As pequenas referências numeradas abrem os fichamentos; cada fichamento dá acesso ao PDF local e à fonte original. Os seis artigos foram selecionados por complementaridade e relação com o recorte, sem pretensão de revisão sistemática. Os exemplos matemáticos e contratos do mapa são sínteses didáticas, não resultados experimentais atribuídos aos artigos.

## Artigos selecionados

| Ref. | Fichamento | Função principal | PDF |
| --- | --- | --- | --- |
| 1 | [Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md) (2025) | Estado da arte, desafios e interfaces de QML | [46 páginas](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.pdf) |
| 2 | [QuCheck](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.md) (2026) | PBT, assertions e avaliação estatística | [32 páginas](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.pdf) |
| 3 | [MorphQ](articles/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.md) (2023) | Testes metamórficos de uma plataforma | [12 páginas](articles/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.pdf) |
| 4 | [Mutation com Qiskit](articles/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.md) (2022) | Operadores de mutação e adequação da suíte | [17 páginas](articles/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.pdf) |
| 5 | [Falhas híbridas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.md) (2026) | Falhas reais e interfaces híbridas | [30 páginas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.pdf) |
| 6 | [Verificação de encoding](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.md) (2025) | Correção de um esquema de encoding | [11 páginas](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.pdf) |

Os registros finais foram conferidos nas editoras. QuCheck foi publicado online em agosto de 2026, embora o fascículo indique dezembro. A taxonomia também saiu online em agosto, em fascículo de setembro. MorphQ é um artigo da ICSE; o arquivo local é a cópia de 12 páginas disponibilizada pelos autores, com paginação própria. As palavras-chave dos fichamentos são termos de estudo, sem pretensão de reproduzir exatamente a indexação editorial.

## Fundamentos e evolução

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=quantum2). [Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md) sustenta a introdução a estados, portas, medição e desafios. Amplitudes são diferentes de probabilidades, a fase importa e medições podem alterar o estado. Simuladores e hardware oferecem possibilidades diferentes de observação.

A linha histórica serve à orientação conceitual. A coleção de seis trabalhos não fornece uma pesquisa histórica completa nem um levantamento atualizado de hardware. Avanços em tarefas específicas não garantem benefício prático para qualquer aplicação de QML.

## Arquitetura híbrida e QML

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=hybrid22). Dados passam por preparação clássica, encoding, circuito quântico, medição e processamento clássico. No treinamento, a otimização atualiza parâmetros. [Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md) conecta esse percurso aos desafios de teste; [Falhas híbridas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.md) documenta problemas de parametrização, APIs, circuitos e otimização.

O recorte é a correção da representação de dados na interface de encoding. Avaliar acurácia de um modelo inteiro, isoladamente, não identifica a causa de um defeito nessa interface.

## Data encoding

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=encoding). O mapa mantém três exemplos específicos: Basis para bits, Angle com uma rotação RY por feature e Amplitude com vetor normalizado. Essas escolhas não esgotam as variantes de encoding. Ordem de qubits, escalonamento, dimensão e convenções precisam estar declarados.

[Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md) oferece a visão geral. [Verificação de encoding](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.md) mostra como especificação e propriedades podem sustentar verificação formal, mas seu esquema de Cortese e Braje não corresponde a uma comparação geral entre nossos três encoders. Por isso, a referência foi colocada no conceito geral de encoding, sem atribuir a ela todos os exemplos das três colunas.

## Falhas em data encoding

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=failure2). Um circuito pode executar sem exceção e ainda representar os dados incorretamente. Norma unitária, sozinha, não prova correção semântica. Os exemplos do mapa, como troca de features ou fase relativa incorreta, são candidatos a um modelo de falhas.

[Falhas híbridas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.md) ajuda a procurar evidência real para justificar esse modelo. [Verificação de encoding](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.md) avalia erros concretos de Hadamard e controlled-swap em seu esquema. Não devemos chamar todos os exemplos didáticos do mapa de falhas já documentadas nesses trabalhos.

## Teste de software e teste quântico

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=testing2). Caso de teste, oráculo, assertion e cobertura têm funções distintas. Cobertura indica o que foi exercitado; a observação feita pelo teste determina o que pode ser detectado.

[Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md) fundamenta os desafios quânticos e de oráculo. [QuCheck](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.md) e [MorphQ](articles/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.md) evidenciam a necessidade de tratar shots, bases de medição e falsos positivos. Uma diferença estatística não é automaticamente um bug; estados com a mesma distribuição em Z podem diferir em outras bases.

## Estratégias de teste

- **Assertions por exemplos:** entradas escolhidas e critérios de referência. [Mutation com Qiskit](articles/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.md) mostra a importância das assertions para detectar mutantes.
- **Property-based testing:** geração de casos sob precondições e verificação de propriedades, fundamentada por [QuCheck](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.md).
- **Metamorphic testing:** relações entre execuções, fundamentadas por [MorphQ](articles/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.md).

Essas estratégias podem se combinar. QuCheck também usa propriedades metamórficas. Uma comparação experimental deve definir configurações operacionais claras, em vez de presumir três categorias mutuamente exclusivas. As propriedades de RY e de invariância por escala positiva de Amplitude no mapa são exemplos nossos a validar no contexto escolhido.

## Mutation testing

[Localizar no mapa](../pesquisa_fundamentacao.excalidraw.md#^group=mutation). [Mutation com Qiskit](articles/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.md) fundamenta o uso de alterações controladas para avaliar a suíte; [QuCheck](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.md) exemplifica esse uso em PBT. [Falhas híbridas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.md) ajuda a justificar o realismo das falhas.

O mapa usa a convenção didática de mutantes mortos divididos pelos válidos não equivalentes. O estudo de Fortunato agrega scores por operador e também apresenta uma variante para mutantes exercitados. Antes do experimento, fixar a fórmula, o tratamento de equivalência, inválidos, sobreviventes não exercitados e timeouts. Não comparar percentuais com denominadores diferentes como se fossem a mesma medida.

## Para a reunião com o orientador

Levar inicialmente três artigos com funções complementares:

1. **[Road to 2030](articles/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030/Testing%20and%20Debugging%20Quantum%20Programs%20-%20The%20Road%20to%202030.md):** situar a pergunta no desafio de testar interfaces de QML.
2. **[QuCheck](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.md):** discutir uma estratégia executável e como medir detecção, falsos positivos e custo.
3. **[Verificação de encoding](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.md):** mostrar o trabalho mais próximo de encoding e delimitar como nosso estudo difere da verificação formal daquele esquema.

Manter **[Falhas híbridas](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.md)** como apoio imediato se a conversa focar no modelo de falhas. MorphQ e o estudo de mutação completam a comparação metodológica.

Decisão útil para a reunião: confirmar os encoders, a unidade sob teste, as falhas representativas e as configurações de teste que serão comparadas. A seleção bibliográfica orienta essas decisões; não fixa ainda o protocolo experimental.

## Pontos para aprofundar

| Região | Situação nesta seleção | Próximo passo |
| --- | --- | --- |
| Teste quântico e estratégias | Boa cobertura inicial por roadmap, PBT, metamórfico e mutação | Definir configurações comparáveis e oráculos adequados |
| Interfaces e falhas híbridas | Evidência empírica recente, mas ampla | Inspecionar os casos originais da taxonomia ligados à entrada de dados |
| Basis, Angle e Amplitude | Visão geral e exemplos; pouca fundamentação especializada nesta coleção | Ler uma referência comparativa de encoding e outra de expressividade |
| Correção de encoding | Um trabalho diretamente próximo, com esquema restrito | Buscar também state preparation, feature maps, verification e equivalence checking |
| Comparação no recorte exato do TCC | Não estabelecida pelos seis artigos | Investigar teste de encoders dentro de aplicações QML e verificar sobreposição com estudos novos |
| História, hardware atual e fundamentos clássicos de teste | Cobertura de contexto | Acrescentar fontes primárias específicas quando essas partes forem redigidas |


## Registro das buscas

Data: **12/09/2026**. Pesquisa exploratória, sem filtros de ano ou idioma e com ordenação por relevância. Contagens abaixo foram exibidas nas telas, podem mudar e não representam estudos incluídos. A etapa inicial consultou o catálogo público; após a orientação sobre o Opera, a pesquisa continuou por Computer Use no Opera GX, onde o portal identificou acesso UCSAL ao conteúdo assinado.

| Base e acesso                      | Query ou percurso                    | Resultados exibidos     | Observação                                                         |
| ---------------------------------- | ------------------------------------ | ----------------------- | ------------------------------------------------------------------ |
| CAPES, catálogo público inicial    | quantum software testing             | 412                     | Descoberta de roadmap e estudo de mutação; resultados heterogêneos |
| CAPES, catálogo público inicial    | quantum data encoding                | 1.211                   | Encontrados verificação, comparação de encodings e expressividade  |
| CAPES, catálogo público inicial    | quantum property-based testing       | 7                       | QuCheck e resultados pouco relacionados                            |
| CAPES, Opera/UCSAL                 | hybrid quantum-classical software    | 29                      | Taxonomia localizada; status editorial confirmado na ACM           |
| CAPES, Opera/UCSAL                 | quantum data encoding verification   | 18                      | Artigo de abstrações encontrado; muitos resultados indiretos       |
| CAPES, Opera/UCSAL                 | quantum metamorphic testing          | 7                       | Predomínio de usos diferentes de metamorphic; busca pouco precisa  |
| CAPES, Opera/UCSAL                 | MorphQ                               | 0                       | Recuperação pelo DOI da bibliografia do roadmap                    |
| IEEE, Opera via CAPES              | DOI de MorphQ                        | 1 registro consultado   | Metadados acessíveis; PDF não liberado na sessão                   |
| Google, Opera, descoberta auxiliar | MorphQ Paltenghi Pradel pdf          | Total não exibido       | Link direto do Software Lab e arXiv; escolhida cópia dos autores   |
| ACM, Opera/UCSAL                   | DOIs do roadmap, QuCheck e taxonomia | 3 registros consultados | Leitura e download de PDFs finais das editoras                     |
| Wiley/IET, Opera/UCSAL             | DOI 10.1049/qtc2.70002               | 1 registro consultado   | Leitura e download do PDF de encoding                              |
| IEEE, Opera                        | DOI 10.1109/TQE.2022.3195061         | 1 registro consultado   | Metadados via proxy; PDF open access pela página pública           |

O acesso institucional foi aproveitado onde disponível. Não houve transposição de paywalls. Os downloads foram realizados no Opera; depois, os PDFs locais foram extraídos para leitura e organização dos fichamentos. Os arquivos preservam autoria, avisos e conteúdo original. MorphQ está identificado como cópia dos autores.

### Triagem e limite da seleção

Os seis artigos foram selecionados pela relação com o problema do TCC e pela complementaridade: panorama da área, estratégias de teste, falhas reais em sistemas híbridos e verificação de data encoding. Cada fichamento explica como o trabalho contribui para a pesquisa. O número de citações não foi usado como critério isolado de seleção.
