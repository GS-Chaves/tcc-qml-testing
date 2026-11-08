"""S3: relações entre estados observados, sem consultar o oráculo analítico.

As transformações e seus parâmetros ficam explícitos para reprodução. O
julgamento aplica operações ao vetor inteiro, preservando amplitudes complexas,
fase relativa e preenchimento; conferir apenas a maior amplitude perderia defeitos.
"""

import math
from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import NDArray

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind
from qml_encoding.observations import fidelity
from qml_encoding.suites.common import (
    DEFAULT_FIDELITY_TOLERANCE,
    EncodeFn,
    expected_state_size,
    observe_encoded,
    validate_tolerance,
)
from qml_encoding.suites.s1_fixed import S1_CASES
from qml_encoding.suites.s2_generated import DEFAULT_SEED, generate_s2_cases

POSITIVE_SCALE_FACTOR = 2.0
RIGHT_ANGLE_RADIANS = math.pi / 2.0
ANGLE_EXPERIMENT_LIMIT = math.pi

S3_RELATIONS: tuple[tuple[EncoderKind, str], ...] = (
    (EncoderKind.BASIS, "basis_bit_flip"),
    (EncoderKind.BASIS, "basis_swap_positions"),
    (EncoderKind.ANGLE, "angle_negate"),
    (EncoderKind.ANGLE, "angle_bounded_shift"),
    (EncoderKind.AMPLITUDE, "amplitude_positive_scale"),
    (EncoderKind.AMPLITUDE, "amplitude_permute_components"),
)
_RELATION_ENCODER = {relation: encoder for encoder, relation in S3_RELATIONS}
_ENCODE_BY_KIND: dict[EncoderKind, EncodeFn] = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}


@dataclass(frozen=True, slots=True)
class MetamorphicResult:
    """Evidência do par e parâmetros efetivos; inaplicabilidade não é aprovação."""

    id: str
    encoder: EncoderKind
    relation: str
    source_values: tuple[float, ...]
    follow_up_values: tuple[float, ...] | None
    applicable: bool
    reason: str
    fidelity: float | None
    passed: bool | None
    feature_index: int = 0
    swap_index: int | None = None
    scale_factor: float = POSITIVE_SCALE_FACTOR
    permutation: tuple[int, ...] | None = None
    source_norm: float | None = None
    follow_up_norm: float | None = None
    infidelity: float | None = None


def _check_index(index: int, count: int) -> None:
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < count:
        raise ValueError(f"Feature index must be an integer in [0, {count}).")


def _checked_permutation(count: int, permutation: tuple[int, ...] | None) -> tuple[int, ...]:
    selected = tuple(reversed(range(count))) if permutation is None else tuple(permutation)
    if any(isinstance(index, bool) or not isinstance(index, int) for index in selected) or sorted(
        selected
    ) != list(range(count)):
        raise ValueError("Permutation must contain every component index exactly once.")
    return selected


