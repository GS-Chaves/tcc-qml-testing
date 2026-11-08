"""S1: grade fixa de classes escolhidas a partir dos contratos, sem sorteios.

A grade principal inclui Basis/Angle n=1..4 e Amplitude d=2,3,4,5,8,9,16.
Basis n=1 esgota suas duas entradas possíveis; não duplica entradas para aparentar
quatro casos distintos. Os outros estratos têm ao menos quatro casos. As classes
são definidas por propriedades da entrada, independentemente dos mutantes.
"""

import math
from dataclasses import dataclass

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.common import DEFAULT_FIDELITY_TOLERANCE, SuiteResult, evaluate_case


@dataclass(frozen=True, slots=True)
class FixedCase:
    """Entrada fixa com classe e justificativa explícitas para rastreabilidade."""

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    note: str
    class_label: str = "fixed"


def _fixed_cases() -> tuple[FixedCase, ...]:
    """Expande uma tabela finita de regras determinísticas, sem consultar mutantes."""
    cases: list[FixedCase] = []
    for size in (1, 2, 3, 4):
        basis_classes = [
            ("all_zero", (0.0,) * size, "Fronteira inferior do índice binário."),
            ("all_one", (1.0,) * size, "Fronteira superior do índice binário."),
        ]
        if size > 1:
            basis_classes.extend(
                [
                    ("first_bit", (1.0,) + (0.0,) * (size - 1), "Primeira posição ativa."),
                    ("last_bit", (0.0,) * (size - 1) + (1.0,), "Última posição ativa."),
                ]
            )
        cases.extend(
            FixedCase(f"s1-basis-{size}-{label}", EncoderKind.BASIS, values, note, label)
            for label, values, note in basis_classes
        )
        angle_classes = (
            ("zero", (0.0,) * size, "Identidade em todas as posições."),
            ("negative_boundary", (-math.pi,) * size, "Extremo inferior da campanha."),
            ("positive_boundary", (math.pi,) * size, "Extremo superior da campanha."),
            (
                "sparse_notable",
                (0.0,) * (size - 1) + (math.pi / 2,),
                "Uma rotação notável na última posição; demais posições são zero.",
            ),
            (
                "ordered_mixed",
                tuple(
                    (-1.0) ** (index + 1) * (index + 1) * math.pi / (2 * (size + 1))
                    for index in range(size)
                ),
                "Magnitudes crescentes e sinais alternados, preservando a ordem lógica.",
            ),
        )
        cases.extend(
            FixedCase(f"s1-angle-{size}-{label}", EncoderKind.ANGLE, values, note, label)
            for label, values, note in angle_classes
        )
    for size in (2, 3, 4, 5, 8, 9, 16):
        ordered = tuple((-1.0) ** index * (index + 1) / size for index in range(size))
        amplitude_classes = (
            ("unit_first", (1.0,) + (0.0,) * (size - 1), "Uma componente não nula."),
            (
                "signed_sparse",
                (1.0,) + (0.0,) * (size - 2) + (-0.5,),
                "Extremidades não nulas com sinais e magnitudes diferentes.",
            ),
            (
                "ordered_mixed",
                ordered,
                "Magnitudes crescentes, sinais alternados e ordem explícita.",
            ),
            (
                "large_equal",
                (1e150,) * size,
                "Escala grande e amplitudes iguais; testa normalização numericamente estável.",
            ),
            (
                "tiny_ordered",
                tuple(1e-150 * value for value in ordered),
                "Escala pequena não nula; mantém sinais e magnitudes relativas.",
            ),
        )
        cases.extend(
            FixedCase(f"s1-amplitude-{size}-{label}", EncoderKind.AMPLITUDE, values, note, label)
            for label, values, note in amplitude_classes
        )
    return tuple(cases)


S1_CASES: tuple[FixedCase, ...] = _fixed_cases()


def run_s1(*, tolerance: float = DEFAULT_FIDELITY_TOLERANCE) -> tuple[SuiteResult, ...]:
    """Executa todos os casos fixos de S1, na ordem declarada em S1_CASES."""
    return tuple(
        evaluate_case(case.id, case.encoder, case.values, tolerance=tolerance) for case in S1_CASES
    )
