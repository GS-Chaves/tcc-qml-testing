"""S1: lista fixa e ordenada de exemplos com referência conhecida.

Cobre, por encoder, as classes de entrada previstas no contrato: tamanhos
extremos, sinais mistos, ângulos notáveis e amplitudes cujo comprimento não é
potência de dois. Cada caso é comparado contra o oráculo independente de
qml_encoding.oracles através de qml_encoding.suites.common.evaluate_case.
"""

import math
from dataclasses import dataclass

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.common import DEFAULT_FIDELITY_TOLERANCE, SuiteResult, evaluate_case


@dataclass(frozen=True, slots=True)
class FixedCase:
    """Um caso de S1: entrada fixa, encoder e por que ela foi escolhida.

    Atributos:
        id: identificador estável do caso nos relatórios e nas evidências.
        encoder: contrato do encoder exercitado por esta entrada.
        values: entrada usada, na mesma ordem lógica aceita pelo encoder.
        note: razão didática da escolha, sem papel na execução do teste.
    """

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    note: str


S1_CASES: tuple[FixedCase, ...] = (
    FixedCase("s1-basis-single-zero", EncoderKind.BASIS, (0.0,), "Um qubit, estado |0>."),
    FixedCase("s1-basis-single-one", EncoderKind.BASIS, (1.0,), "Um qubit, estado |1>."),
    FixedCase(
        "s1-basis-three-bits-index-five",
        EncoderKind.BASIS,
        (1.0, 0.0, 1.0),
        "Três qubits, índice 5 de 8; cobre uma entrada assimétrica.",
    ),
    FixedCase(
        "s1-basis-five-bits-all-ones",
        EncoderKind.BASIS,
        (1.0, 1.0, 1.0, 1.0, 1.0),
        "Maior tamanho aceito pelo contrato, índice 31 de 32.",
    ),
    FixedCase("s1-angle-zero", EncoderKind.ANGLE, (0.0,), "RY(0) preserva |0>, caso degenerado."),
    FixedCase("s1-angle-pi", EncoderKind.ANGLE, (math.pi,), "RY(pi) leva exatamente a |1>."),
    FixedCase(
        "s1-angle-equal-superposition-pair",
        EncoderKind.ANGLE,
        (math.pi / 2, math.pi / 2),
        "Dois qubits em superposição igual; útil para conferir o produto tensorial.",
    ),
    FixedCase(
        "s1-angle-mixed-signs-three-qubits",
        EncoderKind.ANGLE,
        (-math.pi / 3, math.pi / 4, -1.1),
        "Três ângulos com sinais alternados, fora dos múltiplos notáveis de pi.",
    ),
    FixedCase(
        "s1-amplitude-equal-pair",
        EncoderKind.AMPLITUDE,
        (1.0, 1.0),
        "Menor entrada aceita, já potência de dois.",
    ),
    FixedCase(
        "s1-amplitude-mixed-signs-needs-padding",
        EncoderKind.AMPLITUDE,
        (1.0, -2.0, 3.0),
        "Sinais mistos e comprimento 3, que exige preenchimento até 4.",
    ),
    FixedCase(
        "s1-amplitude-single-negative-component",
        EncoderKind.AMPLITUDE,
        (0.0, -5.0),
        "Só uma amplitude não nula, negativa; o estado deve virar |1> com fase -1.",
    ),
    FixedCase(
        "s1-amplitude-large-magnitude",
        EncoderKind.AMPLITUDE,
        (1e150, 1e150, 1e150, 1e150),
        "Valores grandes que poderiam transbordar numa norma calculada sem cuidado.",
    ),
)


def run_s1(*, tolerance: float = DEFAULT_FIDELITY_TOLERANCE) -> tuple[SuiteResult, ...]:
    """Executa todos os casos fixos de S1, na ordem declarada em S1_CASES."""
    return tuple(
        evaluate_case(case.id, case.encoder, case.values, tolerance=tolerance) for case in S1_CASES
    )