def transform_relation(
    relation: str,
    source_values: tuple[float, ...],
    *,
    feature_index: int = 0,
    swap_index: int | None = None,
    scale_factor: float = POSITIVE_SCALE_FACTOR,
    permutation: tuple[int, ...] | None = None,
) -> tuple[tuple[float, ...] | None, str]:
    """Materializa a entrada derivada antes de executar qualquer encoder.

    Configurações/entradas inválidas levantam ValueError. Pré-condições de uma
    transformação válida que não se aplica a este caso retornam (None, motivo).
    A faixa de Angle pertence à campanha; não redefine o contrato do encoder.
    """
    if relation not in _RELATION_ENCODER:
        raise ValueError(f"Unknown relation: {relation}")
    encoder = _RELATION_ENCODER[relation]
    if any(
        isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value)
        for value in source_values
    ):
        raise ValueError("Relation source must contain finite real numbers, excluding booleans.")
    values = tuple(float(value) for value in source_values)
    # Mantém explícita a pré-condição histórica de M2 sem chamar o encoder.
    if relation == "amplitude_permute_components" and len(values) < 2:
        return None, "Precisa de ao menos duas componentes para permutar."
    expected_state_size(encoder, values)
    if encoder is EncoderKind.BASIS and any(value not in (0.0, 1.0) for value in values):
        raise ValueError("Basis relation source must contain only zero and one.")
    if encoder is EncoderKind.AMPLITUDE and not any(value != 0.0 for value in values):
        raise ValueError("Amplitude relation source must be nonzero.")
    if encoder in (EncoderKind.BASIS, EncoderKind.ANGLE):
        _check_index(feature_index, len(values))
    if encoder is EncoderKind.ANGLE and any(
        abs(value) > ANGLE_EXPERIMENT_LIMIT for value in values
    ):
        return None, "Uma componente de origem está fora da faixa experimental [-pi, pi]."

    transformed = list(values)
    if relation == "basis_bit_flip":
        transformed[feature_index] = 1.0 - values[feature_index]
        reason = f"Inverte o bit da posição {feature_index}."
    elif relation == "basis_swap_positions":
        if len(values) < 2:
            return None, "Precisa de ao menos dois qubits para trocar posições."
        other = len(values) - 1 if swap_index is None else swap_index
        _check_index(other, len(values))
        if feature_index == other:
            raise ValueError("Swap indices must be distinct.")
        if values[feature_index] == values[other]:
            return None, "Bits selecionados iguais: a troca não alteraria a entrada."
        transformed[feature_index], transformed[other] = values[other], values[feature_index]
        reason = f"Troca os bits das posições {feature_index} e {other}."
    elif relation == "angle_negate":
        transformed[feature_index] = -values[feature_index]
        reason = f"Nega o ângulo da característica {feature_index}, equivalente a Z nesse fator."
    elif relation == "angle_bounded_shift":
        theta = values[feature_index]
        delta = RIGHT_ANGLE_RADIANS if theta <= RIGHT_ANGLE_RADIANS else -RIGHT_ANGLE_RADIANS
        transformed[feature_index] = theta + delta
        reason = f"Soma {delta:+.4f} rad à característica {feature_index}, dentro de [-pi, pi]."
    elif relation == "amplitude_positive_scale":
        if (
            isinstance(scale_factor, bool)
            or not isinstance(scale_factor, Real)
            or not math.isfinite(scale_factor)
            or scale_factor <= 0
        ):
            raise ValueError("Scale factor must be finite and strictly positive.")
        transformed = [value * scale_factor for value in values]
        if not all(math.isfinite(value) for value in transformed):
            return None, "A escala positiva produziria um valor não finito."
        if any(
            before != 0.0 and after == 0.0
            for before, after in zip(values, transformed, strict=True)
        ):
            return None, "A escala positiva apagaria uma componente por underflow."
        # Em subnormais, até resultados não nulos podem perder uma fração grande
        # da componente. Esse arredondamento mudaria a direção antes do encoder.
        if any(
            not math.isclose(after / scale_factor, before, rel_tol=1e-14, abs_tol=0.0)
            for before, after in zip(values, transformed, strict=True)
        ):
            return None, "A escala positiva perderia precisão na transformação da entrada."
        reason = f"Multiplica a entrada pelo escalar positivo {scale_factor}."
    else:
        selected = _checked_permutation(len(values), permutation)
        transformed = [values[index] for index in selected]
        reason = f"Permuta as componentes com os índices {selected}, antes do preenchimento."
    if encoder is EncoderKind.ANGLE and any(
        abs(value) > ANGLE_EXPERIMENT_LIMIT for value in transformed
    ):
        return None, "Uma componente transformada sairia da faixa experimental [-pi, pi]."
    return tuple(transformed), reason


def _predict_basis_bit_flip(
    source_state: NDArray[np.complex128], feature_index: int = 0
) -> NDArray[np.complex128]:
    """Aplica X ao fator selecionado, preservando TODAS as amplitudes e fases."""
    n_qubits = source_state.size.bit_length() - 1
    predicted = np.empty_like(source_state)
    for source_index, amplitude in enumerate(source_state):
        predicted[source_index ^ (1 << (n_qubits - 1 - feature_index))] = amplitude
    return predicted


