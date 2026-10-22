# Contratos e qualificação dos encoders

Esta implementação fornece os encoders e mutantes usados como objetos de estudo do TCC. O contrato descreve a representação esperada; a qualificação verifica a implementação de referência e as evidências dos mutantes. A elegibilidade é determinada separadamente em cada dimensão. A comparação entre S1/S2/S3 é executada por `qml_encoding.campaign`, conforme o [protocolo experimental](metodologia_experimental.md).

O recorte acompanha a [fundamentação do projeto](pesquisa_fundamentacao.md): correção da representação de dados na interface entre preparação clássica e circuito quântico. Executar sem exceção e produzir norma unitária são condições necessárias, mas não demonstram que o dado foi representado corretamente.

## Ambiente e organização

O ambiente qualificado nesta entrega é Python 3.13, com Qiskit 2.5.2 e NumPy 2.5.4 resolvidos em [uv.lock](../uv.lock). [pyproject.toml](../pyproject.toml) restringe o projeto à série Python 3.13. Não há evidência de qualificação para outras séries do Python. `uv sync --frozen` usa o arquivo de versões sem resolvê-las novamente.

Os circuitos ficam em [encoders](../src/qml_encoding/encoders/), os resultados matemáticos esperados em [oracles.py](../src/qml_encoding/oracles.py), as observações em [observations.py](../src/qml_encoding/observations.py) e as transformações intencionais em [mutations.py](../src/qml_encoding/mutations.py). Essa divisão permite distinguir a construção do circuito, a especificação do estado e a forma de observá-lo.

O uso de Qiskit facilita manter o circuito como um artefato inspecionável e componível. Esta etapa usa simulação ideal pelo SDK e não requer Qiskit Aer, serviço de nuvem ou acesso a hardware. PennyLane também atenderia à construção e à simulação; a mudança de biblioteca não é, por si só, uma correção dos problemas encontrados na POC.

## Contrato comum

Cada encoder recebe um vetor numérico unidimensional e devolve um `QuantumCircuit` novo, sem medição, reset ou bits clássicos. O estado de entrada do circuito é `|0...0>`. A função não modifica o vetor fornecido pelo chamador. Não há treinamento, preparação de datasets, conversão de unidades ou escolha automática de features.

Basis e Angle usam tantos qubits quanto valores de entrada, entre um e cinco. Amplitude usa entre um e cinco qubits, conforme a dimensão após o preenchimento. Esses limites mantêm a qualificação pequena e auditável; não constituem uma afirmação sobre o maior problema que o Qiskit consegue simular.

Listas, tuplas e arrays numéricos unidimensionais são aceitos. Matrizes, arrays mascarados, strings, arrays de objetos e valores complexos são rejeitados. Tipos incompatíveis resultam em `TypeError`; tamanho, forma e valores fora do contrato resultam em `ValueError`. `NaN` e infinito não são aceitos. Os números reais de Angle e Amplitude são convertidos para `float64`; cálculos e comparações estão sujeitos a essa precisão. Se a conversão produzir infinito, a entrada é rejeitada.

Basis aceita booleanos e números exatamente iguais a zero ou um. Angle e Amplitude rejeitam entradas booleanas quando ainda identificáveis no objeto recebido. Um array já convertido pelo chamador para ponto flutuante não conserva a informação de que um elemento veio originalmente de um booleano.

## Ordem lógica dos qubits

Em Basis e Angle, a posição `i` da entrada corresponde ao qubit `q(n-1-i)`, onde `n` é o número de qubits. Em Amplitude, a posição `j` determina a amplitude do estado da base cujo índice binário é `j`; não há um qubit por feature. A ordem é `|q(n-1) ... q1 q0>`, com q0 como bit menos significativo, conforme o TCC e o vetor nativo do Qiskit. Assim, `[1, 0]` em Basis aplica X em q1 e corresponde ao índice 2 do vetor de estado, `|10>`. Em Amplitude com dois qubits, as quatro posições correspondem a `|00>`, `|01>`, `|10>` e `|11>`.

