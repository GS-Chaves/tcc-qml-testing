"""Qualificação complementar do contrato, separada da comparação S1/S2/S3.

Rejeitar uma entrada inválida só conta como sucesso com o tipo de exceção
especificado para aquele caso. Casos válidos complementares conferem aceitação e
semântica, incluindo a diferença entre booleanos identificáveis e arrays já
convertidos pelo chamador. Nenhum destes resultados integra o escore de mutação.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.common import evaluate_case

_ENCODE_BY_KIND = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}


@dataclass(frozen=True, slots=True)
class InvalidInputCase:
    """Uma entrada recusada e o tipo exato da exceção exigida pelo contrato."""

    id: str
    encoder: EncoderKind
    values: Any
    reason: str
    expected_exception: type[Exception] = ValueError


@dataclass(frozen=True, slots=True)
class InvalidInputResult:
    """`rejected` significa rejeição com o tipo correto, não qualquer exceção."""

    id: str
    encoder: EncoderKind
    reason: str
    rejected: bool
    unexpected_error: str | None
    expected_exception: str = "ValueError"
    observed_exception: str | None = None


def _invalid_cases() -> tuple[InvalidInputCase, ...]:
    cases = [
        InvalidInputCase(
            "invalid-basis-fractional-bit",
            EncoderKind.BASIS,
            (0.5,),
            "Bit não é exatamente 0 ou 1.",
            ValueError,
        ),
        InvalidInputCase(
            "invalid-basis-too-long",
            EncoderKind.BASIS,
            (1,) * 6,
            "Seis bits excedem o máximo de cinco.",
            ValueError,
        ),
        InvalidInputCase(
            "invalid-angle-too-long",
            EncoderKind.ANGLE,
            (0,) * 6,
            "Seis ângulos excedem o máximo de cinco.",
            ValueError,
        ),
        InvalidInputCase(
            "invalid-amplitude-single-value",
            EncoderKind.AMPLITUDE,
            (1,),
            "Uma componente está abaixo do mínimo de duas.",
            ValueError,
        ),
        InvalidInputCase(
            "invalid-amplitude-all-zero",
            EncoderKind.AMPLITUDE,
            (0, 0),
            "Um vetor de amplitudes não pode ser nulo.",
            ValueError,
        ),
        InvalidInputCase(
            "invalid-amplitude-too-long",
            EncoderKind.AMPLITUDE,
            (1,) * 33,
            "33 componentes excedem o máximo de 32.",
            ValueError,
        ),
    ]
    for encoder in EncoderKind:
        cases.extend(
            InvalidInputCase(f"invalid-{encoder.value}-{label}", encoder, values, reason, error)
            for label, values, reason, error in (
                ("empty", (), "Vetor vazio: comprimento inválido.", ValueError),
                ("scalar", 1.0, "Escalar: forma inválida.", ValueError),
                ("matrix", ((1.0, 0.0),), "Matriz: forma inválida.", ValueError),
                ("string", ("1", "0"), "Strings não são números reais aceitos.", TypeError),
                ("complex", (1 + 0j, 0 + 0j), "Complexos não são aceitos.", TypeError),
                ("object", np.array([1, 0], dtype=object), "dtype object não aceito.", TypeError),
                ("nan", (math.nan, 1), "Valor não finito (NaN).", ValueError),
                ("infinite", (math.inf, 1), "Valor não finito (infinito).", ValueError),
                (
                    "masked",
                    np.ma.array([1, 0], mask=[False, True]),
                    "Array mascarado não aceito.",
                    TypeError,
                ),
                (
                    "shape-before-dtype",
                    (("x", "y"),),
                    "Forma inválida tem precedência sobre dtype não numérico.",
                    ValueError,
                ),
                (
                    "size-before-dtype",
                    ("x",) * 33,
                    "Comprimento inválido tem precedência sobre dtype.",
                    ValueError,
                ),
            )
        )
        if encoder is not EncoderKind.BASIS:
            cases.extend(
                InvalidInputCase(f"invalid-{encoder.value}-{label}", encoder, values, reason, error)
                for label, values, reason, error in (
                    (
                        "boolean",
                        (True, False),
                        "Booleanos identificáveis não são features.",
                        TypeError,
                    ),
                    (
                        "mixed-boolean",
                        (True, 1.0),
                        "Booleano misto é identificado antes de coerção pelo NumPy.",
                        TypeError,
                    ),
                    (
                        "numpy-boolean",
                        np.array([True, False]),
                        "Array booleano continua identificável.",
                        TypeError,
                    ),
                    (
                        "boolean-before-size",
                        (True,) * 33,
                        "Booleano identificável em sequência precede comprimento inválido.",
                        TypeError,
                    ),
                    (
                        "array-size-before-boolean",
                        np.array([True] * 33),
                        "Comprimento de ndarray é validado antes de seu dtype booleano.",
                        ValueError,
                    ),
                )
            )
    return tuple(cases)


INVALID_INPUT_CASES: tuple[InvalidInputCase, ...] = _invalid_cases()


@dataclass(frozen=True, slots=True)
class ValidInputCase:
    """Entrada válida complementar, preservando tipo e representação originais."""

    id: str
    encoder: EncoderKind
    values: Any
    reason: str


@dataclass(frozen=True, slots=True)
class ValidInputResult:
    """Aceitação e correção semântica são registradas separadamente."""

    id: str
    encoder: EncoderKind
    reason: str
    accepted: bool
    passed: bool
    fidelity: float | None
    unexpected_error: str | None


VALID_INPUT_CASES: tuple[ValidInputCase, ...] = (
    ValidInputCase("valid-basis-int", EncoderKind.BASIS, (1, 0), "Bits inteiros exatos."),
    ValidInputCase("valid-basis-bool", EncoderKind.BASIS, (True, False), "Bits booleanos aceitos."),
    ValidInputCase("valid-basis-float", EncoderKind.BASIS, (1.0, 0.0), "Bits reais exatos."),
    ValidInputCase(
        "valid-basis-numpy-bool",
        EncoderKind.BASIS,
        np.array([True, False]),
        "dtype booleano aceito em Basis.",
    ),
    ValidInputCase(
        "valid-basis-numpy-int",
        EncoderKind.BASIS,
        np.array([1, 0], dtype=np.int8),
        "dtype inteiro aceito.",
    ),
    ValidInputCase(
        "valid-basis-max-size",
        EncoderKind.BASIS,
        (1, 0, 0, 1, 1),
        "Limite de cinco qubits, fora da grade experimental principal.",
    ),
    ValidInputCase(
        "valid-angle-outside-campaign",
        EncoderKind.ANGLE,
        (-3 * math.pi, 4 * math.pi),
        "A interface aceita reais finitos fora de [-pi, pi].",
    ),
    ValidInputCase("valid-angle-int", EncoderKind.ANGLE, (1, 0), "Inteiros representam ângulos."),
    ValidInputCase(
        "valid-angle-converted-boolean",
        EncoderKind.ANGLE,
        np.array([True, 0.5]),
        "O array já é float; a origem booleana não é identificável.",
    ),
    ValidInputCase(
        "valid-angle-max-size",
        EncoderKind.ANGLE,
        (0.1, -0.2, 0.3, -0.4, 0.5),
        "Limite de cinco qubits, fora da grade principal.",
    ),
    ValidInputCase("valid-amplitude-int", EncoderKind.AMPLITUDE, (1, -2), "Inteiros aceitos."),
    ValidInputCase(
        "valid-amplitude-converted-boolean",
        EncoderKind.AMPLITUDE,
        np.array([True, -0.5]),
        "Array já convertido para float pelo chamador.",
    ),
    ValidInputCase(
        "valid-amplitude-tiny",
        EncoderKind.AMPLITUDE,
        (1e-300, -2e-300),
        "Escala pequena representável e não nula.",
    ),
    ValidInputCase(
        "valid-amplitude-large",
        EncoderKind.AMPLITUDE,
        (1e308, -1e308),
        "Escala grande finita, com normalização estável.",
    ),
    ValidInputCase(
        "valid-amplitude-max-size",
        EncoderKind.AMPLITUDE,
        (1,) + (0,) * 31,
        "Limite de 32 componentes, fora da grade principal.",
    ),
)


def evaluate_invalid_case(
    case: InvalidInputCase, *, encode_fn: Callable[[Any], object] | None = None
) -> InvalidInputResult:
    """Exige o tipo de exceção definido no caso; não aceita tipos intercambiáveis."""
    encode = _ENCODE_BY_KIND[case.encoder] if encode_fn is None else encode_fn
    try:
        encode(case.values)
    except Exception as error:
        observed = type(error).__name__
        correct_type = type(error) is case.expected_exception
        return InvalidInputResult(
            case.id,
            case.encoder,
            case.reason,
            correct_type,
            None if correct_type else observed,
            case.expected_exception.__name__,
            observed,
        )
    return InvalidInputResult(
        case.id, case.encoder, case.reason, False, None, case.expected_exception.__name__, None
    )


def evaluate_valid_case(
    case: ValidInputCase, *, encode_fn: Callable[[Any], object] | None = None
) -> ValidInputResult:
    """Confere aceitação com os tipos originais e compara o estado com o oráculo."""
    encode = _ENCODE_BY_KIND[case.encoder] if encode_fn is None else encode_fn
    try:
        circuit = encode(case.values)
    except Exception as error:
        return ValidInputResult(
            case.id, case.encoder, case.reason, False, False, None, type(error).__name__
        )
    try:
        result = evaluate_case(case.id, case.encoder, case.values, encode_fn=lambda _: circuit)
    except Exception as error:
        return ValidInputResult(
            case.id, case.encoder, case.reason, True, False, None, type(error).__name__
        )
    return ValidInputResult(
        case.id, case.encoder, case.reason, True, result.passed, result.fidelity, None
    )


def run_invalid_inputs() -> tuple[InvalidInputResult, ...]:
    """Executa a qualificação de rejeição, sem alimentar escores de S1/S2/S3."""
    return tuple(evaluate_invalid_case(case) for case in INVALID_INPUT_CASES)


def run_valid_inputs() -> tuple[ValidInputResult, ...]:
    """Executa a qualificação de aceitação, separada da campanha experimental."""
    return tuple(evaluate_valid_case(case) for case in VALID_INPUT_CASES)