def _predict_basis_swap_positions(
    source_state: NDArray[np.complex128], feature_index: int = 0, swap_index: int | None = None
) -> NDArray[np.complex128]:
    """Aplica SWAP ao estado inteiro, inclusive superposições."""
    n_qubits = source_state.size.bit_length() - 1
    other = n_qubits - 1 if swap_index is None else swap_index
    first_weight = 1 << (n_qubits - 1 - feature_index)
    second_weight = 1 << (n_qubits - 1 - other)
    predicted = np.empty_like(source_state)
    for source_index, amplitude in enumerate(source_state):
        predicted_index = source_index
        if bool(source_index & first_weight) != bool(source_index & second_weight):
            predicted_index ^= first_weight | second_weight
        predicted[predicted_index] = amplitude
    return predicted


def _apply_single_feature_unitary(
    source_state: NDArray[np.complex128],
    n_qubits: int,
    feature_index: int,
    matrix: NDArray[np.complex128],
) -> NDArray[np.complex128]:
    """Aplica a matriz 2x2 no fator i, que corresponde ao qubit Qiskit n-1-i."""
    weight = 1 << (n_qubits - 1 - feature_index)
    predicted = np.zeros_like(source_state)
    for index in range(source_state.size):
        if index & weight:
            continue
        partner = index | weight
        zero_component, one_component = source_state[index], source_state[partner]
        predicted[index] = matrix[0, 0] * zero_component + matrix[0, 1] * one_component
        predicted[partner] = matrix[1, 0] * zero_component + matrix[1, 1] * one_component
    return predicted


def _predict_angle_negate(
    source_state: NDArray[np.complex128], n_qubits: int, feature_index: int = 0
) -> NDArray[np.complex128]:
    return _apply_single_feature_unitary(
        source_state, n_qubits, feature_index, np.diag([1.0, -1.0]).astype(np.complex128)
    )


def _predict_angle_bounded_shift(
    source_state: NDArray[np.complex128], n_qubits: int, delta: float, feature_index: int = 0
) -> NDArray[np.complex128]:
    half = delta / 2.0
    matrix = np.array(
        [[math.cos(half), -math.sin(half)], [math.sin(half), math.cos(half)]],
        dtype=np.complex128,
    )
    return _apply_single_feature_unitary(source_state, n_qubits, feature_index, matrix)


def _predict_amplitude_positive_scale(
    source_state: NDArray[np.complex128],
) -> NDArray[np.complex128]:
    return np.array(source_state, copy=True)


def _predict_amplitude_permute_components(
    source_state: NDArray[np.complex128],
    feature_count: int,
    permutation: tuple[int, ...] | None = None,
) -> NDArray[np.complex128]:
    # Apenas as d componentes originais são permutadas; o padding fica no lugar.
    selected = _checked_permutation(feature_count, permutation)
    predicted = np.array(source_state, copy=True)
    predicted[:feature_count] = source_state[list(selected)]
    return predicted


def _predict_follow_up_state(
    relation: str,
    source_state: NDArray[np.complex128],
    source_values: tuple[float, ...],
    *,
    feature_index: int = 0,
    swap_index: int | None = None,
    permutation: tuple[int, ...] | None = None,
) -> NDArray[np.complex128]:
    if relation == "basis_bit_flip":
        return _predict_basis_bit_flip(source_state, feature_index)
    if relation == "basis_swap_positions":
        return _predict_basis_swap_positions(source_state, feature_index, swap_index)
    if relation == "angle_negate":
        return _predict_angle_negate(source_state, len(source_values), feature_index)
    if relation == "angle_bounded_shift":
        theta = source_values[feature_index]
        delta = RIGHT_ANGLE_RADIANS if theta <= RIGHT_ANGLE_RADIANS else -RIGHT_ANGLE_RADIANS
        return _predict_angle_bounded_shift(source_state, len(source_values), delta, feature_index)
    if relation == "amplitude_positive_scale":
        return _predict_amplitude_positive_scale(source_state)
    if relation == "amplitude_permute_components":
        return _predict_amplitude_permute_components(source_state, len(source_values), permutation)
    raise ValueError(f"Unknown relation: {relation}")