O helper [logical_statevector](../src/qml_encoding/observations.py) preserva a ordem nativa, também usada por `Statevector.from_instruction(circuit).data`. Os dois resultados podem ser comparados diretamente às referências do projeto. Medindo cada qubit no bit clássico de mesma posição, Basis `[1, 0]` também produz a chave `10` nas contagens. Diagramas de circuito, posição do qubit e ordem dos bits no resultado são convenções distintas: q0 aparece no topo do diagrama padrão e à direita do ket. A [documentação de ordem de bits do Qiskit](https://quantum.cloud.ibm.com/docs/en/guides/bit-ordering) descreve essa diferença.

Os relatórios identificam esta convenção por `CONTRACT_VERSION = "2.0"`. O catálogo ampliado usa `CATALOG_VERSION = "3.0"`. Nas versões 1.0, os encoders usavam q0 como primeiro fator lógico e o helper invertia a ordem do vetor nativo. O formato da qualificação permanece na versão 1.0; a versão do contrato distingue o significado das operações e dos qubits registrados.

## Basis

`basis_encode(bits)` aceita de um a cinco bits exatos. Para cada bit 1 na posição `i`, aplica X em `q(n-1-i)`. O resultado esperado é o estado da base computacional indicado pelo vetor: `[1, 0, 1]` prepara `|101>`.

Não se aceitam arredondamento, limiarização nem interpretação de texto como número. Por exemplo, `0.999` não significa 1 e a string `"1"` não significa um bit. O oráculo calcula o índice binário correspondente e constrói um vetor com uma única amplitude igual a 1.

## Angle

`angle_encode(angles)` aceita de um a cinco reais finitos em radianos. A posição `i` determina exatamente uma porta `RY(angles[i])` em `q(n-1-i)`, a partir de zero. A especificação por qubit é:

```text
RY(theta)|0> = cos(theta/2)|0> + sin(theta/2)|1>
```

O estado conjunto é o produto tensorial desses estados, na ordem lógica definida acima. Não há entrelaçamento entre features neste encoder e não há mudança automática de escala. RX e RZ são outras escolhas de representação; substituir RY por elas viola este contrato específico.

Qualquer real que permaneça finito após a conversão para `float64` pode ser usado, mas ângulos muito grandes merecem interpretação numérica cuidadosa. Por exemplo, em precisão dupla, somar 0,05 a `1e16` não altera o valor armazenado. A documentação dos mutantes distingue essa transformação inativa de um mutante equivalente no domínio inteiro.

## Amplitude

`amplitude_encode(features)` aceita de dois a 32 reais finitos, com pelo menos um valor não nulo após a conversão. Se o comprimento não for uma potência de dois, o vetor é completado com zeros à direita. O número de qubits é o logaritmo de base dois do comprimento preenchido.

O estado esperado contém os valores divididos pela norma euclidiana, preservando sinais e posições. Por exemplo, `[1, -2, 3]` prepara `[1, -2, 3, 0] / sqrt(14)`. Acrescentar zeros não altera a norma; normalizar antes ou depois desse preenchimento produz o mesmo estado matemático.

A implementação usa uma árvore de rotações. A raiz em `q(n-1)` distribui o peso entre as duas metades do vetor. As rotações condicionadas seguintes distribuem cada ramo, seguindo os qubits em ordem decrescente até q0. Nas folhas, `atan2` considera os sinais dos dois coeficientes. Portas X permitem condicionar uma rotação a controles em zero. A raiz é representada explicitamente mesmo quando seu ângulo vale zero; isso permite identificar sua omissão pelo significado da operação.

A normalização primeiro divide pelo maior módulo e depois calcula a norma do vetor escalado. Isso evita que a soma direta dos quadrados de valores como `1e308` transborde ou que a de valores como `1e-300` se torne zero. O oráculo segue outro caminho: usa aritmética decimal de 80 dígitos para a norma, sem importar a normalização do encoder. O resultado final continua sendo convertido para precisão dupla; amplitudes de magnitude inferior ao que essa representação comporta podem se tornar zero.

Nesta entrega, o circuito é construído com portas explícitas, sem `Initialize`, `StatePreparation` ou `AmplitudeEmbedding`. Isso torna identificáveis os pontos de mutação. O custo da preparação cresce com o vetor e suas rotações controladas; usar poucos qubits não elimina esse custo. A [documentação de StatePreparation](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.StatePreparation) e a de [AmplitudeEmbedding](https://docs.pennylane.ai/en/stable/code/api/pennylane.AmplitudeEmbedding.html) servem como referências de preparação, não como oráculos desta implementação.

## Catálogo de defeitos

Os 17 identificadores pertencem a `MutationId` e o encoder pertence a `EncoderKind`. A API `build_mutant` exige esses enums e recusa a combinação de um mutante com outro encoder antes de processar os dados. `MutationSpec` e os catálogos são imutáveis. Cada registro contém descrição, contrato violado, testemunha, exemplo de entrada inativa, condição de ativação, interpretação e origem `EvidenceOrigin.SYNTHETIC`.

`MUTATION_CATALOG` reúne 15 defeitos com testemunhas que produzem estados distintos. `CONTRACT_MUTATION_CATALOG` reúne dois defeitos cuja testemunha é a rejeição indevida de uma entrada válida. `ALL_MUTATION_CATALOG` é a união usada na campanha. `MUTATION_CATEGORIES` identifica famílias para análise: ordem de características, omissão de porta, eixo de rotação, sinais relativos, parâmetro de ângulo, unidade de ângulo, validação de entrada, padding e omissão de característica. A separação dos catálogos preserva a qualificação histórica por fidelidade sem tentar atribuir fidelidade a uma execução que lançou exceção.

Os três mutantes de Basis são:

- `BASIS_REVERSE_FEATURES`: troca a associação entre bits e qubits. `[1, 0]` revela o defeito; uma entrada simétrica, como `[1, 1]`, não o revela.
- `BASIS_OMIT_FIRST_X`: remove a porta X de `q(n-1)`, se houver. A primeira posição precisa ser 1 para que a omissão altere a preparação.
- `BASIS_OMIT_LAST_X`: remove a porta X de q0 quando o último bit é 1. Exercita a posição final; em n=1 é uma duplicata exata de omitir o primeiro X e fica fora do denominador desse estrato.

Os oito mutantes de Angle são:

- `ANGLE_REPLACE_RY_WITH_RX`: muda o eixo de todas as rotações. Em entradas como `[0.5, 1.2]`, altera o estado e preserva as probabilidades em Z.
- `ANGLE_NEGATE_ANGLES`: troca o sinal de todos os ângulos. Pode alterar fases relativas sem alterar as probabilidades em Z. Ângulos nulos não ativam o defeito.
- `ANGLE_REVERSE_FEATURES`: troca a posição das features. Valores iguais, ou estados locais equivalentes, podem ocultar a troca.
- `ANGLE_SCALE_FIRST_ANGLE`: multiplica o primeiro ângulo por `FIRST_ANGLE_SCALE_FACTOR`, atualmente 2. Zero não ativa a transformação. Se a multiplicação gerar infinito, a validação rejeita o resultado e essa execução precisa ser registrada como rejeitada.
- `ANGLE_OFFSET_FIRST_ANGLE`: soma `FIRST_ANGLE_OFFSET_RADIANS`, atualmente 0,05, ao primeiro ângulo. É uma perturbação pequena, com testemunha não equivalente, mas pode desaparecer por arredondamento em valores muito grandes.
- `ANGLE_OMIT_MIDDLE_ROTATION`: omite a rotação da característica de índice `len(angles)//2`; nas dimensões 3 a 5 atinge uma posição interna. Um ângulo zero nessa posição torna a omissão inativa.
- `ANGLE_DEGREES_TO_RADIANS`: multiplica todos os valores por π/180, como se a entrada estivesse em graus. O contrato já recebe radianos; o vetor zero não revela a conversão indevida.
- `ANGLE_REJECT_NEGATIVE`: rejeita qualquer ângulo negativo. É um defeito de aceitação, com testemunha válida na própria faixa `[-π,π]` da campanha; pertence a `CONTRACT_MUTATION_CATALOG`.

Os seis mutantes de Amplitude são:

- `AMPLITUDE_ABSOLUTE_VALUES`: descarta os sinais. Vetores com sinais mistos podem mudar de estado sem mudar a distribuição em Z. Se todos os valores não nulos forem negativos, a mudança é apenas de fase global.
- `AMPLITUDE_REVERSE_QUBIT_ORDER`: acrescenta SWAPs que invertem a ordem lógica dos qubits. Isso permuta os bits dos índices das amplitudes; não é a operação de inverter a lista de features. Vetores invariantes sob essa permutação não revelam o defeito.
- `AMPLITUDE_OMIT_ROOT_ROTATION`: remove a RY de `q(n-1)` que distribui os pesos iniciais. As demais rotações permanecem. Remover uma raiz com ângulo zero não altera o estado.
- `AMPLITUDE_PREPEND_PADDING`: coloca os zeros antes das características. Altera índices em dimensões não potência de dois e é equivalente ao original quando não há padding.
- `AMPLITUDE_DROP_LAST_COMPONENT`: substitui a última componente por zero. Pode alterar o estado ou rejeitar indevidamente o vetor quando só essa componente é não nula. Uma última componente já nula torna a transformação inativa.
- `AMPLITUDE_REJECT_NON_POWER_TWO`: exige indevidamente dimensão potência de dois. Rejeita entradas que deveriam receber padding; pertence a `CONTRACT_MUTATION_CATALOG`.

Uma testemunha demonstra não equivalência do mutante, porque fornece um contraexemplo ao contrato. Um caso em que ele preserva o estado não prova equivalência geral. Esses defeitos foram construídos para o experimento; ainda não estão associados a incidentes reais de bibliotecas ou aplicações.

A ampliação preserva os dez defeitos anteriores e acrescenta localização interna/final, confusão de unidade, posição do padding, descarte de característica e rejeição indevida de entradas válidas. Não foi acrescentada uma simples escala global antes de `amplitude_encode` como suposto erro de normalização: a normalização posterior eliminaria esse fator e não produziria um defeito semântico qualificável.

## Elegibilidade por dimensão

`qualify_mutants(grid, tolerance=1e-10)`, de `mutation_qualification.py`, compara
sondagens próprias com os oráculos matemáticos. Essas entradas não vêm de S1/S2/S3;
a semente de qualificação é `104729`. Basis usa o domínio binário finito, Angle
usa exemplos e sondagens em `[-π,π]`, e Amplitude usa vetores esparsos, ordenados,
com sinais variados e sondagens reproduzíveis. O registro contém ID, encoder,
dimensão, família, estado da qualificação, testemunha, justificativa, fidelidade
quando aplicável e modo de detecção.

| Estado | Significado e efeito no denominador |
| --- | --- |
| `eligible` | Há uma testemunha de infidelidade acima do limiar, dimensão incorreta ou rejeição indevida declarada. Entra no denominador daquele estrato. |
| `equivalent` | Um argumento sobre o código e a dimensão mostra equivalência ao original em todo o estrato. É excluído. |
| `duplicate` | Um argumento mostra identidade com outro mutante, indicado em `equivalent_to_mutant`. É excluído para evitar dupla contagem. |
| `unresolved` | As sondagens não acharam testemunha; isso não prova equivalência. É registrado separadamente e excluído. |
| `invalid` | Dimensão fora do contrato ou falha inesperada da qualificação. Impede uma campanha válida até resolução. |

As equivalências explícitas abrangem inversão de características Basis/Angle em
n=1, inversão de qubits Amplitude em d=2 e os defeitos de padding/restrição de
tamanho em dimensões potência de dois. A omissão do último X em Basis n=1 é
duplicata da omissão do primeiro X, mas continua sendo defeituosa em relação ao
original. Sobreviver às sondagens nunca cria automaticamente uma prova de
equivalência ou duplicação.

Rejeições deliberadas usam `InjectedInputRejection`, uma subclasse de
`ValueError`, para distinguir o defeito do catálogo de uma falha inesperada do
mecanismo de injeção. O registro de rejeição tem `fidelity=None`. Essa análise
complementa as testemunhas do catálogo semântico e antecede a aplicação das suítes.

## Controles equivalentes

`ControlId` e `build_control` mantêm os controles separados dos defeitos. `BASIS_DOUBLE_X` acrescenta duas portas X em `q(n-1)`, associado à primeira feature, cuja composição é a identidade. `ANGLE_FULL_TURN` acrescenta uma RY de 2 pi nesse mesmo qubit, que muda somente a fase global. A composição evita o arredondamento de uma soma feita diretamente sobre um ângulo muito grande. `AMPLITUDE_GLOBAL_SIGN` troca o sinal de todas as features e produz o mesmo estado físico após normalização.

Essa equivalência vale para o contrato de preparação de estados a partir de zero e para observações físicas desses estados. Não afirma igualdade das matrizes dos circuitos em qualquer estado de entrada. Em particular, ao tornar uma operação controlada, uma fase antes global pode se tornar relativa entre os ramos de controle. Tal uso exige um contrato e uma qualificação próprios.

Controles equivalentes não entram no denominador de um mutation score. Uma rejeição indevida de entrada válida tem seu próprio modo de detecção; não recebe uma fidelidade artificial. Erros de infraestrutura e timeouts permanecem separados. Referência e controles passam pela mesma agenda antes dos mutantes; um controle que falha ou não conclui invalida a campanha.

## O que a qualificação observa

`logical_statevector` constrói a matriz completa com `Operator(circuit)`, verifica sua unitariedade e extrai a primeira coluna, correspondente à aplicação sobre `|0...0>`. O vetor preserva a ordem nativa do Qiskit, que coincide com a ordem lógica do projeto. Circuitos com bits clássicos ou operações não unitárias são rejeitados, inclusive quando a operação está dentro de uma instrução composta.

A matriz completa armazena `4^n` números complexos, enquanto um vetor de estado armazena `2^n`. Esse custo de observação é adequado ao limite de cinco qubits desta entrega, mas não representa o custo de executar o encoder em hardware nem o de um simulador que mantém apenas o vetor de estado. A verificação de unitariedade também realiza cálculos sobre essa matriz.

`validate_state` rejeita arrays mascarados, vetores não finitos, dimensões fora de um a cinco qubits e norma diferente de 1 além de `STATE_ATOL = 1e-12`. Não renormaliza um resultado inválido para fazê-lo passar.

Nas suítes, `observe_encoded` acrescenta a verificação da dimensão **exigida pela entrada**, antes da fidelidade. Um vetor normalizado com tamanho permitido em geral ainda pode ter o tamanho errado para aquele caso. Essa verificação é aplicada também às duas saídas de S3.

`fidelity` calcula `|<expected|actual>|²` e aceita equivalência até fase global. `phase_aligned_error` também compara as amplitudes depois de alinhar essa fase. A tolerância de comparação do módulo é `COMPARISON_ATOL = 1e-10`. Essas tolerâncias tratam precisão numérica e devem aparecer nas evidências; não representam um nível de significância estatística.

`probabilities` calcula as distribuições conjuntas em Z, X ou Y, aplicando a mesma base a todos os qubits. A distribuição em Z, sozinha, não determina o estado. Mesmo observar essas três bases homogêneas não constitui tomografia completa de um estado arbitrário de vários qubits.

Os [casos de qualificação](../src/qml_encoding/cases.py) incluem todos os 62 vetores de Basis de um a cinco bits, exemplos calculáveis de Angle, todos os comprimentos de Amplitude entre dois e 32, entradas geradas com semente e extremos numéricos. Por padrão, a semente é 1729 e são gerados oito casos por tamanho em Angle e Amplitude. O catálogo de mutantes acrescenta as testemunhas e os casos inativos. Os testes também exercitam entradas rejeitadas e controles equivalentes.

Antes de avaliar os mutantes semânticos no qualificador histórico, o encoder original também é qualificado em todas as entradas desse catálogo, inclusive as dos controles. Se qualquer caso original falhar, os mutantes não são executados. Uma execução finita bem-sucedida é evidência de qualificação para os casos registrados, não uma prova formal de correção em todo o domínio.

A qualificação complementar em `suites/invalid_inputs.py` exige a exceção exata para 49 entradas inválidas e verifica aceitação/correção de 15 entradas válidas. Ela inclui tipos, precedência de validações, valores extremos, limites de tamanho e ângulos válidos fora da faixa da campanha. Seus resultados ficam separados dos escores das três suítes.

Para reproduzir a verificação a partir da raiz:

```sh
uv sync --frozen
uv run pytest
uv run ruff check .
uv run mypy
uv build
uv run qualify-encoders --output experiments/encoder-qualification/my-run
```

A saída é uma pasta nova, sem sobrescrever uma execução anterior. `qualification.json` contém os estados, as operações dos circuitos, os erros calculados e os metadados; seu campo `summary` informa o resultado da qualificação. `qualification.csv` apresenta o resumo por caso. `manifest.json` indica que a gravação terminou e registra os hashes desses dois arquivos. Seu campo `complete` não significa que os casos foram qualificados. Uma qualificação que falha termina com código de saída 1.

Uma execução deve ser identificada por seus dados, parâmetros, versões e fontes, inclusive quando o checkout tem alterações ainda não commitadas. [provenance.py](../src/qml_encoding/provenance.py) registra versões, revisão Git quando disponível e hashes do código e das configurações. O runner também confere se as fontes mudaram durante a execução. Uma versão de pacote ou um commit, isoladamente, não identifica todos os arquivos locais de uma execução.

O campo `elapsed_seconds` inclui o cálculo do oráculo, a construção do circuito, a validação e as observações exatas. Ele permite rastrear essa execução, mas não mede isoladamente o custo do encoder nem constitui um benchmark comparável entre máquinas. Ao executar um pacote instalado fora do layout fonte, a revisão Git fica indisponível; os hashes do código e as versões continuam registrados.

## Uso no experimento do TCC

Esta qualificação não mede a eficácia de uma estratégia independente por usar as próprias testemunhas construídas para distinguir os mutantes. Elas servem para validar o objeto de estudo e interpretar o defeito. A avaliação de estratégias deve manter essa finalidade separada da geração dos testes avaliados, declarar o conjunto de entradas e fixar o orçamento de execução.

Assertions por exemplos, propriedades e relações metamórficas podem coexistir em sistemas de teste. Neste estudo, S1/S2/S3 têm configurações concretas documentadas em [suítes](suites-s1-s2-s3.md). O [executor](../src/qml_encoding/campaign.py) preserva planos e entradas, aplica orçamento por chamada, separa modos de detecção e registra esgotamento de plano, inaplicabilidade e timeout. A qualificação por dimensão evita usar um mutante inativo ou equivalente em um estrato para inflar o denominador.

As observações atuais não usam shots nem ruído. Em uma etapa com medições amostrais, frequências variarão entre execuções e o protocolo precisará definir número de shots, repetições, sementes quando aplicáveis, critérios estatísticos e tratamento de falsos positivos. Simulação com ruído constitui outro cenário e requer a identificação do modelo utilizado. O acesso direto ao estado completo não deve ser descrito como uma medição disponível em hardware.

QuCheck é uma referência metodológica nesta etapa, sem integração direta prometida. O [pacote QuCheck 0.0.2](https://pypi.org/project/qucheck/0.0.2/) declara Qiskit `>=0.44.1,<1.1.2` e NumPy `>=1.26,<2.0`, incompatíveis com este ambiente. Rodar o artefato original exigiria um ambiente separado com dependências compatíveis; portar sua implementação exigiria nova validação. Os requisitos podem ser conferidos no [projeto oficial](https://github.com/GabrielPontolillo/qucheck/blob/main/pyproject.toml).

O estudo [Superposition-Based Abstractions](articles/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification/Superposition-Based%20Abstractions%20for%20Quantum%20Data%20Encoding%20Verification.md) ajuda a fundamentar especificação e verificação de encoding. Seu esquema específico não constitui uma prova de correção dos três encoders deste repositório. Da mesma forma, o catálogo sintético não demonstra, sozinho, representatividade de falhas reais nem uma lacuna na literatura.
