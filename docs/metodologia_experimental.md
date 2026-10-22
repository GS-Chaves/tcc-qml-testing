# Metodologia experimental para avaliação de testes de encoders

Este protocolo define como avaliar a eficácia de testes na interface de codificação clássico-quântica, a partir das decisões tomadas em **2 de outubro de 2026**, com revisão dos contratos de entrada em **21 de outubro de 2026**, conforme a metodologia atualizada no TCC. O estudo abrange três encoders pequenos, dados sintéticos e simulação ideal com acesso ao vetor de estado. O planejamento de 02/10 previa concluir o TCC até **18 de outubro de 2026**.

O documento orienta a implementação e a redação da metodologia no Overleaf. A revisão de 22/10/2026 implementa o executor comparativo e explicita as decisões operacionais em [Campanha experimental reproduzível](campanha_experimental.md). Resultados efetivamente medidos ficam nos artefatos das execuções; as referências fundamentam conceitos e cuidados metodológicos, sem validar a implementação por si mesmas.

### Atualização operacional de 22/10/2026

A grade inicial de 15 estratos passou a ser coberta integralmente pelas três suítes. S1 contém 69 exemplos definidos por classes; S2 usa três classes estruturadas e uma uniforme em cada ciclo de quatro casos. S3 intercala origens e relações e varia posições, pares e escalas de forma reproduzível. O compartilhamento S2/S3 é verificado pelos valores efetivos, além de identificadores e sementes. A qualificação complementar confere tipos exatos de exceção e aceitação de entradas válidas, incluindo ângulos fora da faixa experimental.

O catálogo passou a incluir 17 operadores, com elegibilidade independente por dimensão e distinção entre equivalência ao original, duplicidade entre mutantes, ausência de evidência e erro de qualificação. A ausência de detecção por uma suíte não estabelece equivalência. Testes dos próprios julgadores e do executor precedem a campanha.

O observador implementado usa `Operator` do Qiskit, verifica a unitariedade do circuito e extrai a primeira coluna. Isso concretiza e substitui a possibilidade anterior de usar diretamente `Statevector.from_instruction`; os tempos incluem a construção e a validação da matriz. A equivalência exigida pelo contrato continua sendo a do estado preparado a partir de zero.

