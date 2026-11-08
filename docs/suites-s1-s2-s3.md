# Suítes S1, S2 e S3 — avaliação dos encoders

## Finalidades e implementações

`qml_encoding.qualification` verifica a preparação dos encoders e as testemunhas
do catálogo semântico. `qml_encoding.mutation_qualification` determina a
elegibilidade de cada mutante em cada dimensão, com entradas próprias e referências
matemáticas independentes. As suítes medem detecção em seus próprios casos. Uma
qualificação de testemunha não é um resultado de S1, S2 ou S3.

`qml_encoding.campaign` materializa os planos, aplica orçamento e registra a
execução comparativa. O [protocolo](metodologia_experimental.md) e o
[guia da campanha](campanha_experimental.md) definem a interpretação dos resultados.
Os testes automatizados do repositório validam o mecanismo; as conclusões empíricas
devem apontar para uma execução completa, com manifesto e dados brutos.

S1 e S2 usam `expected_basis`, `expected_angle` e `expected_amplitude`, de
`oracles.py`. Esses oráculos são independentes da construção dos encoders. S3
calcula a previsão a partir do estado observado da origem e da transformação
matemática da relação. As três usam observação de estado ideal e fidelidade
invariante a fase global, com verificações comuns em `suites/common.py`.

## S1 — casos fixos por estrato

`S1_CASES` contém **69 casos**, definidos por regras finitas a partir dos contratos.
A grade principal é Basis/Angle `n ∈ {1,2,3,4}` e Amplitude
`d ∈ {2,3,4,5,8,9,16}`. Todos os estratos dessa grade têm casos fixos:

| Encoder | Classes fixas | Quantidade |
| --- | --- | ---: |
| Basis | Todos zero, todos um, primeira posição ativa e última posição ativa. Em n=1 há somente as duas entradas distintas possíveis. | 14 |
| Angle | Zero, fronteiras −π/+π, rotação notável esparsa, magnitudes ordenadas com sinais alternados. | 20 |
| Amplitude | Componente unitária, extremos esparsos com sinais mistos, componentes ordenadas com sinais mistos, escala grande igual e escala pequena ordenada. | 35 |

A lista é independente das testemunhas do catálogo. Em Basis, primeira e última
posições ativas fornecem casos assimétricos para `n>1`; o padrão palindrômico
`(1,0,1)` não é usado como evidência de assimetria. `class_label` e `note`
registram a classe e a justificativa de cada caso.

A grade principal é menor que o domínio completo da interface. Os limites de
cinco características em Basis/Angle e 32 em Amplitude permanecem exercitados
pela qualificação complementar. `run_s1()` executa a lista completa; o executor
da campanha aplica o teto de chamadas por estrato. Repetir a mesma lista não
produz novas observações independentes de eficácia: as repetições de S1 servem
para medir variação temporal.

## S2 — mistura estruturada e uniforme

`generate_s2_cases(seed, samples_per_size)` usa fluxos independentes por
`(semente, encoder, dimensão)`. Aumentar a quantidade preserva os prefixos e
reordenar os estratos preserva suas entradas. Os valores efetivos, a semente,
`GENERATOR_VERSION`, a classe e a revisão do código identificam o corpus.

Cada bloco de quatro amostras percorre três classes estruturadas e uma uniforme:

| Encoder | Classes estruturadas (75% por bloco completo) | Classe uniforme (25%) |
| --- | --- | --- |
| Basis | Fronteiras, bit único ativo, extremos diferentes. | Bits equiprováveis. |
| Angle | Fronteiras exatas ±π, ângulo notável esparso, magnitudes ordenadas e sinais alternados. | Valores em `[-π,π)`. |
| Amplitude | Componente única, duas componentes com sinais opostos, magnitudes ordenadas com sinais alternados. | Valores em `[-1,1)`. |

Prefixos incompletos seguem a ordem declarada em `CLASS_CYCLE_BY_ENCODER`; nesse
caso as proporções efetivas podem diferir de 75%/25% e são recuperáveis dos planos.
O vetor Amplitude inteiramente nulo é ressorteado na classe uniforme. As classes
estruturadas também produzem entradas válidas e não nulas. Escalas extremas são
tratadas por S1 e pela qualificação complementar.

A semente padrão da API exploratória é `2024`, com cinco casos por tamanho. A
campanha recebe suas sementes e quantidades do arquivo de configuração. Esse
gerador substitui o sorteio exclusivamente uniforme; as sementes antigas não
identificam as novas entradas. `run_s2()` aplica o oráculo a cada entrada gerada.

## S3 — relações e transformações parametrizadas

S3 mantém duas relações por encoder. Posições, pares e permutações são explícitos
em `evaluate_relation` e registrados em `MetamorphicResult`:

