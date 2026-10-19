"""Peças compartilhadas pelas suítes: como codificar, observar e comparar um caso.

Reaproveita deliberadamente os oráculos e observações independentes já qualificados
em qml_encoding.oracles e qml_encoding.observations (ver docs/suites-s1-s2-s3.md
para a justificativa dessa decisão), em vez de duplicá-los.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind
from qml_encoding.observations import COMPARISON_ATOL, fidelity, logical_statevector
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
    encode = encode_fn or _ENCODE_BY_KIND[encoder]
    circuit = encode(values)
    observed = logical_statevector(circuit)
    expected = _ORACLE_BY_KIND[encoder](values)
    score = fidelity(expected, observed)
    return SuiteResult(
        id=case_id,
        encoder=encoder,
        values=tuple(float(value) for value in values),
        fidelity=score,
        passed=score >= 1.0 - tolerance,
    )
