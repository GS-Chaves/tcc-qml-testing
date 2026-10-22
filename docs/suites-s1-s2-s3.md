# Suítes S1, S2 e S3 — avaliação dos encoders

## Separação de finalidades

`qml_encoding.qualification` verifica os encoders e as evidências do catálogo
de mutantes. As suítes deste documento permitem investigar se um conjunto
de testes percebe desvios do contrato. Qualificar uma testemunha não mede a
detecção pelas suítes: seus resultados devem permanecer separados, conforme
`encoder-contracts.md`. A integração com o controlador da campanha e a
execução do piloto continuam pendentes.

## Reaproveitamento explícito

As suítes **não duplicam** os oráculos nem as observações. Elas chamam
diretamente:

- `qml_encoding.oracles.expected_basis/expected_angle/expected_amplitude` —
  resultado matemático esperado, independente dos encoders.
- `qml_encoding.observations.logical_statevector/fidelity/validate_state` —
  extração do estado real do circuito e comparação tolerante a fase global.

Reaproveitar evita duas implementações divergentes do mesmo contrato;
o trabalho original desta parte está em S1, S2 e S3, que ainda não existiam.

## S1 — lista fixa (`s1_fixed.py`)

Doze casos fixos, ordenados e documentados (`S1_CASES`), quatro por encoder:

- Basis: entradas de um qubit, o padrão assimétrico `(1, 0, 0)` e cinco bits
  iguais a um, maior tamanho aceito pela implementação.
- Angle: zero, π, dois ângulos π/2 e três ângulos distintos com sinais mistos.
- Amplitude: um par de componentes iguais, sinais mistos com preenchimento,
  uma única componente negativa não nula e quatro componentes de magnitude
  `1e150`.

A lista não cobre os tamanhos máximos de Angle e Amplitude. O caso Basis
`(1, 0, 0)` corresponde ao índice 4 de um vetor de dimensão 8; sua inversão
produz `(0, 0, 1)`, índice 1. Ele substitui `(1, 0, 1)`, que era invariável
por inversão e não exercitava a assimetria declarada. O identificador passou
a ser `s1-basis-three-bits-index-four`, distinguindo as duas versões nos
registros. Essa correção de cobertura antecede a coleta final e não implica
que S1 detecte todo mutante.

`run_s1()` compara cada caso contra o oráculo via fidelidade (tolerância
`COMPARISON_ATOL = 1e-10`, a mesma usada em `observations.py`). O teste de
regressão da inversão de posições usa as entradas da própria lista S1;
as testemunhas do catálogo não são acrescentadas automaticamente à suíte.

## S2 — geradores reproduzíveis (`s2_generated.py`)

`generate_s2_cases(seed, samples_per_size)` usa `numpy.random.default_rng`
com um fluxo independente por encoder e tamanho, derivado da semente e de
identificadores estáveis desses estratos. Alterar a quantidade de casos ou
a ordem dos estratos não desloca os sorteios dos demais. Para uma mesma
semente e revisão do gerador, os primeiros dois casos de cada estrato são
iguais aos dois primeiros de uma geração com cinco casos. Essa propriedade
preserva o pareamento mesmo quando S2 e S3 consomem quantidades diferentes.

A semente padrão é `2024` (diferente da semente `1729` usada na
qualificação, para não confundir as duas finalidades). Os tamanhos sorteados
(`BASIS_SIZES`, `ANGLE_SIZES`, `AMPLITUDE_SIZES`) seguem a grade do piloto
definida em `docs/metodologia_experimental.md`: `{1,2,3,4}` para Basis e
Angle, `{2,3,4,5,8,9,16}` para Amplitude; os ângulos são sorteados dentro da
faixa experimental `[-π, π]`. Entradas de amplitude
todas nulas são descartadas e re-sorteadas; isso é o único descarte do
processo e não altera a quantidade final de casos. As entradas efetivamente
usadas são o próprio retorno de `generate_s2_cases`, preservado como tupla
imutável — é isso que deve ser registrado como evidência de uma execução.
O uso de fluxos por estrato altera os valores produzidos pelas sementes da
versão anterior, que compartilhava um único fluxo entre todos os estratos.
Para reproduzir uma execução, é necessário registrar a revisão do código,
a versão do NumPy, a semente, os parâmetros e as entradas efetivas; a
semente isolada não identifica o corpus.
`run_s2()` soma a comparação por fidelidade; dimensão e norma já são
verificadas dentro de `observations.validate_state`, chamado por
`evaluate_case`.

## S3 — seis relações metamórficas (`s3_metamorphic.py`)

Diferente de S1/S2, S3 não compara contra o oráculo: ela prevê o estado da
entrada **transformada** a partir do estado já observado da entrada de
**origem**, e compara essa previsão com o que o encoder realmente produziu.
As origens vêm de todo S1 e dos prefixos dos fluxos de S2 por encoder e
tamanho. Por padrão, S2 usa cinco casos por tamanho e S3 usa dois, com a
mesma semente. Os dois casos gerados para S3 correspondem aos dois primeiros
de S2 em cada estrato; os casos adicionais provenientes de S1 mantêm seus
próprios identificadores. Esse pareamento de entradas não substitui a
contabilização de duas chamadas por par nem o teto comum do experimento.

As seis relações seguem a tabela de `docs/metodologia_experimental.md`
(protocolo de 02/10/2026, revisado em 21/10/2026). Em Angle, a transformação
atua sobre uma única característica (a de índice 0), não sobre o vetor
inteiro, no mesmo padrão de `basis_bit_flip`:

| Encoder   | Relação                       | Pré-condição                                             |
|-----------|-------------------------------|----------------------------------------------------------|
| Basis     | `basis_bit_flip`              | Sempre aplicável (sempre existe a posição 0).            |
| Basis     | `basis_swap_positions`        | Precisa de ≥2 qubits e bits extremos diferentes.         |
| Angle     | `angle_negate`                | Sempre aplicável (negação preserva finitude).            |
| Angle     | `angle_bounded_shift`         | O ângulo da característica 0 precisa estar em `[-π, π]`. |
| Amplitude | `amplitude_positive_scale`    | A escala não pode gerar overflow (perde finitude).       |
| Amplitude | `amplitude_permute_components`| Precisa de ≥2 componentes.                               |

Quando a pré-condição falha, o resultado é marcado `applicable=False` e
`passed=None` — **não é uma falha de teste**, é um caso não aplicável, exatamente
a distinção pedida na divisão de trabalho.

A fundamentação matemática de cada previsão:

- **`basis_bit_flip`**: aplica X à característica de posição zero, permutando
  todas as amplitudes do estado observado. Com peso `w = 2^(n-1)`, a amplitude
  do índice `j` é movida para `j XOR w`.
- **`basis_swap_positions`**: permuta todas as amplitudes conforme a troca
  dos bits de maior e menor peso de cada índice. Índices cujos bits extremos
  são iguais permanecem na mesma posição. A pré-condição sobre os bits da
  entrada determina se a relação é aplicável; não autoriza descartar
  componentes do estado observado.
- **`angle_negate`**: nega só o ângulo da característica 0. Como
  `RY(-θ)|0> = cos(θ/2)|0> - sin(θ/2)|1> = Z·RY(θ)|0>`, a previsão aplica a
  matriz de Z só ao qubit dessa característica (via a mesma convenção de peso
  usada em Basis), deixando os demais qubits intactos.
- **`angle_bounded_shift`**: soma δ = +π/2 ou −π/2 ao ângulo da característica
  0, escolhendo o sinal que mantém `θ + δ` dentro de `[-π, π]` (δ = +π/2
  quando θ ≤ π/2, senão δ = −π/2). Como `RY(θ + δ) = RY(δ)·RY(θ)`, a previsão
  aplica a matriz de `RY(δ)` só ao qubit dessa característica.
- **`amplitude_positive_scale`**: escalar por um positivo não muda a direção
  do vetor normalizado, então o estado previsto é idêntico ao de origem.
- **`amplitude_permute_components`**: como a amplitude de índice *i*
  corresponde diretamente à componente *i* (sem reordenar qubits), permutar a
  entrada permuta exatamente essas posições do estado, preservando os zeros
  de preenchimento.

B1 e B2 preservam os valores complexos, incluindo fases relativas. Isso
também se aplica quando um encoder defeituoso produz uma superposição em
vez do estado de base esperado. Selecionar apenas a maior amplitude e
reconstruir um estado de base mudaria o oráculo relacional definido no TCC.

A interface de Angle aceita valores reais finitos cuja conversão para
`float64` permaneça finita, inclusive fora de `[-π, π]`, respeitando as
demais condições de tipo, forma e tamanho do contrato. Não se prevê uma
validação futura que rejeite valores apenas por estarem fora desse
intervalo: ele delimita a campanha comparativa. As origens e transformações
de Angle usadas nessa campanha permanecem nessa faixa. Quando o ângulo
selecionado está fora dela, `angle_bounded_shift` marca a relação como não
aplicável; isso não significa rejeição contratual da entrada pelo encoder.

## Entradas inválidas (`invalid_inputs.py`)

Casos fora do contrato de cada encoder (bits fracionários, ângulos não
finitos, vetores vazios ou maiores que o permitido, amplitude toda nula).
`run_invalid_inputs()` só confere se a rejeição ocorre com `TypeError` ou
`ValueError`; esse resultado (`InvalidInputResult`) tem um tipo próprio e
nunca é somado às comparações de estado de S1/S2/S3.

O protocolo revisado exige a exceção específica de cada caso: `TypeError`
para incompatibilidades de tipo e `ValueError` para violações de forma,
tamanho ou valor, respeitando a precedência das validações. A adequação
desse verificador e os casos válidos complementares continuam pendentes
antes da coleta, conforme registrado no TCC.

## Limitações conhecidas

- `tests/test_suite_s3.py` verifica as relações e suas pré-condições. O teste
  de testemunhas em `tests/test_suite_s1.py` compara cada mutante com o
  oráculo na entrada do catálogo: ele não executa S1 nem S3. A avaliação
  sistemática de S3 contra o catálogo depende da integração experimental;
  testes locais não constituem resultados do piloto ou da coleta final.
- `amplitude_positive_scale` preserva o estado normalizado e pode ser
  satisfeita por um encoder constante. `angle_bounded_shift` aplica uma
  rotação `RY(δ)` ao fator selecionado, não uma volta completa ou apenas uma
  fase global. Mesmo com duas relações por família, saídas incorretas podem
  satisfazê-las: o encoder de Amplitude que elimina os sinais relativos
  preserva tanto escala positiva quanto permutação. A comparação principal
  mantém S1, S2 e S3 separadas, sem uma quarta suíte combinada.
- Um caso marcado como não aplicável não significa que o encoder está
  correto para aquela entrada; significa apenas que esta relação específica
  não tem o que afirmar sobre ela.