def evaluate_relation(
    case_id: str,
    encoder: EncoderKind,
    relation: str,
    source_values: tuple[float, ...],
    *,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
    encode_fn: EncodeFn | None = None,
    feature_index: int = 0,
    swap_index: int | None = None,
    scale_factor: float = POSITIVE_SCALE_FACTOR,
    permutation: tuple[int, ...] | None = None,
) -> MetamorphicResult:
    """Julga a relação e o contrato das duas saídas, sem usar referência analítica."""
    validate_tolerance(tolerance)
    if relation not in _RELATION_ENCODER or _RELATION_ENCODER[relation] is not encoder:
        raise ValueError(f"Relation {relation!r} is incompatible with encoder {encoder!r}.")
    follow_up_values, reason = transform_relation(
        relation,
        source_values,
        feature_index=feature_index,
        swap_index=swap_index,
        scale_factor=scale_factor,
        permutation=permutation,
    )
    actual_swap = (
        (len(source_values) - 1 if swap_index is None else swap_index)
        if relation == "basis_swap_positions"
        else None
    )
    actual_permutation = (
        _checked_permutation(len(source_values), permutation)
        if relation == "amplitude_permute_components"
        else None
    )
    score, source_norm, follow_up_norm = None, None, None
    if follow_up_values is not None:
        encode = encode_fn if encode_fn is not None else _ENCODE_BY_KIND[encoder]
        source_state = observe_encoded(encoder, source_values, encode)
        predicted_state = _predict_follow_up_state(
            relation,
            source_state,
            source_values,
            feature_index=feature_index,
            swap_index=actual_swap,
            permutation=actual_permutation,
        )
        follow_up_state = observe_encoded(encoder, follow_up_values, encode)
        score = fidelity(predicted_state, follow_up_state)
        source_norm = float(np.linalg.norm(source_state))
        follow_up_norm = float(np.linalg.norm(follow_up_state))
    return MetamorphicResult(
        id=f"{relation}::{case_id}",
        encoder=encoder,
        relation=relation,
        source_values=source_values,
        follow_up_values=follow_up_values,
        applicable=follow_up_values is not None,
        reason=reason,
        fidelity=score,
        passed=score >= 1.0 - tolerance if score is not None else None,
        feature_index=feature_index,
        swap_index=actual_swap,
        scale_factor=scale_factor,
        permutation=actual_permutation,
        source_norm=source_norm,
        follow_up_norm=follow_up_norm,
        infidelity=1.0 - score if score is not None else None,
    )


SourceCase = tuple[str, EncoderKind, tuple[float, ...]]


def _source_cases(seed: int, samples_per_size: int) -> tuple[SourceCase, ...]:
    """Reúne S1 e o prefixo reproduzível de S2, sem deslocar sorteios entre dimensões."""
    from_s1 = tuple((case.id, case.encoder, case.values) for case in S1_CASES)
    from_s2 = tuple(
        (case.id, case.encoder, case.values)
        for case in generate_s2_cases(seed=seed, samples_per_size=samples_per_size)
    )
    return from_s1 + from_s2


def run_s3(
    *,
    seed: int = DEFAULT_SEED,
    samples_per_size: int = 2,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
) -> tuple[MetamorphicResult, ...]:
    """Intercala relações por origem e varia posições dentro de cada dimensão.

    Esta função exploratória não aplica orçamento. A campanha usa a agenda
    materializada e contabiliza separadamente as chamadas de origem e derivada.
    """
    results: list[MetamorphicResult] = []
    counters: dict[tuple[EncoderKind, int], int] = {}
    for case_id, encoder, values in _source_cases(seed, samples_per_size):
        count = len(values)
        stratum = (encoder, count)
        offset = counters.get(stratum, 0)
        counters[stratum] = offset + 1
        feature = offset % count
        for relation_encoder, relation in S3_RELATIONS:
            if relation_encoder is not encoder:
                continue
            results.append(
                evaluate_relation(
                    case_id,
                    encoder,
                    relation,
                    values,
                    tolerance=tolerance,
                    feature_index=feature,
                    swap_index=(feature + 1 + offset // count % (count - 1)) % count
                    if count > 1
                    else None,
                    scale_factor=2.0 if offset % 2 == 0 else 0.5,
                    permutation=tuple(
                        (index + 1 + offset % (count - 1)) % count for index in range(count)
                    )
                    if count > 1
                    else None,
                )
            )
    return tuple(results)
