"""S3: seis relações metamórficas entre uma entrada de origem e sua transformação.

Uma relação metamórfica não precisa do oráculo: ela prevê o estado da entrada
transformada a partir do estado JÁ OBSERVADO da entrada de origem. Isso torna
S3 uma forma de verificação diferente de S1/S2 (que comparam contra o oráculo
a cada caso) e por isso complementar a elas.

As entradas de origem vêm dos fluxos de S1 (qml_encoding.suites.s1_fixed) e de
uma amostra de S2 (qml_encoding.suites.s2_generated), conforme descrito em
docs/suites-s1-s2-s3.md.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind
from qml_encoding.observations import fidelity, logical_statevector
from qml_encoding.suites.common import DEFAULT_FIDELITY_TOLERANCE
from qml_encoding.suites.s1_fixed import S1_CASES
from qml_encoding.suites.s2_generated import DEFAULT_SEED, generate_s2_cases

POSITIVE_SCALE_FACTOR = 3.0
RIGHT_ANGLE_RADIANS = math.pi / 2.0
ANGLE_EXPERIMENT_LIMIT = math.pi


@dataclass(frozen=True, slots=True)
class MetamorphicResult:
    """Resultado de uma relação metamórfica aplicada a uma entrada de origem.

    Atributos:
        id: identificador estável, incluindo a relação e o caso de origem.
        encoder: contrato do encoder exercitado pela relação.
        relation: nome da relação (uma das seis descritas no módulo).
        source_values: entrada de origem, antes da transformação.
        follow_up_values: entrada transformada; None quando a relação não se aplica.
        applicable: False quando a pré-condição da relação falhou para esta entrada.
        reason: explica a inaplicabilidade, ou descreve a transformação quando aplicável.
        fidelity: comparação entre o estado previsto e o estado observado da
            entrada transformada; None quando a relação não é aplicável.
        passed: True quando a fidelidade fica dentro da tolerância; None quando
            a relação não é aplicável (um caso não aplicável não é uma falha).
    """

    id: str
    encoder: EncoderKind
    relation: str
    source_values: tuple[float, ...]
    follow_up_values: tuple[float, ...] | None
    applicable: bool
    reason: str
    fidelity: float | None
    passed: bool | None


# --- Basis: inversão de um bit e troca de duas posições -----------------------------


def _basis_bit_flip(values: tuple[float, ...]) -> tuple[tuple[float, ...] | None, str]:
    """Inverte o primeiro bit da entrada; sempre aplicável, pois sempre há uma posição 0."""
    follow_up = (1.0 - values[0], *values[1:])
    return follow_up, "Inverte o bit da posição 0."


def _basis_swap_positions(values: tuple[float, ...]) -> tuple[tuple[float, ...] | None, str]:
    """Troca a primeira e a última posição; só é informativa quando os bits diferem."""
    if len(values) < 2:
        return None, "Precisa de ao menos dois qubits para trocar posições."
    if values[0] == values[-1]:
        return None, "Bits extremos iguais: a troca não alteraria a entrada."
    swapped = list(values)
    swapped[0], swapped[-1] = swapped[-1], swapped[0]
    return tuple(swapped), "Troca os bits da primeira e da última posição."


def _predict_basis_bit_flip(source_state: NDArray[np.complex128]) -> NDArray[np.complex128]:
    """Aplica X ao fator mais significativo, preservando todas as amplitudes e fases."""
    n_qubits = source_state.size.bit_length() - 1
    predicted = np.empty_like(source_state)
    for source_index, amplitude in enumerate(source_state):
        predicted_index = source_index ^ (1 << (n_qubits - 1))
        predicted[predicted_index] = amplitude
    return predicted


def _predict_basis_swap_positions(source_state: NDArray[np.complex128]) -> NDArray[np.complex128]:
    """Aplica SWAP aos fatores extremos do estado inteiro, inclusive superposições."""
    n_qubits = source_state.size.bit_length() - 1
    predicted = np.empty_like(source_state)
    for source_index, amplitude in enumerate(source_state):
        high_bit = (source_index >> (n_qubits - 1)) & 1
        low_bit = source_index & 1
        predicted_index = source_index
        if high_bit != low_bit:
            predicted_index ^= (1 << (n_qubits - 1)) | 1
        predicted[predicted_index] = amplitude
    return predicted


# --- Angle: negação e deslocamento limitado de UM ângulo (característica 0) --------
#
# A tabela de relações de docs/metodologia_experimental.md transforma uma única
# característica (theta_i), não o vetor inteiro: "Negar theta_i" equivale a
# aplicar Z ao fator correspondente, e "somar delta a theta_i" aplica RY(delta)
# a esse mesmo fator, com delta = +-pi/2 escolhido para manter theta_i + delta
# dentro da faixa experimental [-pi, pi]. Usamos sempre a característica 0,
# o mesmo índice fixo que basis_bit_flip usa em Basis.


def _apply_single_feature_unitary(
    source_state: NDArray[np.complex128],
    n_qubits: int,
    feature_index: int,
    matrix: NDArray[np.complex128],
) -> NDArray[np.complex128]:
    """Aplica uma matriz 2x2 só ao qubit da característica indicada, via sua convenção de peso."""
    weight = 1 << (n_qubits - 1 - feature_index)
    predicted = np.zeros_like(source_state)
    for index in range(source_state.size):
        if index & weight:
            continue
        partner = index | weight
        zero_component = source_state[index]
        one_component = source_state[partner]
        predicted[index] = matrix[0, 0] * zero_component + matrix[0, 1] * one_component
        predicted[partner] = matrix[1, 0] * zero_component + matrix[1, 1] * one_component
    return predicted


def _angle_negate(values: tuple[float, ...]) -> tuple[tuple[float, ...] | None, str]:
    """Nega o ângulo da característica 0; sempre aplicável (a negação de um real é finita)."""
    negated = (-values[0], *values[1:])
    return negated, "Nega o ângulo da característica 0 (equivale a aplicar Z a esse fator)."


def _angle_bounded_shift(values: tuple[float, ...]) -> tuple[tuple[float, ...] | None, str]:
    """Soma +-pi/2 ao ângulo da característica 0, preservando a faixa experimental."""
    theta = values[0]
    if abs(theta) > ANGLE_EXPERIMENT_LIMIT:
        return None, "O ângulo de origem está fora da faixa experimental [-pi, pi] de Angle."
    delta = RIGHT_ANGLE_RADIANS if theta <= RIGHT_ANGLE_RADIANS else -RIGHT_ANGLE_RADIANS
    shifted = (theta + delta, *values[1:])
    return shifted, f"Soma {delta:+.4f} rad ao ângulo da característica 0, dentro de [-pi, pi]."


def _predict_angle_negate(
    source_state: NDArray[np.complex128], n_qubits: int
) -> NDArray[np.complex128]:
    z_matrix = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
    return _apply_single_feature_unitary(source_state, n_qubits, feature_index=0, matrix=z_matrix)


def _predict_angle_bounded_shift(
    source_state: NDArray[np.complex128], n_qubits: int, delta: float
) -> NDArray[np.complex128]:
    half = delta / 2.0
    ry_matrix = np.array(
        [[math.cos(half), -math.sin(half)], [math.sin(half), math.cos(half)]],
        dtype=np.complex128,
    )
    return _apply_single_feature_unitary(source_state, n_qubits, feature_index=0, matrix=ry_matrix)


# --- Amplitude: escala positiva e permutação de componentes -------------------------


def _amplitude_positive_scale(
    values: tuple[float, ...],
) -> tuple[tuple[float, ...] | None, str]:
    """Multiplica a entrada por um escalar positivo; recusa overflow na escala."""
    scaled = tuple(value * POSITIVE_SCALE_FACTOR for value in values)
    if not all(math.isfinite(value) for value in scaled):
        return None, "A escala positiva produziria um valor não finito."
    return scaled, f"Multiplica a entrada por {POSITIVE_SCALE_FACTOR} (escalar positivo)."


def _amplitude_permute_components(
    values: tuple[float, ...],
) -> tuple[tuple[float, ...] | None, str]:
    """Inverte a ordem das componentes, preservando o comprimento antes do preenchimento."""
    if len(values) < 2:
        return None, "Precisa de ao menos duas componentes para permutar."
    return tuple(reversed(values)), "Inverte a ordem das componentes da entrada."


def _predict_amplitude_positive_scale(
    source_state: NDArray[np.complex128],
) -> NDArray[np.complex128]:
    # Escalar por um positivo não muda a direção do vetor normalizado.
    return source_state


def _predict_amplitude_permute_components(
    source_state: NDArray[np.complex128], feature_count: int
) -> NDArray[np.complex128]:
    # A amplitude de índice i corresponde diretamente à componente i (sem reordenar
    # qubits); por isso a permutação da entrada permuta só essas posições do estado,
    # preservando os zeros de preenchimento depois de feature_count.
    predicted = np.array(source_state, copy=True)
    predicted[:feature_count] = source_state[:feature_count][::-1]
    return predicted


# --- Execução genérica das seis relações --------------------------------------------

_TRANSFORM: dict[str, Callable[[tuple[float, ...]], tuple[tuple[float, ...] | None, str]]] = {
    "basis_bit_flip": _basis_bit_flip,
    "basis_swap_positions": _basis_swap_positions,
    "angle_negate": _angle_negate,
    "angle_bounded_shift": _angle_bounded_shift,
    "amplitude_positive_scale": _amplitude_positive_scale,
    "amplitude_permute_components": _amplitude_permute_components,
}

S3_RELATIONS: tuple[tuple[EncoderKind, str], ...] = (
    (EncoderKind.BASIS, "basis_bit_flip"),
    (EncoderKind.BASIS, "basis_swap_positions"),
    (EncoderKind.ANGLE, "angle_negate"),
    (EncoderKind.ANGLE, "angle_bounded_shift"),
    (EncoderKind.AMPLITUDE, "amplitude_positive_scale"),
    (EncoderKind.AMPLITUDE, "amplitude_permute_components"),
)

_ENCODE_BY_KIND = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}


SourceCase = tuple[str, EncoderKind, tuple[float, ...]]


def _source_cases(seed: int, samples_per_size: int) -> tuple[SourceCase, ...]:
    """Reúne as entradas de origem de S1 (completo) e de uma amostra de S2."""
    from_s1 = tuple((case.id, case.encoder, case.values) for case in S1_CASES)
    from_s2 = tuple(
        (case.id, case.encoder, case.values)
        for case in generate_s2_cases(seed=seed, samples_per_size=samples_per_size)
    )
    return from_s1 + from_s2


def _predict_follow_up_state(
    relation: str, source_state: NDArray[np.complex128], source_values: tuple[float, ...]
) -> NDArray[np.complex128]:
    if relation == "basis_bit_flip":
        return _predict_basis_bit_flip(source_state)
    if relation == "basis_swap_positions":
        return _predict_basis_swap_positions(source_state)
    if relation == "angle_negate":
        return _predict_angle_negate(source_state, len(source_values))
    if relation == "angle_bounded_shift":
        theta = source_values[0]
        delta = RIGHT_ANGLE_RADIANS if theta <= RIGHT_ANGLE_RADIANS else -RIGHT_ANGLE_RADIANS
        return _predict_angle_bounded_shift(source_state, len(source_values), delta)
    if relation == "amplitude_positive_scale":
        return _predict_amplitude_positive_scale(source_state)
    if relation == "amplitude_permute_components":
        return _predict_amplitude_permute_components(source_state, len(source_values))
    raise ValueError(f"Relação desconhecida: {relation}")


def evaluate_relation(
    case_id: str,
    encoder: EncoderKind,
    relation: str,
    source_values: tuple[float, ...],
    *,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
) -> MetamorphicResult:
    """Aplica uma relação metamórfica a uma entrada de origem e confere a previsão.

    Quando a pré-condição da relação falha (por exemplo, uma troca de posições
    sem efeito, ou uma escala que perderia precisão), o resultado é marcado como
    não aplicável, em vez de contado como falha de teste.
    """
    follow_up_values, reason = _TRANSFORM[relation](source_values)
    if follow_up_values is None:
        return MetamorphicResult(
            id=f"{relation}::{case_id}",
            encoder=encoder,
            relation=relation,
            source_values=source_values,
            follow_up_values=None,
            applicable=False,
            reason=reason,
            fidelity=None,
            passed=None,
        )

    encode = _ENCODE_BY_KIND[encoder]
    source_state = logical_statevector(encode(source_values))
    follow_up_state = logical_statevector(encode(follow_up_values))
    predicted_state = _predict_follow_up_state(relation, source_state, source_values)
    score = fidelity(predicted_state, follow_up_state)
    return MetamorphicResult(
        id=f"{relation}::{case_id}",
        encoder=encoder,
        relation=relation,
        source_values=source_values,
        follow_up_values=follow_up_values,
        applicable=True,
        reason=reason,
        fidelity=score,
        passed=score >= 1.0 - tolerance,
    )


def run_s3(
    *,
    seed: int = DEFAULT_SEED,
    samples_per_size: int = 2,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
) -> tuple[MetamorphicResult, ...]:
    """Executa as seis relações sobre as entradas de origem de S1 e de uma amostra de S2."""
    sources = _source_cases(seed, samples_per_size)
    results: list[MetamorphicResult] = []
    for encoder, relation in S3_RELATIONS:
        for case_id, case_encoder, values in sources:
            if case_encoder is not encoder:
                continue
            results.append(
                evaluate_relation(case_id, encoder, relation, values, tolerance=tolerance)
            )
    return tuple(results)
