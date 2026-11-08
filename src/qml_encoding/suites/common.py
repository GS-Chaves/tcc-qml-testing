"""Peças compartilhadas pelas suítes: como codificar, observar e comparar um caso.

Reaproveita deliberadamente os oráculos e observações independentes já qualificados
em qml_encoding.oracles e qml_encoding.observations (ver docs/suites-s1-s2-s3.md
para a justificativa dessa decisão), em vez de duplicá-los.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from numbers import Real

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind
from qml_encoding.observations import COMPARISON_ATOL, fidelity, logical_statevector, validate_state
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis

DEFAULT_FIDELITY_TOLERANCE = COMPARISON_ATOL

EncodeFn = Callable[..., object]
OracleFn = Callable[..., NDArray[np.complex128]]

_ENCODE_BY_KIND: dict[EncoderKind, EncodeFn] = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}

_ORACLE_BY_KIND: dict[EncoderKind, OracleFn] = {
    EncoderKind.BASIS: expected_basis,
    EncoderKind.ANGLE: expected_angle,
    EncoderKind.AMPLITUDE: expected_amplitude,
}


class EncoderExecutionError(Exception):
    """Exceção produzida pela chamada do encoder, preservando seu tipo original."""

    def __init__(self, message: str, *, original_type: str) -> None:
        super().__init__(message)
        self.original_type = original_type


class InvalidOutputError(Exception):
    """O encoder retornou uma saída que viola o contrato de observação."""

    def __init__(self, message: str, *, original_type: str = "ValueError") -> None:
        super().__init__(message)
        self.original_type = original_type


def validate_tolerance(tolerance: float) -> None:
    """Rejeita configurações que tornariam o limiar sem significado."""
    if (
        isinstance(tolerance, bool)
        or not isinstance(tolerance, Real)
        or not math.isfinite(tolerance)
        or not 0 <= tolerance < 1
    ):
        raise ValueError("Fidelity tolerance must be finite and satisfy 0 <= tolerance < 1.")


def expected_state_size(encoder: EncoderKind, values: tuple[float, ...]) -> int:
    """Dimensão exigida pela entrada; igualdade entre duas saídas não é suficiente."""
    if not isinstance(encoder, EncoderKind):
        raise TypeError("Encoder must be an EncoderKind member.")
    count = len(values)
    if encoder is EncoderKind.AMPLITUDE:
        if not 2 <= count <= 32:
            raise ValueError("Amplitude inputs must have between 2 and 32 components.")
        return 1 << (count - 1).bit_length()
    if not 1 <= count <= 5:
        raise ValueError("Basis/Angle inputs must have between 1 and 5 components.")
    return 1 << count


def observe_encoded(
    encoder: EncoderKind, values: tuple[float, ...], encode_fn: EncodeFn
) -> NDArray[np.complex128]:
    """Executa e observa, distinguindo defeito do encoder de falha da infraestrutura.

    A configuração é conferida antes da execução. Apenas exceções da chamada
    do encoder são classificadas como falha de execução; as violações conhecidas
    do contrato da saída recebem uma classe própria. BaseException não é capturada.
    """
    expected_size = expected_state_size(encoder, values)
    try:
        circuit = encode_fn(values)
    except Exception as error:
        raise EncoderExecutionError(str(error), original_type=type(error).__name__) from error
    if not isinstance(circuit, QuantumCircuit):
        raise InvalidOutputError(
            "Encoder output must be a Qiskit QuantumCircuit.", original_type="TypeError"
        )
    if circuit.num_qubits != expected_size.bit_length() - 1:
        raise InvalidOutputError(
            f"Input requires state dimension {expected_size}; circuit has "
            f"{circuit.num_qubits} qubits."
        )
    try:
        observed = validate_state(logical_statevector(circuit))
        if observed.size != expected_size:
            raise ValueError(
                f"Input requires state dimension {expected_size}; observed {observed.size}."
            )
    except (TypeError, ValueError) as error:
        raise InvalidOutputError(str(error), original_type=type(error).__name__) from error
    return observed


@dataclass(frozen=True, slots=True)
class SuiteResult:
    """Resultado de um caso comparado contra o oráculo independente do seu encoder.

    Atributos:
        id: identificador estável do caso dentro da suíte.
        encoder: contrato do encoder exercitado.
        values: entrada efetivamente usada, preservada para evidência e reprodução.
        fidelity: |<esperado|observado>|**2, já considerando equivalência por fase global.
        passed: True quando a fidelidade fica dentro da tolerância configurada do caso.
    """

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    fidelity: float
    passed: bool
    norm: float | None = None
    infidelity: float | None = None


def evaluate_case(
    case_id: str,
    encoder: EncoderKind,
    values: tuple[float, ...],
    *,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
    encode_fn: EncodeFn | None = None,
) -> SuiteResult:
    """Codifica, observa e compara uma entrada contra o oráculo do seu encoder.

    `encode_fn` permite substituir o encoder de referência por um mutante (por
    exemplo, `qml_encoding.mutations.build_mutant`) sem duplicar esta função na
    etapa de integração experimental.
    """
    validate_tolerance(tolerance)
    expected_size = expected_state_size(encoder, values)
    # Um defeito no oráculo é erro de infraestrutura, nunca uma morte do mutante.
    expected = _ORACLE_BY_KIND[encoder](values)
    expected = validate_state(expected)
    if expected.size != expected_size:
        raise ValueError("Oracle dimension does not match the input contract.")
    encode = encode_fn if encode_fn is not None else _ENCODE_BY_KIND[encoder]
    observed = observe_encoded(encoder, values, encode)
    score = fidelity(expected, observed)
    return SuiteResult(
        id=case_id,
        encoder=encoder,
        values=tuple(float(value) for value in values),
        fidelity=score,
        passed=score >= 1.0 - tolerance,
        norm=float(np.linalg.norm(observed)),
        infidelity=1.0 - score,
    )