O piloto inicial usa cinco sementes separadas da coleta final. A regra de calibração de orçamento, tolerâncias, timeout e repetições foi registrada em [Campanha experimental reproduzível](campanha_experimental.md#regra-de-calibração-e-congelamento), antes de coletar resultados finais. O teto comum é por chamadas de encoder; S1 pode esgotar sua lista antes dele, e S3 consome duas chamadas novas por par aplicável. O programa salva entradas, decisões, custos, controles e modos de detecção; a síntese é reconstruída dos registros brutos. Essas escolhas detalham o protocolo anterior e não alteram a pergunta de pesquisa nem acrescentam ruído, treinamento ou um quarto braço experimental.

A [avaliação executada em 22/10](../results/2026-10-22/README.md) registra o piloto e a coleta final de 80 sementes, com teto de 16 chamadas, tolerância de fidelidade `1e-10`, norma `1e-12` e timeout de 10 segundos. O limite de 80 ficou abaixo da estimativa de 89 da regra de planejamento, o que é relatado como limitação. Os resultados não substituem a discussão de representatividade ou a fundamentação da contribuição científica.

A revisão de 21/10 substitui a rejeição geral de booleanos pela aceitação de representações booleanas de bits em Basis, explicita a aceitação de bits exatos em ponto flutuante e diferencia `TypeError` de `ValueError` na interface dos encoders. Também substitui a restrição do domínio de Angle a `[-π, π]` pela aceitação de ângulos reais finitos compatíveis com `float64`, mantendo `[-π, π]` como faixa experimental da comparação. Essas são mudanças explícitas em relação ao protocolo anterior. A adequação das verificações de contrato deverá ser conferida antes da coleta; esta revisão documental não constitui evidência de execução dos casos adicionais.

## Decisões e escopo

A tabela reúne as escolhas acordadas com o autor, incluindo a revisão de 21/10/2026, e as propostas que ainda dependem do piloto ou da implementação.

| Elemento | Definição | Situação |
| --- | --- | --- |
| Objeto | Encoder, incluindo validação e pré-processamento sob sua responsabilidade, até o estado preparado | Definido |
| Encoders | Basis; Angle com uma RY por característica; Amplitude com valores reais | Definido |
| Contratos gerais | Bits diretamente; ângulos em radianos com escala identidade; normalização interna e preenchimento com zeros em Amplitude | Definido |
| Representações de Basis | Valores exatos zero e um em representações inteiras, booleanas ou de ponto flutuante | Revisado em 21/10/2026 |
| Faixa de Angle na comparação | Entradas de origem e transformadas em `[-π, π]`; a interface também aceita ângulos finitos fora dessa faixa, sujeitos à conversão para `float64` | Revisado em 21/10/2026 |
| Dimensões principais | Basis e Angle: 1, 2, 3 e 4 qubits; Amplitude: dimensões 2, 3, 4, 5, 8, 9 e 16 | Grade adotada na campanha em 22/10/2026 |
| Dados | Sintéticos, com casos conhecidos, fronteiras e geração aleatória | Definido; dados reais poderão ser considerados em trabalhos futuros |
| Comparação | Suítes completas por exemplos, propriedades e relações metamórficas | Definido, com prioridade à simplicidade |
| Observação | Vetor de estado em simulação ideal | Definido, sem segunda etapa por medições |
| Ruído | Não incluir na avaliação principal | Recorte técnico; sua inclusão havia sido condicionada à necessidade para medir eficácia |
| Ferramentas | Python e Qiskit, com uma implementação inicial por encoder | Sugestão anterior aceita |
| Ferramentas auxiliares | NumPy, pytest e geradores simples com sementes | Recomendação deste protocolo |
| Suíte combinada | Não executar um quarto braço experimental | Simplificação em função do prazo |
| Parâmetros numéricos | Quantidades, orçamento, sementes, tolerâncias e timeout | Calibração no piloto antes da avaliação final |

O estudo avaliará a detecção de falhas introduzidas na implementação, sob um contrato conhecido. A simulação ideal permite essa avaliação. Incluir ruído físico exigiria modelos e critérios próprios, sem ser necessário para responder à pergunta neste recorte. Por isso, a avaliação principal dispensa a injeção de ruído prevista como possibilidade nas anotações da reunião de 02/09/2026. Os resultados não permitirão avaliar a robustez em dispositivos ruidosos.

## Objetivo e perguntas de avaliação

A pesquisa parte da pergunta: **quão eficazes são diferentes estratégias de teste de software para detectar falhas na interface de codificação entre componentes clássicos e quânticos de aplicações híbridas de QML?**

Propõe-se um experimento controlado em simulador, com falhas introduzidas deliberadamente. Serão comparadas três suítes quanto à detecção de mutantes e ao custo de execução, por encoder, dimensão e categoria de defeito.

A avaliação buscará responder às seguintes perguntas:

1. Qual proporção de mutantes elegíveis cada suíte detecta sob o orçamento estabelecido?
2. Quais categorias de defeito são detectadas ou permanecem sem detecção em cada encoder?
3. Qual é o custo observado e quanta variação decorre da geração aleatória de entradas?
4. As suítes produzem reprovações indevidas nas implementações de referência ou nos controles equivalentes?

A comparação não parte de uma expectativa de superioridade entre as suítes. Como cada suíte reúne uma forma de gerar entradas e um oráculo, as diferenças observadas não permitirão isolar o efeito de cada componente. Treinamento, acurácia de modelos completos de QML e vantagem quântica ficam fora do escopo.

## Contratos dos encoders

### Formato e ordem dos dados

O protocolo prevê a aceitação de sequências numéricas unidimensionais, como listas e tuplas, e arrays NumPy de tipos compatíveis com a implementação. Basis aceitará valores exatamente iguais a zero ou um, representados por inteiros, booleanos ou números de ponto flutuante. `False` e `True` corresponderão, respectivamente, aos bits zero e um. Valores próximos, como `0.999`, serão rejeitados, sem arredondamento ou limiarização para produzir um bit válido. Angle e Amplitude aceitarão números reais inteiros ou de ponto flutuante e rejeitarão booleanos quando esse tipo ainda for identificável na entrada recebida. Vetores de strings e números complexos serão rejeitados pelos três encoders. A exclusão de entradas complexas é uma delimitação deste estudo, sobretudo para Amplitude; os vetores de estado da biblioteca continuarão a utilizar amplitudes complexas.

A validação considerará a representação recebida pelo encoder: `[True, 1.0]` ainda contém um booleano identificável, enquanto `np.array([True, 1.0])` já contém valores de ponto flutuante após a conversão feita pelo chamador. Cada execução registrará a dimensão solicitada. A avaliação ficará restrita às grades de tamanhos definidas, sem permitir conclusões sobre tamanhos maiores.

As implementações originais e os mutantes receberão uma entrada clássica e devolverão um circuito sem medições. O executor converterá o circuito em vetor de estado ideal. Cada encoder fará sua própria validação e seu pré-processamento; as referências analíticas serão calculadas fora dele.

A primeira característica corresponderá ao primeiro fator escrito no ket, conforme a convenção matemática do referencial. Como as strings do Qiskit exibem o qubit de maior índice à esquerda, a característica de índice `i` será associada ao qubit `n - 1 - i`. Assim, a entrada Basis `(1, 0)` corresponderá a `|10⟩`. A implementação seguirá essa convenção de ordenação, baseada na documentação do Qiskit [6].

### Basis Encoding

Para `b = (b₀, …, bₙ₋₁)`, cada valor deve ser exatamente zero ou um, e o tamanho deve ser positivo. Os bits serão fornecidos diretamente, sem discretização de atributos ou binarização prévia. As representações `True`, `1` e `1.0` corresponderão ao mesmo bit lógico, assim como `False`, `0` e `0.0`. Essa aceitação de representações não introduzirá conversão de inteiros gerais em cadeias binárias: cada componente do vetor deverá representar individualmente um bit. O estado esperado é:

`E_B(b) = |b₀⟩ ⊗ … ⊗ |bₙ₋₁⟩`.

Partindo do estado zero, a preparação aplica X ao qubit `n - 1 - i` quando `bᵢ = 1`. No vetor de estado, a única amplitude não nula fica no índice `j = Σᵢ bᵢ 2^(n-1-i)`. O piloto utilizará `n ∈ {1, 2, 3, 4}`.

### Angle Encoding

Cada componente da entrada já representará um ângulo em radianos. A interface aceitará valores reais finitos cuja conversão para `float64` permaneça finita, inclusive valores fora de `[-π, π]`. A transformação clássica será a identidade, `s(x) = x`; assim, não haverá conversão de graus, normalização de atributos, ajuste de escala com dados de treinamento ou redução modular dos ângulos. Os cálculos estarão sujeitos à precisão numérica registrada no experimento. O encoder aplicará uma RY por característica, sem portas de emaranhamento:

`E_A(θ) = ⊗ᵢ [cos(θᵢ/2)|0⟩ + sin(θᵢ/2)|1⟩]`, na ordem `i = 0, …, n - 1`.

A comparação entre S1, S2 e S3 utilizará o intervalo fechado `[-π, π]` como faixa experimental, incluindo os extremos. Essa escolha delimitará as entradas da campanha e o alcance dos resultados, sem restringir o domínio da interface. Valores finitos fora dessa faixa continuarão válidos para o encoder e poderão integrar verificações complementares de contrato, relatadas separadamente da comparação. O piloto utilizará `n ∈ {1, 2, 3, 4}`.

Na parametrização `cos(x)|0⟩ + sin(x)|1⟩` apresentada por Weigold et al., o ângulo de RY seria `2x` [1]. Essa distinção será mantida na implementação da fórmula acima.

### Amplitude Encoding

A entrada será um vetor real finito `x`, de dimensão `d ≥ 2`, com pelo menos uma componente não nula. Componentes negativas são permitidas. O encoder normalizará internamente e preencherá com zeros no final até a dimensão `2ⁿ`, sendo `n = ceil(log₂ d)`:

`E_M(x) = Σⱼ (x̃ⱼ / ||x̃||₂)|j⟩`.

A componente `xⱼ` corresponde ao índice `j` da base computacional; os índices de preenchimento terão amplitude zero. O piloto utilizará `d ∈ {2, 3, 4, 5, 8, 9, 16}`, correspondendo a no máximo quatro qubits.

O contrato admite vetores reais não nulos, mas a implementação terá precisão numérica finita, que deverá ser registrada. Propõe-se gerar os casos aleatórios usuais em `[-1, 1]^d`, além de casos determinísticos como `(3, 4)` e transformações de escala. O intervalo define o suporte principal do gerador, sem restringir o contrato. O piloto incluirá verificações delimitadas de valores extremos e próximos dos limites de representação; elas não demonstrarão cobertura de todos os reais representáveis.

O vetor nulo será rejeitado. Entradas de norma pequena só poderão ser rejeitadas se um limiar de admissibilidade estiver definido no contrato. A normalização deverá evitar overflow e underflow desnecessários. O oráculo independente usará outra rotina de normalização.

### Verificação dos contratos de entrada

A verificação dos contratos incluirá formatos inadequados, arrays multidimensionais, entradas vazias, tipos não aceitos e componentes não finitas. Também serão examinados valores diferentes de zero e um em Basis e vetores nulos ou com dimensão inferior a dois em Amplitude. Na interface dos encoders, a rejeição utilizará `TypeError` para incompatibilidades de tipo e `ValueError` para violações de forma, tamanho ou valor, conforme a condição identificada pela validação. Em Angle e Amplitude, valores reais cuja conversão para `float64` produza valores não finitos também serão rejeitados por `ValueError`. Quando uma entrada violar múltiplas condições, prevalecerá a primeira verificação executada. As condições verificadas e as exceções esperadas serão documentadas e conferidas antes da coleta. Uma exceção arbitrária em outra etapa do sistema não será tomada como cumprimento desse contrato. Essa política se refere à interface dos encoders; oráculos e outros auxiliares possuem validações próprias.

Cada caso inválido registrará a condição exercitada e o tipo de exceção esperado. A aprovação exigirá a rejeição especificada para esse caso; a ausência de rejeição ou uma exceção de tipo diferente será registrada como divergência do contrato. A precedência das verificações também será documentada nos casos que violarem múltiplas condições.

Serão registradas tanto a aceitação de entradas proibidas quanto a rejeição de entradas válidas. Essa verificação será comum às três suítes e relatada separadamente da comparação principal, que usará entradas válidas. As relações metamórficas só serão aplicadas quando suas precondições forem atendidas. Uma exceção esperada para entrada inválida não contará como detecção em entrada válida.

As verificações comuns de contrato também incluirão casos válidos que deverão ser aceitos: representações booleanas e de ponto flutuante exatas de bits em Basis e ângulos finitos fora de `[-π, π]` em Angle. Esses casos serão identificados separadamente dos casos inválidos e dos resultados da comparação principal. Já a rejeição indevida de uma entrada válida pertencente ao domínio experimental da configuração avaliada poderá caracterizar um defeito do corpus principal.

## Ambiente e referência independente

Qiskit construirá os circuitos e fornecerá seus vetores de estado. Recomenda-se usar NumPy para calcular as referências analíticas e gerar entradas, e pytest para organizar as verificações [6–8]. O controlador dos experimentos registrará o resultado de cada caso e continuará a suíte após a primeira reprovação.

O vetor de estado é obtido da primeira coluna de `qiskit.quantum_info.Operator`, após verificar unitariedade, sem backend de hardware, credenciais de nuvem ou amostragem por shots. A matriz completa tem `4**n` elementos, e esse custo faz parte da observação medida. O contrato compara somente o estado preparado a partir de zero, não o operador inteiro com uma referência. QuCheck, MorphQ e QMutPy não são dependências obrigatórias; seus artigos fundamentam o desenho do estudo.

A compatibilidade entre as versões de Python, Qiskit, NumPy e pytest será verificada antes do piloto, quando serão fixadas as versões exatas. As documentações foram consultadas em 02/10/2026. Também será registrada a versão efetivamente usada, pois as páginas de documentação podem mudar.

O ambiente local consultado nessa data possui Apple M5, 16 GiB de memória e macOS em arquitetura arm64. Essas especificações apoiam a avaliação inicial de viabilidade, mas o custo efetivo será medido no piloto. Um vetor de estado de quatro qubits possui 16 amplitudes; o consumo total também inclui bibliotecas, circuitos, casos e mutantes. A execução será inicialmente local, sem exigir GPU ou computador quântico.

As implementações originais serão verificadas antes da comparação. O oráculo calculará o estado esperado diretamente pelas fórmulas, sem chamar o encoder, seus validadores ou seus auxiliares de normalização e mapeamento. Casos pequenos, calculados manualmente, servirão para conferir as referências e a ordem dos índices. Todas as suítes ainda dependerão da correção do simulador e da biblioteca numérica.

## Observação e decisão dos testes

Será observado o estado preparado a partir de `|0⟩^⊗n`. O contrato não exige que o operador de preparação seja equivalente em todos os possíveis estados quânticos de entrada.

Antes de calcular a fidelidade, os testes verificarão a dimensão, a finitude e a norma do estado. Para dois estados puros normalizados, será usado o critério `F = |⟨ψ_esperado|ψ_obtido⟩|²`, com aprovação quando `1 - F ≤ ε_F`. A norma terá uma tolerância própria, `ε_norma`. A documentação do Qiskit apresenta essa convenção de fidelidade e a equivalência por fase global [6].

As tolerâncias serão calibradas com implementações corretas e controles equivalentes, antes de fixar os parâmetros da avaliação. A margem numérica será documentada. Não haverá ajustes para eliminar reprovações de mutantes, e diferenças abaixo da resolução escolhida não receberão interpretação física.

Para um circuito e uma entrada fixos, a observação será determinística, sujeita à precisão da aritmética numérica. A aleatoriedade virá da geração de entradas. A avaliação dispensará shots, bases de medição físicas e testes estatísticos de distribuições de medições.

## Corpus de entradas

Propõe-se combinar casos estruturados e valores gerados. O manifesto de configuração registrará as classes, a distribuição, as proporções, a ordem e a quantidade de casos. As proporções serão fixadas no piloto; a distribuição não será alterada após a inspeção dos resultados finais.

| Encoder | Casos estruturados | Geração proposta |
| --- | --- | --- |
| Basis | Todos zero; todos um; um único bit um em cada posição; padrões alternados e assimétricos | Vetores binários; registrar repetições e quantidade de entradas distintas |
| Angle | Zero, `±π/2`, `±π`; componentes distintas e vizinhanças internas dos extremos da faixa experimental | Mistura declarada de casos estruturados e amostragem uniforme em `[-π, π]`, faixa adotada para a comparação |
| Amplitude | Vetores com uma componente não nula; componentes distintas; sinais mistos; vetores esparsos; diferentes normas; dimensões com e sem preenchimento | Mistura declarada de padrões estruturados e componentes uniformes em `[-1, 1]`; reamostrar vetor nulo e registrar descartes |

Em Angle, essas classes examinarão sinal, escala, eixo de rotação, posição e comportamento nos extremos da faixa experimental. As entradas de origem de S1, S2 e S3 permanecerão em `[-π, π]`; as transformações de S3 também preservarão essa faixa. Verificações complementares fora dela serão registradas separadamente e não integrarão os scores ou o orçamento da comparação principal.

O domínio lógico de Basis contém apenas `2ⁿ` cadeias de bits: na grade inicial, são de duas a dezesseis possibilidades por tamanho. As representações booleanas, inteiras ou de ponto flutuante de uma mesma cadeia não serão contadas como novas entradas lógicas na comparação; sua aceitação será examinada nas verificações comuns de contrato.

O desenvolvimento e o piloto usarão sementes distintas das usadas na avaliação final. As entradas efetivas também serão salvas, pois a semente, sozinha, não garante a reprodução entre versões de bibliotecas. S2 e S3 compartilharão os fluxos de entradas de origem, respeitando os diferentes custos por caso.

## Três suítes comparadas

### S1 Exemplos explícitos

A suíte usará uma lista finita de entradas com referência conhecida, construída antes da avaliação final. Os estados serão comparados com referências analíticas ou conferidas manualmente. A lista e sua ordem estarão disponíveis no repositório.

S1 não receberá entradas aleatórias para completar o orçamento. Como a lista será fixa, executá-la com diferentes sementes não produzirá repetições estatisticamente independentes.

### S2 Propriedades diretas com geração de entradas

A suíte gerará entradas válidas e verificará se o estado obtido corresponde ao contrato, além de conferir as condições comuns de dimensão e validade. Basis usará a localização da amplitude unitária; Angle, o produto dos fatores trigonométricos; Amplitude, as componentes normalizadas e os zeros de preenchimento.

A propriedade será parametrizada pelas entradas geradas e verificará mais do que a norma unitária, que também pode ser satisfeita por encoders incorretos. S1 e S2 usarão as mesmas convenções nas fórmulas de referência; sua comparação examinará principalmente a seleção de entradas.

### S3 Relações metamórficas

A suíte usará pares de entradas e comparará a segunda saída com uma transformação matematicamente conhecida da primeira. As relações abaixo foram **derivadas para os contratos deste TCC e são propostas para avaliação**; elas não são resultados experimentais dos artigos.

| Encoder | Transformação da entrada | Relação esperada e precondição |
| --- | --- | --- |
| Basis | Inverter o bit `i` | Aplicar X ao fator correspondente, qubit `n - 1 - i` |
| Basis | Trocar duas posições | Permutar os mesmos fatores do estado; exige ao menos duas posições |
| Angle | Negar `θᵢ`, preservando a faixa experimental `[-π, π]` | Aplicar Z ao fator correspondente |
| Angle | Somar `δ` a `θᵢ` | Aplicar RY(`δ`) ao fator correspondente; manter `θᵢ + δ` na faixa experimental `[-π, π]` |
| Amplitude | Multiplicar por `c > 0` | Mesmo estado; propõem-se fatores moderados, como `1/2` e `2` |
| Amplitude | Permutar componentes | Permutar as amplitudes nos primeiros `d` índices, mantendo os índices de preenchimento fixos |

Para entradas de origem com `θᵢ ∈ [-π, π]`, a regra proposta para o deslocamento angular na campanha é usar `δ = π/2` quando `θᵢ ≤ π/2`, e `δ = -π/2` caso contrário. Essa escolha mantém o ângulo transformado na faixa experimental `[-π, π]`. A relação decorre da composição das rotações em torno do mesmo eixo; sua validade matemática não estabelece uma restrição adicional ao domínio da interface. O manifesto fixará os índices escolhidos e a alternância entre as relações.

Um ângulo finito fora dessa faixa poderá ser válido para a interface, embora não pertença à configuração da relação adotada na campanha. A classificação como relação não aplicável será distinguida de uma rejeição contratual pelo encoder ou de uma reprovação do teste.

As transformações esperadas serão implementadas fora do código sob teste. Em Amplitude, a permutação das componentes de entrada exigirá a permutação correspondente das amplitudes. Uma permutação arbitrária de componentes não se reduz, em geral, a uma permutação de qubits. As comparações entre estados respeitarão a equivalência por fase global.

As relações têm limites conhecidos. A invariância por escala aceita um encoder constante, e a negação angular pode aceitar uma escala angular errada. Usar a segunda relação de cada família acrescenta uma verificação, sem provar a correção do encoder. Por exemplo, o mutante de Amplitude `E'(x) = |x| / ||x||₂`, que remove os sinais das componentes, satisfaz tanto a escala positiva quanto a permutação. Deduz-se dessas relações que S3 não detectará esse defeito, mesmo com um orçamento maior. Sua sobrevivência não poderá, portanto, ser atribuída apenas à amostragem. A análise dos sobreviventes deverá considerar os limites das relações usadas.

QuCheck trata propriedades relacionais como uma forma de PBT, e MorphQ apresenta transformações com precondições [2, 3]. Os nomes S1–S3 designam as configurações comparadas neste estudo, sem pressupor que pertençam a categorias conceituais disjuntas. O escopo principal não incluirá uma quarta suíte combinada.

## Modelo de falhas e mutantes

Cada mutante conterá um defeito deliberado, introduzido por uma pequena alteração no código do encoder. O oráculo e o gerador permanecerão intactos. A tabela apresenta as categorias candidatas; o catálogo será definido no piloto.

| Encoder | Categorias candidatas |
| --- | --- |
| Basis | Omitir X; aplicar X ao qubit errado; inverter associação de posições; descartar componente |
| Angle | Omitir rotação; trocar eixo; alterar sinal ou fator do ângulo; associar característica ao qubit errado; converter unidade indevidamente |
| Amplitude | Permutar índices; descartar componente; preencher incorretamente; alterar normalização; remover sinal ou alterar sinal relativo |
| Interface clássica | Aceitar formato ou valor proibido; rejeitar entrada válida; inferir dimensão incorretamente |

A faixa experimental de Angle limitará as entradas fornecidas pelas suítes, mas não os parâmetros internos produzidos pelos defeitos. Um mutante que substitua uma rotação de parâmetro `θᵢ` por outra de parâmetro `2θᵢ` poderá produzir um ângulo fora de `[-π, π]`. Esse comportamento será avaliado em relação ao estado especificado para a entrada original, sem rejeição motivada exclusivamente pela saída do parâmetro dessa faixa. Eventuais exceções serão registradas conforme o protocolo de execução.

A avaliação terá dois corpora, com contagens separadas. O principal reunirá apenas os defeitos cuja não equivalência possa ser demonstrada por alguma entrada válida pertencente ao domínio experimental da configuração avaliada. Em Angle, a testemunha da campanha principal deverá pertencer a `[-π, π]`; uma divergência demonstrada apenas fora dessa faixa será evidência sobre o contrato geral da interface, sem estabelecer a elegibilidade do mutante para essa comparação. Os defeitos que se manifestem apenas na aceitação de entradas proibidas formarão o corpus de contratos e ficarão fora do denominador principal. Já a rejeição indevida de uma entrada válida pertencente ao domínio experimental da configuração avaliada poderá ser detectada na comparação principal.

A equivalência será examinada no domínio experimental e na dimensão considerados, distinguindo-se essa classificação de uma eventual equivalência em todo o domínio da interface.

O catálogo de mutantes registrará identificador, encoder, tamanho, categoria, alteração, localização, condição de ativação e justificativa. Cada registro indicará se reproduz um defeito real documentado ou se adapta uma categoria da literatura. A taxonomia de falhas híbridas ajudará a justificar as escolhas, sem estabelecer a frequência desses defeitos em encoders [5].

As regras de seleção e a quantidade por categoria serão fixadas antes da avaliação final. As contagens poderão diferir, pois nem toda categoria se aplica a todos os encoders e tamanhos. A distribuição do corpus acompanhará os resultados agregados, para tornar essas diferenças visíveis.

Os mutantes serão classificados da seguinte forma:

- **Inválido ou incompetente:** um erro na construção ou importação da mutação impede o experimento. Será excluído, com registro do motivo.
- **Equivalente comprovado:** preserva o comportamento do contrato no domínio experimental e na dimensão considerados. Ficará fora do denominador de detecção e poderá servir como controle; essa classificação não afirma equivalência em todo o domínio da interface.
- **Duplicado comprovado:** transforma toda entrada do estrato da mesma forma que outro mutante elegível identificado. Ficará fora do denominador, com prova e referência ao representante, sem ser confundido com equivalência ao original.
- **Não equivalente demonstrado:** há pelo menos uma entrada válida pertencente ao domínio experimental da configuração e uma justificativa independente que revela a diferença. A entrada testemunha não será acrescentada automaticamente às suítes finais.
- **Equivalência não resolvida:** ficará em uma lista separada, fora do corpus principal, até que sua situação seja esclarecida. Sobreviver às suítes comparadas não será critério para essa classificação.
- **Não exercitado:** não foi ativado pela suíte, mas permanecerá no denominador.
- **Exceção em entrada válida:** pode indicar a detecção de um mutante válido no domínio experimental da configuração; não basta para classificá-lo como incompetente e excluí-lo.
- **Timeout ou falha de infraestrutura:** será registrado separadamente, sem contar automaticamente como detecção semântica.

Alterações que introduzam apenas uma fase global são equivalentes para o contrato de estado preparado. Multiplicar todo o vetor de Amplitude por `-1`, por exemplo, preserva o estado físico. Se a biblioteca desfizer uma alteração na normalização, a classificação deverá considerar esse efeito real.

A classificação dos mutantes e a separação entre asserções e exceções seguem cuidados discutidos por Fortunato et al. [4]. A fórmula de avaliação adotada, porém, é uma escolha deste protocolo.

## Orçamento e execução

O orçamento principal será um teto `B` de chamadas ao encoder para cada combinação de encoder, dimensão, mutante, suíte e repetição. Uma chamada com a entrada de origem e outra com a entrada transformada consumirão duas unidades. Não haverá reutilização de estados entre estratégias sem contabilizar as chamadas. O tempo para construir a referência e avaliar a relação entrará na cronometragem da suíte, embora essas tarefas não contem como chamadas ao encoder.

O piloto definirá tetos pequenos, compatíveis com o número de exemplos disponíveis. As três suítes terão o mesmo teto em cada estrato. Serão informadas as chamadas efetivas, os pares completos e as entradas distintas, junto aos resultados de eficácia. Se a lista de S1 terminar antes de atingir o teto, não será repetida para simular maior diversidade. A comparação por prefixos do orçamento só usará verificações completas.

Basis possui apenas `2ⁿ` entradas lógicas por tamanho. Representações booleanas, inteiras ou de ponto flutuante da mesma cadeia não ampliarão essa contagem. Nos tamanhos propostos, enumerá-las pode saturar a detecção. Esse efeito de teto será registrado; os resultados não motivarão a retirada de casos para produzir diferenças entre as suítes.

As suítes usarão os mesmos mutantes e condições. Todas serão executadas até o fim, mesmo após uma detecção, para permitir a comparação do custo completo. O índice da primeira detecção também poderá ser registrado. A ordem das suítes será alternada ou aleatorizada de forma reproduzível para reduzir os efeitos de aquecimento e carga da máquina. A avaliação não exigirá execução paralela.

Se um teste ou o ambiente falhar, a coleta afetada será interrompida até a correção, que deverá ser registrada. Se a correção mudar o protocolo ou o significado dos resultados já coletados, os estratos afetados serão executados novamente.

## Métricas e análise

Para cada encoder e dimensão, `M` representa os candidatos à comparação principal, sem o corpus complementar de contratos; `I`, os inválidos; `E`, os equivalentes comprovados no domínio experimental; e `U`, os ainda não qualificados. O conjunto elegível será `A = M \ (I ∪ E ∪ U)`, formado pelos mutantes válidos cuja não equivalência foi demonstrada no domínio experimental da configuração. Se `K_s,r` é o conjunto de elegíveis detectados pela suíte `s` na repetição `r`, o score de mutação será:

`MS_s,r = |K_s,r| / |A|`, quando o denominador for diferente de zero.

As suítes terão o mesmo denominador. Um mutante poderá ser detectado por asserção ou por exceção inesperada em entrada válida pertencente ao domínio experimental da configuração. A detecção total será apresentada separadamente da detecção com evidência de violação em um estado retornado. Essa distinção impedirá que um grande número de exceções seja interpretado como eficácia contra falhas silenciosas. Se houver mais de um modo de detecção, o mutante contará uma única vez no total, mas poderá aparecer em mais de uma contagem por modo.

Os mutantes não exercitados permanecerão no denominador. Inválidos, equivalentes e não qualificados serão contados, com justificativa para cada exclusão. A triagem será independente das três suítes e ficará definida antes da avaliação final. Mutantes elegíveis que excedam o timeout também permanecerão no denominador; sem uma detecção válida, serão marcados como inconclusivos. Uma detecção anterior ao timeout continuará contando, mas a execução e seu custo ficarão registrados como incompletos. Essas contagens acompanharão o score.

Propõem-se as seguintes métricas e formas de apresentação:

| Medida | Forma de apresentação |
| --- | --- |
| Detecção | Mortos e elegíveis por suíte, encoder, tamanho e categoria; scores correspondentes |
| Detecção semântica e exceções | Contagens e interseções dos modos de detecção |
| Falsos positivos | Por suíte e configuração, número de execuções que reprovam controles corretos dividido pelo número de execuções sobre esses controles; informar orçamento e controles usados |
| Custo | Tempo completo de execução, chamadas ao encoder e entradas distintas |
| Variação | Distribuição dos scores por semente nas suítes com geração aleatória |
| Complementaridade | Matriz dos mutantes detectados por cada suíte, sem executar um novo braço combinado |

A análise priorizará encoder e categoria. Um score global poderá ser apresentado como medida secundária, acompanhado da composição do corpus. Esse agregado não representará a frequência das falhas reais na população.

S2 e S3 serão comparadas em repetições com fluxos de sementes correspondentes. Serão apresentadas as diferenças pareadas de score e estatísticas descritivas, como mediana e intervalo interquartil. S1 servirá como referência fixa: repeti-la para medir tempo não produzirá novas observações independentes de eficácia. Tampouco serão tratados como defeitos independentes os casos de teste individuais ou as diferentes execuções do mesmo mutante.

A análise exploratória priorizará o tamanho das diferenças e a estabilidade entre sementes, sem pretender estabelecer uma superioridade universal. Testes de significância não serão obrigatórios. Se houver repetições suficientes, poderão ser estimados intervalos de confiança por reamostragem de repetições pareadas, condicionados ao corpus fixo. O método, o número de repetições e o eventual nível de confiança serão definidos antes da avaliação final. Esses procedimentos não tornarão os mutantes selecionados representativos de todos os defeitos possíveis.

## Piloto e congelamento do protocolo

O piloto servirá para validar as implementações e as referências, estimar o custo, conferir a aplicabilidade dos mutantes e definir os parâmetros numéricos. Seus resultados serão apresentados separadamente da comparação final.

| Parâmetro | Critério para encerramento da calibração |
| --- | --- |
| Versões e ambiente | Dependências compatíveis e registradas; instruções de reprodução verificadas |
| Implementações e oráculos | Casos calculados manualmente e propriedades básicas conferidos; convenção de índices validada |
| Contratos de entrada | Casos válidos e inválidos identificados separadamente; aceitação, condições de rejeição, precedência das validações e exceções esperadas por caso conferidas |
| Tolerâncias | Controles corretos e equivalentes aprovados com margem numérica justificada |
| Corpus de entradas | Classes, distribuições, proporções, lista de S1 e regras de transformação documentadas; faixa experimental de Angle preservada nas origens e transformações |
| Mutantes | Catálogo, validade, equivalência conhecida no domínio experimental, testemunhas nesse domínio, regras de seleção e distribuição por categoria registrados |
| Orçamento e repetições | Estimativa do tempo completo compatível com o cronograma; quantidade de casos e sementes congelada |
| Timeout | Limite escolhido a partir do custo observado, igual entre condições comparáveis |
| Análise | Denominadores, agregações e procedimento de incerteza registrados antes dos resultados finais |

Os ajustes feitos no piloto deverão atender a necessidades de correção, viabilidade e cobertura das categorias declaradas. Seus resultados não serão usados para selecionar apenas defeitos favoráveis a uma suíte. O relatório registrará as mudanças e seus motivos.

Antes da avaliação final, será salvo um manifesto com os valores definitivos, as sementes, as versões, o corpus e a revisão do código. No planejamento de 02/10, ainda faltava calibrar esses parâmetros e definir o catálogo de mutantes. O escopo central já dispensava novas escolhas de dataset ou hardware.

## Reprodutibilidade e ameaças à validade

Cada registro conterá encoder, tamanho, suíte, identificador do mutante, categoria, semente, entrada efetiva, transformação quando houver, critério de aprovação, valor observado, resultado, modo de detecção, custo e eventual erro. Serão preservados os resultados brutos, os scripts de agregação, as configurações e as versões.

A monografia deverá discutir os seguintes limites:

- Uma implementação por família e circuitos pequenos restringem a generalização.
- Os resultados estarão restritos aos contratos, às faixas de entrada e aos tamanhos avaliados. Em Angle, a comparação em `[-π, π]` não demonstrará eficácia das suítes em todo o domínio finito aceito pela interface.
- Dados sintéticos e mutantes escolhidos não estimam prevalência ou detecção de todas as falhas reais.
- Compartilhar simulador e infraestrutura pode introduzir erros comuns; referências analíticas independentes reduzem parte desse risco, sem eliminá-lo.
- Suítes completas variam em geração e oráculo; uma diferença observada não identifica, isoladamente, a contribuição causal de cada componente.
- Observação do estado completo em simulador oferece informações que não estão diretamente disponíveis em hardware.
- Tolerâncias, orçamento, exclusões e equivalência não resolvida podem alterar os scores.
- Saturação de Basis e propriedades metamórficas pouco restritivas podem limitar as diferenças observadas.
- Um resultado sem diferença ou com mutantes sobreviventes é um resultado válido do protocolo; não justifica alterar retrospectivamente os critérios.

## Cronograma previsto em 02/10 para conclusão até 18 de outubro

O planejamento de 02/10 previa que a redação e a revisão bibliográfica avançassem em paralelo à implementação. O cronograma abaixo registra essa proposta de organização; não decorreu de uma estimativa medida da disponibilidade da equipe nem comprova que as entregas tenham sido realizadas.

| Período de 2026 | Entrega planejada |
| --- | --- |
| 02 a 03 de outubro | Definir protocolo, contratos, ambiente e organização das tarefas |
| 04 a 06 de outubro | Implementar encoders, referências, três suítes e mutantes; validar casos pequenos |
| 07 de outubro | Concluir piloto, registrar parâmetros e congelar a avaliação |
| 08 a 10 de outubro | Executar avaliação final, conferir registros e produzir tabelas |
| 11 a 13 de outubro | Analisar resultados, limitações e discussão; integrar metodologia |
| 14 a 16 de outubro | Concluir texto, referências, formatação e revisão integral |
| 17 a 18 de outubro | Reservar para correções finais e entrega |

O plano previa registrar uma redução justificada de dimensões ou do corpus antes da avaliação final caso o piloto indicasse inviabilidade. Dificuldades de implementação não deveriam levar à inclusão de dados reais, hardware, ruído ou novos braços experimentais.

## Fontes e função no protocolo

As páginas indicadas referem-se aos PDFs locais, com indicação da paginação editorial quando houver diferença. O [inventário do acervo](articles/inventario_referencial_teorico.json) registra os documentos e suas versões.

1. **Weigold et al. (2021), Encoding patterns for quantum algorithms.** Seção 3.3, especialmente p. 146, PDF p. 6: famílias de encoding e parametrização de Angle. [Artigo original](articles/Encoding%20patterns%20for%20quantum%20algorithms/Encoding%20patterns%20for%20quantum%20algorithms.pdf).
2. **Pontolillo, Mousavi e Grzesiuk (2026), QuCheck.** PDF pp. 7–11, 13–16 e 29: propriedades, geração, oráculos, comparação e limitações. Os resultados e parâmetros do artigo não são transferidos como resultados ou parâmetros obrigatórios deste TCC. [Artigo original](articles/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit/QuCheck%20-%20A%20Property-based%20Testing%20Framework%20for%20Quantum%20Programs%20in%20Qiskit.pdf).
3. **Paltenghi e Pradel (2023), MorphQ.** PDF dos autores, pp. 3–6 e 8–10: relações e precondições; limites da transferência de testes de plataforma para encoders. [Artigo original](articles/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform/MorphQ%20-%20Metamorphic%20Testing%20of%20the%20Qiskit%20Quantum%20Computing%20Platform.pdf).
4. **Fortunato, Campos e Abreu (2022), Mutation Testing of Quantum Programs.** PDF pp. 3–6, 8 e 11–12: operadores, classificação, contagem, timeout e modos de detecção. [Artigo original](articles/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit/Mutation%20Testing%20of%20Quantum%20Programs%20-%20A%20Case%20Study%20With%20Qiskit.pdf).
5. **Bensoussan, Jahangirova e Mousavi (2026), A Taxonomy of Real Faults for Hybrid Quantum-Classical Software Architectures.** PDF pp. 18–19 e 25–27: categorias e justificativa de modelos de falhas, com limites de representatividade. [Artigo original](articles/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures/A%20Taxonomy%20of%20Real%20Faults%20for%20Hybrid%20Quantum-Classical%20Software%20Architectures.pdf).
6. **IBM, documentação oficial do Qiskit**, consultada em 02/10/2026: [Statevector](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.quantum_info.Statevector), [state_fidelity](https://quantum.cloud.ibm.com/docs/en/api/qiskit/quantum_info#state_fidelity) e [ordenação de bits](https://quantum.cloud.ibm.com/docs/en/guides/bit-ordering). Sustenta capacidades e convenções da ferramenta; não valida a implementação do TCC.
7. **NumPy, documentação oficial**, consultada em 02/10/2026: [geração aleatória](https://numpy.org/doc/stable/reference/random/generator.html). Fundamenta o mecanismo proposto para gerar entradas, a complementar com versão e dados efetivos.
8. **pytest, documentação oficial**, consultada em 02/10/2026: [introdução e execução de testes](https://docs.pytest.org/en/stable/getting-started.html). Fundamenta a escolha do executor de verificações.

O [guia de fundamentação](pesquisa_fundamentacao.md) e o referencial já redigido registram a etapa em que as escolhas experimentais ainda estavam abertas. Este protocolo documenta as decisões e propostas de 02/10/2026, com a revisão dos contratos e de suas consequências experimentais em 21/10/2026; os materiais anteriores preservam o contexto em que foram escritos.
