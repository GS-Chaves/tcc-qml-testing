"""Verificação separada de entradas fora do contrato de cada encoder.

Este resultado nunca se mistura com SuiteResult/MetamorphicResult: uma entrada
inválida corretamente rejeitada é um sucesso aqui, não uma comparação de
estados, e não deve ser contada junto com S1, S2 ou S3.
"""

import math
from dataclasses import dataclass
from typing import Any

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind

_ENCODE_BY_KIND = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}


@dataclass(frozen=True, slots=True)
class InvalidInputCase:
    """Uma entrada que deve ser recusada, e por qual motivo do contrato."""

    id: str
    encoder: EncoderKind
    values: Any
    reason: str


@dataclass(frozen=True, slots=True)
class InvalidInputResult:
    """Resultado de uma entrada inválida: se ela foi corretamente rejeitada.

    Atributos:
        id: identificador estável do caso.
        encoder: contrato do encoder exercitado.
        reason: motivo esperado da rejeição, para conferência manual.
        rejected: True quando o encoder recusou a entrada com TypeError/ValueError.
        unexpected_error: tipo de uma exceção diferente das esperadas, se houver.
    """

    id: str
    encoder: EncoderKind
    reason: str
    rejected: bool
    unexpected_error: str | None


INVALID_INPUT_CASES: tuple[InvalidInputCase, ...] = (
    InvalidInputCase(
        "invalid-basis-fractional-bit",
        EncoderKind.BASIS,
        (0.5,),
        "Bit não é exatamente 0 ou 1.",
    ),
    InvalidInputCase(
        "invalid-basis-empty", EncoderKind.BASIS, (), "Vetor vazio, abaixo do mínimo de 1 bit."
    ),
    InvalidInputCase(
        "invalid-basis-too-long",
        EncoderKind.BASIS,
        (1.0,) * 6,
        "Seis bits excedem o máximo de 5 qubits.",
    ),
    InvalidInputCase(
        "invalid-angle-nan", EncoderKind.ANGLE, (math.nan,), "Ângulo não finito (NaN)."
    ),
    InvalidInputCase(
        "invalid-angle-infinite",
        EncoderKind.ANGLE,
        (math.inf,),
        "Ângulo não finito (infinito).",
    ),
    InvalidInputCase(
        "invalid-angle-boolean",
        EncoderKind.ANGLE,
        (True, False),
        "Booleanos não são ângulos reais.",
    ),
    InvalidInputCase(
        "invalid-amplitude-single-value",
        EncoderKind.AMPLITUDE,
        (1.0,),
        "Uma só componente, abaixo do mínimo de 2.",
    ),
    InvalidInputCase(
        "invalid-amplitude-all-zero",
        EncoderKind.AMPLITUDE,
        (0.0, 0.0),
        "Vetor todo nulo; o contrato exige ao menos um valor não nulo.",
    ),
    InvalidInputCase(
        "invalid-amplitude-too-long",
        EncoderKind.AMPLITUDE,
        (1.0,) * 33,
        "33 componentes excedem o máximo de 32.",
    ),
)


def evaluate_invalid_case(case: InvalidInputCase) -> InvalidInputResult:
    """Confere se uma entrada fora do contrato é rejeitada com TypeError ou ValueError."""
    encode = _ENCODE_BY_KIND[case.encoder]
    try:
        encode(case.values)
    except (TypeError, ValueError):
        return InvalidInputResult(
            id=case.id,
            encoder=case.encoder,
            reason=case.reason,
            rejected=True,
            unexpected_error=None,
        )
    except Exception as error:  # noqa: BLE001 - registrado como evidência, não relançado
        return InvalidInputResult(
            id=case.id,
            encoder=case.encoder,
            reason=case.reason,
            rejected=False,
            unexpected_error=type(error).__name__,
        )
    return InvalidInputResult(
        id=case.id, encoder=case.encoder, reason=case.reason, rejected=False, unexpected_error=None
    )


def run_invalid_inputs() -> tuple[InvalidInputResult, ...]:
    """Executa todos os casos de entrada inválida, na ordem de INVALID_INPUT_CASES."""
    return tuple(evaluate_invalid_case(case) for case in INVALID_INPUT_CASES)
