"""S2: mistura reproduzível de classes estruturadas e sorteio uniforme.

Cada bloco de quatro amostras em um estrato percorre as classes declaradas em
CLASS_CYCLE_BY_ENCODER. A classe depende do índice; posições, sinais e magnitudes
permitidos pela classe usam um fluxo independente por (semente, encoder, tamanho).
Assim, ampliar a amostra preserva seus prefixos e reordenar a grade não os altera.
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.common import DEFAULT_FIDELITY_TOLERANCE, SuiteResult, evaluate_case

DEFAULT_SEED = 2024
DEFAULT_SAMPLES_PER_SIZE = 5
GENERATOR_VERSION = "structured-strata-v1"
BASIS_SIZES: tuple[int, ...] = (1, 2, 3, 4)
ANGLE_SIZES: tuple[int, ...] = (1, 2, 3, 4)
AMPLITUDE_SIZES: tuple[int, ...] = (2, 3, 4, 5, 8, 9, 16)
CLASS_CYCLE_BY_ENCODER = {
    EncoderKind.BASIS: ("boundary", "one_hot", "ordered_bits", "uniform"),
    EncoderKind.ANGLE: ("boundary", "sparse_notable", "ordered_mixed", "uniform"),
    EncoderKind.AMPLITUDE: ("unit_sparse", "signed_sparse", "ordered_mixed", "uniform"),
}
_STREAM_ID_BY_ENCODER = {
    EncoderKind.BASIS: 1,
    EncoderKind.ANGLE: 2,
    EncoderKind.AMPLITUDE: 3,
}


@dataclass(frozen=True, slots=True)
class GeneratedCase:
    """Entrada gerada e classe de origem, sem inferir a classe a partir do resultado."""

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    class_label: str = "uniform"


def _stratum_generator(seed: int, encoder: EncoderKind, size: int) -> np.random.Generator:
    """Cria um fluxo cuja identidade independe do consumo nos outros estratos."""
    sequence = np.random.SeedSequence(seed, spawn_key=(_STREAM_ID_BY_ENCODER[encoder], size))
    return np.random.default_rng(sequence)


def _basis_values(generator: np.random.Generator, size: int, sample: int) -> NDArray[np.float64]:
    category = sample % 4
    if category == 0:
        return np.full(size, float((sample // 4) % 2))
    if category == 1:
        values = np.zeros(size, dtype=np.float64)
        values[int(generator.integers(size))] = 1.0
        return values
    values = generator.integers(0, 2, size=size).astype(np.float64)
    if category == 2 and size > 1:
        # Extremos diferentes produzem uma entrada não palindrômica em qualquer tamanho >1.
        values[0], values[-1] = 1.0, 0.0
    return values


def _angle_values(generator: np.random.Generator, size: int, sample: int) -> NDArray[np.float64]:
    category = sample % 4
    if category == 0:
        # Inclui extremos exatos; em n=1 alterna o extremo a cada bloco completo.
        return np.array([(-1.0) ** (index + sample // 4 + 1) * np.pi for index in range(size)])
    if category == 1:
        values = np.zeros(size, dtype=np.float64)
        values[int(generator.integers(size))] = float(
            generator.choice((-np.pi / 2, -np.pi / 4, np.pi / 4, np.pi / 2))
        )
        return values
    if category == 2:
        magnitudes = np.sort(generator.uniform(np.pi / 16, 15 * np.pi / 16, size=size))
        return magnitudes * np.array([(-1.0) ** index for index in range(size)])
    return generator.uniform(-np.pi, np.pi, size=size)


def _amplitude_values(
    generator: np.random.Generator, size: int, sample: int
) -> NDArray[np.float64]:
    category = sample % 4
    if category == 0:
        values = np.zeros(size, dtype=np.float64)
        values[int(generator.integers(size))] = float(generator.choice((-1, 1)))
        return values
    if category == 1:
        values = np.zeros(size, dtype=np.float64)
        positions = generator.choice(size, size=2, replace=False)
        values[positions] = generator.uniform(0.25, 1.0, size=2) * np.array([1.0, -1.0])
        return values
    if category == 2:
        magnitudes = np.sort(generator.uniform(0.125, 1.0, size=size))
        return magnitudes * np.array([(-1.0) ** index for index in range(size)])
    values = generator.uniform(-1.0, 1.0, size=size)
    while not np.any(values):
        values = generator.uniform(-1.0, 1.0, size=size)
    return values


def generate_s2_cases(
    seed: int = DEFAULT_SEED, samples_per_size: int = DEFAULT_SAMPLES_PER_SIZE
) -> tuple[GeneratedCase, ...]:
    """Gera a mistura declarada, com prefixos estáveis em cada estrato.

    Um bloco completo contém 1/4 de cada classe; um prefixo incompleto segue a
    ordem de CLASS_CYCLE_BY_ENCODER. Basis uniforme usa bits equiprováveis;
    Angle uniforme usa [-pi, pi) e sua classe de fronteira inclui +-pi exatos;
    Amplitude uniforme usa [-1, 1), repetindo somente o vetor inteiramente nulo.
    As classes estruturadas mantêm Amplitude em [-1, 1]. Escalas extremas são
    exercitadas em S1 e na qualificação complementar, sem alterar esta distribuição.
    Registrar GENERATOR_VERSION e as entradas efetivas é necessário para replay.
    """
    if samples_per_size < 0:
        raise ValueError("samples_per_size deve ser maior ou igual a zero.")
    cases: list[GeneratedCase] = []
    for encoder, sizes, generate_values in (
        (EncoderKind.BASIS, BASIS_SIZES, _basis_values),
        (EncoderKind.ANGLE, ANGLE_SIZES, _angle_values),
        (EncoderKind.AMPLITUDE, AMPLITUDE_SIZES, _amplitude_values),
    ):
        for size in sizes:
            generator = _stratum_generator(seed, encoder, size)
            for sample in range(samples_per_size):
                values = generate_values(generator, size, sample)
                cases.append(
                    GeneratedCase(
                        f"s2-{encoder.value}-{size}-{sample}",
                        encoder,
                        tuple(float(value) for value in values),
                        CLASS_CYCLE_BY_ENCODER[encoder][sample % 4],
                    )
                )
    return tuple(cases)


def run_s2(
    *,
    seed: int = DEFAULT_SEED,
    samples_per_size: int = DEFAULT_SAMPLES_PER_SIZE,
    tolerance: float = DEFAULT_FIDELITY_TOLERANCE,
) -> tuple[SuiteResult, ...]:
    """Gera as entradas de S2 e compara cada uma contra o oráculo do seu encoder."""
    cases = generate_s2_cases(seed=seed, samples_per_size=samples_per_size)
    return tuple(
        evaluate_case(case.id, case.encoder, case.values, tolerance=tolerance) for case in cases
    )
