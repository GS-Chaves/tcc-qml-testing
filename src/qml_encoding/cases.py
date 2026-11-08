"""Entradas pequenas e reproduzíveis usadas na qualificação dos encoders."""

from dataclasses import dataclass
from enum import Enum

import numpy as np

from qml_encoding.mutations import CONTROL_CATALOG, MUTATION_CATALOG, EncoderKind

DEFAULT_SEED = 1729
DEFAULT_CASES_PER_SIZE = 8
MAX_CASES_PER_SIZE = 64


class CaseSource(Enum):
    """Distingue exemplos calculáveis de entradas geradas com semente."""

    EXHAUSTIVE = "exhaustive"
    KNOWN = "known"
    GENERATED = "generated"
    NUMERICAL_BOUNDARY = "numerical_boundary"
    CATALOG = "catalog"


@dataclass(frozen=True)
class QualificationCase:
    """Guarda uma entrada imutável e sua origem no conjunto de qualificação.

    Atributos:
        id: Identificador estável do caso nos arquivos de evidência.
        encoder: Contrato do encoder que deve ser verificado com estes valores.
        values: Entrada clássica em uma tupla, para impedir alterações nos valores do caso.
        source: Forma de escolha da entrada, como enumeração completa ou geração com semente.
    """

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    source: CaseSource


def qualification_cases(
    seed: int = DEFAULT_SEED, cases_per_size: int = DEFAULT_CASES_PER_SIZE
) -> tuple[QualificationCase, ...]:
    """Gera entradas dos originais para todos os tamanhos aceitos, sem usar os oráculos.

    A semente determina as entradas geradas; cases_per_size vale separadamente para cada
    tamanho de Angle e Amplitude. Exemplos conhecidos e entradas do catálogo sempre entram.
    """
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("A semente deve ser um inteiro entre 0 e 4294967295.")
    if type(cases_per_size) is not int or not 0 <= cases_per_size <= MAX_CASES_PER_SIZE:
        raise ValueError(f"Use entre 0 e {MAX_CASES_PER_SIZE} casos gerados por tamanho.")
    # O gerador local reproduz as entradas sem alterar o gerador aleatório global do NumPy.
    generator = np.random.default_rng(seed)
    cases: list[QualificationCase] = []
    for size in range(1, 6):
        for value in range(2**size):
            # Bits com largura fixa enumeram as entradas com a primeira posição mais significativa.
            bits = tuple(float(bit) for bit in f"{value:0{size}b}")
            cases.append(
                QualificationCase(
                    f"basis-{size}-{value}", EncoderKind.BASIS, bits, CaseSource.EXHAUSTIVE
                )
            )
        # As três primeiras entradas preparam |0>, |1> e superposição igual em cada qubit.
        # Ângulos distintos com sinais expõem também erros de ordem e sentido da rotação.
        angles = [
            (0.0,) * size,
            (float(np.pi),) * size,
            (float(np.pi / 2),) * size,
            tuple((-1.0) ** index * (index + 1) / 3 for index in range(size)),
        ]
        for index, values in enumerate(angles):
            cases.append(
                QualificationCase(
                    f"angle-{size}-known-{index}", EncoderKind.ANGLE, values, CaseSource.KNOWN
                )
            )
        for index in range(cases_per_size):
            # A distribuição uniforme em radianos cobre ambos os sentidos, sem reescalar a entrada.
            values = tuple(float(x) for x in generator.uniform(-2 * np.pi, 2 * np.pi, size))
            cases.append(
                QualificationCase(
                    f"angle-{size}-generated-{index}",
                    EncoderKind.ANGLE,
                    values,
                    CaseSource.GENERATED,
                )
            )
    # size conta valores, não qubits; tamanhos fora das potências de dois exigem zeros ao final.
    for size in range(2, 33):
        # Extremos isolados, pesos iguais e sinais alternados exercitam ramos distintos da árvore.
        amplitudes = [
            (1.0,) + (0.0,) * (size - 1),
            (0.0,) * (size - 1) + (-1.0,),
            (1.0,) * size,
            tuple((-1.0) ** index * (index + 1) for index in range(size)),
        ]
        for index, values in enumerate(amplitudes):
            cases.append(
                QualificationCase(
                    f"amplitude-{size}-known-{index}",
                    EncoderKind.AMPLITUDE,
                    values,
                    CaseSource.KNOWN,
                )
            )
        for index in range(cases_per_size):
            # A normal padrão fornece sinais e pesos relativos variados antes da codificação.
            values = tuple(float(x) for x in generator.normal(size=size))
            cases.append(
                QualificationCase(
                    f"amplitude-{size}-generated-{index}",
                    EncoderKind.AMPLITUDE,
                    values,
                    CaseSource.GENERATED,
                )
            )
    # Estes extremos expõem transbordamento ou perda de valores em somas diretas de quadrados.
    # Incluem subnormais, escalas muito diferentes e vetores pequenos com sinais.
    boundaries = [
        (1e308, 1e308, 1e308, 1e308),
        (1e-300, 0.0, 0.0, 0.0),
        (5e-324, -5e-324),
        (1e308, 1.0, -1e308),
        (-1e-300, 2e-300, 3e-300),
    ]
    for index, values in enumerate(boundaries):
        cases.append(
            QualificationCase(
                f"amplitude-boundary-{index}",
                EncoderKind.AMPLITUDE,
                values,
                CaseSource.NUMERICAL_BOUNDARY,
            )
        )
    # Cada entrada do catálogo deve passar no encoder original antes da avaliação dos mutantes.
    # Usar encoder e valores como chave permite aproveitar um caso original que já exista.
    signatures = {(case.encoder, case.values) for case in cases}
    catalog_cases = [
        (f"{spec.id.value}-{label}", spec.encoder, values)
        for spec in MUTATION_CATALOG.values()
        for label, values in (("witness", spec.witness), ("unchanged", spec.unchanged_input))
        if values is not None
    ]
    catalog_cases.extend(
        (control.id.value, control.encoder, control.witness) for control in CONTROL_CATALOG.values()
    )
    for identifier, encoder, values in catalog_cases:
        signature = (encoder, values)
        if signature not in signatures:
            cases.append(
                QualificationCase(
                    f"baseline-catalog-{identifier}", encoder, values, CaseSource.CATALOG
                )
            )
            signatures.add(signature)
    return tuple(cases)
