# Suítes S1, S2 e S3 — avaliação dos encoders

## Separação de finalidades

`qml_encoding.qualification` (Roberto) responde "o encoder e seus mutantes
estão corretos?". As suítes deste documento respondem outra pergunta: "um
conjunto de testes é capaz de perceber desvios do contrato?". As duas coisas
usam o mesmo catálogo de mutantes, mas não devem ser misturadas nos números
finais de detecção, conforme já alertado em `encoder-contracts.md`.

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

Doze casos fixos, ordenados e documentados (`S1_CASES`), cobrindo por encoder:
tamanho mínimo e máximo, sinais mistos, valores que exigem preenchimento
(Amplitude) e magnitudes grandes que poderiam causar perda numérica numa
implementação ingênua da norma. `run_s1()` compara cada caso contra o
oráculo via fidelidade (tolerância `COMPARISON_ATOL = 1e-10`, a mesma usada em
`observations.py`).

## S2 — geradores reproduzíveis (`s2_generated.py`)

`generate_s2_cases(seed, samples_per_size)` usa `numpy.random.default_rng`
(mesmo padrão de `cases.py`) para sortear bits, ângulos e amplitudes por
tamanho. A semente padrão é `2024` (diferente da semente `1729` usada na
qualificação, para não confundir as duas finalidades). Os tamanhos sorteados
(`BASIS_SIZES`, `ANGLE_SIZES`, `AMPLITUDE_SIZES`) seguem a grade do piloto
definida em `docs/metodologia_experimental.md`: `{1,2,3,4}` para Basis e
Angle, `{2,3,4,5,8,9,16}` para Amplitude; os ângulos são sorteados dentro do
domínio `[-π, π]` do contrato. Entradas de amplitude
todas nulas são descartadas e re-sorteadas; isso é o único descarte do
processo e não altera a quantidade final de casos. As entradas efetivamente
usadas são o próprio retorno de `generate_s2_cases`, preservado como tupla
imutável — é isso que deve ser registrado como evidência de uma execução.
`run_s2()` soma a comparação por fidelidade; dimensão e norma já são
verificadas dentro de `observations.validate_state`, chamado por
`evaluate_case`.

## S3 — seis relações metamórficas (`s3_metamorphic.py`)

Diferente de S1/S2, S3 não compara contra o oráculo: ela prevê o estado da
entrada **transformada** a partir do estado já observado da entrada de
**origem**, e compara essa previsão com o que o encoder realmente produziu.
As origens vêm de todo S1 e de uma amostra de S2 (parâmetro
`samples_per_size`, calculado com a mesma semente de S2 por padrão).

As seis relações seguem a tabela de `docs/metodologia_experimental.md`
(protocolo decidido em 02/10/2026). Em Angle, a transformação atua sobre uma
única característica (a de índice 0), não sobre o vetor inteiro, no mesmo
padrão de `basis_bit_flip`:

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

- **`basis_bit_flip`**: inverter o bit na posição mais significativa
  equivale a um XOR do índice binário do estado com o peso dessa posição.
- **`basis_swap_positions`**: troca os bits nos pesos extremos do índice,
  só quando eles diferem (caso contrário a troca não teria efeito observável).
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

Observação importante: o contrato de Angle hoje implementado em
`validate_angle_input` ainda não rejeita ângulos fora de `[-π, π]` (só exige
finitude). A restrição de domínio é a meta descrita no protocolo oficial,
ainda não codificada nos encoders. `angle_bounded_shift` já assume esse
domínio como pré-condição, para ficar correta no dia em que essa validação
for implementada; até lá, uma entrada de origem fora de `[-π, π]` só é
marcada como não aplicável por esta relação, sem ser rejeitada pelo encoder.

## Entradas inválidas (`invalid_inputs.py`)

Casos fora do contrato de cada encoder (bits fracionários, ângulos não
finitos, vetores vazios ou maiores que o permitido, amplitude toda nula).
`run_invalid_inputs()` só confere se a rejeição ocorre com `TypeError` ou
`ValueError`; esse resultado (`InvalidInputResult`) tem um tipo próprio e
nunca é somado às comparações de estado de S1/S2/S3.

## Limitações conhecidas

- As seis relações de S3 foram verificadas manualmente contra exemplos
  analíticos (ver `tests/test_suite_s3.py`) e contra as testemunhas do
  catálogo de mutantes (ver `tests/test_suite_s1.py`), mas isso não é uma
  prova de que detectam qualquer defeito possível nos encoders.
- `angle_full_turn_shift` e `amplitude_positive_scale` são relações que
  **preservam** o estado (ou a fase global); por construção, uma
  implementação que já falhe nesse invariante seria pega, mas um defeito que
  preserve ambos os invariantes não seria revelado por elas isoladamente —
  por isso as suítes são pensadas para atuar junto com S1 e S2, não isoladas.
- Um caso marcado como não aplicável não significa que o encoder está
  correto para aquela entrada; significa apenas que esta relação específica
  não tem o que afirmar sobre ela.