| Relação | Transformação e previsão | Condições de aplicação |
| --- | --- | --- |
| `basis_bit_flip` | Inverte o bit da posição escolhida e aplica X ao mesmo fator do estado observado. | Posição existente. |
| `basis_swap_positions` | Troca dois bits e aplica SWAP aos mesmos fatores do estado inteiro. | Posições distintas e bits diferentes; pelo menos dois bits. |
| `angle_negate` | Nega um ângulo e aplica Z ao fator correspondente. | Origem e transformação dentro da faixa da campanha. |
| `angle_bounded_shift` | Soma δ=+π/2 ou −π/2 ao ângulo escolhido e aplica RY(δ) ao mesmo fator. | Sinal de δ escolhido para preservar `[-π,π]`. |
| `amplitude_positive_scale` | Multiplica por escalar positivo e prevê o mesmo estado físico. | Escala finita positiva, sem overflow, apagamento por underflow ou perda relevante de precisão na transformação. |
| `amplitude_permute_components` | Permuta as características e as amplitudes correspondentes, mantendo os zeros de preenchimento. | Permutação válida; pelo menos duas componentes. |

Na inversão do bit de índice `i`, o peso é `w = 2^(n-1-i)` e cada amplitude
observada de índice `j` é movida para `j XOR w`. A troca de posições permuta os
bits correspondentes dos índices. Ambas preservam **todas** as amplitudes
complexas e suas fases, mesmo quando um mutante produz superposição. Escolher
a maior amplitude e reconstruir um estado de base não implementa essas relações.

A previsão Angle usa `RY(-θ)|0> = Z RY(θ)|0>` e
`RY(θ+δ) = RY(δ) RY(θ)`. A relação atua na característica selecionada. As
execuções variam posições e pares, incluindo posições internas, em vez de
restringir a transformação à primeira característica.

`run_s3()` é uma execução exploratória sem orçamento: usa S1 e um prefixo
reproduzível de S2, intercala relações por origem e varia os parâmetros. Na
campanha, `materialize_plans()` usa **as entradas de S2 já geradas**, intercaladas
com origens de S1, e alterna as relações ao longo da agenda. Os planos são
compartilhados entre referência, controles e mutantes, sem adaptação aos resultados.
O pareamento se refere às entradas compartilhadas; a quantidade efetivamente
consumida pode diferir devido ao custo de cada suíte.

Um par aplicável custa duas chamadas, origem e derivada. Uma relação não
aplicável registra `applicable=False`, `passed=None` e o motivo, sem chamar o
encoder. Ela não conta como aprovação nem como detecção. Se faltar orçamento
para completar um par, a campanha não inicia esse par.

A interface Angle aceita reais finitos fora de `[-π,π]`. A restrição usada nas
relações delimita a campanha, sem redefinir o domínio válido do encoder.

## Verificação das saídas e casos de contrato

`observe_encoded` exige `QuantumCircuit`, quantidade de qubits compatível com a
entrada, saída unitária, valores finitos e norma aceitável. Para Basis/Angle, a
dimensão esperada é `2**n`; para Amplitude, a próxima potência de dois de `d`.
Duas saídas de dimensão igualmente errada não fazem uma relação passar.
A fidelidade compara o estado correto ou a previsão relacional à saída observada,
com tolerância de infidelidade explícita, padrão `1e-10`. A tolerância de norma
continua sendo `STATE_ATOL = 1e-12`.

`EncoderExecutionError` identifica exceções produzidas ao chamar o encoder;
`InvalidOutputError` identifica violações conhecidas na saída. A campanha registra
esses modos separadamente da diferença semântica e de timeout. Falhas no oráculo
ou na infraestrutura interrompem a comparação em vez de virar detecção.

`invalid_inputs.py` contém **49 casos inválidos e 15 casos válidos complementares**.
Os inválidos exigem o tipo exato de exceção: `TypeError` para incompatibilidades
de tipo e `ValueError` para forma, tamanho ou valor, observando a precedência das
validações. Há casos com booleanos, strings, complexos, arrays mascarados,
`dtype=object`, NaN/infinito e combinação de violações.

Os casos válidos conferem aceitação e estado: tipos admitidos, booleanos em Basis,
ângulos fora da faixa experimental, escalas extremas e tamanhos máximos. Os
resultados de `run_invalid_inputs()` e `run_valid_inputs()` são qualificação
complementar e ficam fora dos escores comparativos de S1/S2/S3.

## Validação e limites da interpretação

Os testes do repositório verificam julgadores, relações, pré-condições, dimensões,
controles equivalentes e injeção efetiva de mutantes. A qualificação Basis também
é exaustiva em todas as 62 entradas de um a cinco bits. Esses testes apoiam a
confiabilidade do mecanismo, mas não substituem a coleta registrada da campanha.

S3 pode ser satisfeita por comportamentos incorretos. A escala positiva de
Amplitude é satisfeita por um encoder constante; remover sinais relativos
preserva escala positiva e permutação. Essas limitações são características das
relações escolhidas e devem aparecer na análise por mutante, família e estrato.

O catálogo é sintético, a simulação é ideal e o estado completo está acessível.
Os resultados desse recorte não demonstram desempenho em hardware, robustez a
ruído ou representatividade de todos os defeitos reais de aplicações QML.
