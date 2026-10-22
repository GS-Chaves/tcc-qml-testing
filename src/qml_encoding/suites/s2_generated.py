"""S2: geradores reproduzíveis e propriedades diretas derivadas dos contratos.

A mesma semente sempre produz as mesmas entradas (generate_s2_cases), para que
a execução seja reproduzível e as entradas usadas possam ser registradas como
evidência. run_s2 soma a comparação por fidelidade contra o oráculo; a
dimensão e a norma unitária já são verificadas dentro de evaluate_case, pois
fazem parte do contrato conferido por observations.validate_state.
"""

from dataclasses import dataclass

import numpy as np

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.common import DEFAULT_FIDELITY_TOLERANCE, SuiteResult, evaluate_case

DEFAULT_SEED = 2024
DEFAULT_SAMPLES_PER_SIZE = 5
# Grade alinhada ao piloto definido em docs/metodologia_experimental.md (02/10/2026).
BASIS_SIZES: tuple[int, ...] = (1, 2, 3, 4)
ANGLE_SIZES: tuple[int, ...] = (1, 2, 3, 4)
AMPLITUDE_SIZES: tuple[int, ...] = (2, 3, 4, 5, 8, 9, 16)
# Identificadores persistentes: não dependem de hash nem da ordem dos encoders.
_STREAM_ID_BY_ENCODER = {
    EncoderKind.BASIS: 1,
    EncoderKind.ANGLE: 2,
    EncoderKind.AMPLITUDE: 3,
}


@dataclass(frozen=True, slots=True)
class GeneratedCase:
    """Uma entrada gerada por S2, já amarrada ao encoder e ao identificador do caso."""

    id: str
    encoder: EncoderKind
    values: tuple[float, ...]


def _stratum_generator(seed: int, encoder: EncoderKind, size: int) -> np.random.Generator:
    """Cria um fluxo cuja identidade independe do consumo nos outros estratos."""
    sequence = np.random.SeedSequence(seed, spawn_key=(_STREAM_ID_BY_ENCODER[encoder], size))
    return np.random.default_rng(sequence)


def _generate_basis_cases(seed: int, samples_per_size: int) -> list[GeneratedCase]:
    cases: list[GeneratedCase] = []
    for size in BASIS_SIZES:
        generator = _stratum_generator(seed, EncoderKind.BASIS, size)
        for sample in range(samples_per_size):
            bits = tuple(float(bit) for bit in generator.integers(0, 2, size=size))
            cases.append(GeneratedCase(f"s2-basis-{size}-{sample}", EncoderKind.BASIS, bits))
    return cases


def _generate_angle_cases(seed: int, samples_per_size: int) -> list[GeneratedCase]:
    cases: list[GeneratedCase] = []
    for size in ANGLE_SIZES:
        generator = _stratum_generator(seed, EncoderKind.ANGLE, size)
        for sample in range(samples_per_size):
            # Faixa experimental de Angle; a interface também aceita ângulos finitos fora dela.
            angles = generator.uniform(-np.pi, np.pi, size=size)
            cases.append(
                GeneratedCase(
                    f"s2-angle-{size}-{sample}",
                    EncoderKind.ANGLE,
                    tuple(float(angle) for angle in angles),
                )
            )
    return cases


def _generate_amplitude_cases(seed: int, samples_per_size: int) -> list[GeneratedCase]:
    cases: list[GeneratedCase] = []
    for size in AMPLITUDE_SIZES:
        generator = _stratum_generator(seed, EncoderKind.AMPLITUDE, size)
        for sample in range(samples_per_size):
            # Repete o sorteio só quando o vetor sai todo nulo; isso é raro e não
            # introduz viés relevante nas distribuições exercitadas.
            values = generator.uniform(-10.0, 10.0, size=size)
            while not np.any(values):
                values = generator.uniform(-10.0, 10.0, size=size)
            cases.append(
                GeneratedCase(
                    f"s2-amplitude-{size}-{sample}",
                    EncoderKind.AMPLITUDE,
                    tuple(float(value) for value in values),
                )
            )
    return cases


def generate_s2_cases(
    seed: int = DEFAULT_SEED, samples_per_size: int = DEFAULT_SAMPLES_PER_SIZE
) -> tuple[GeneratedCase, ...]:
    """Gera as entradas de S2 com uma semente fixa, para reprodutibilidade e evidência.

    `samples_per_size` vale separadamente para cada tamanho de cada encoder;
    descartes (o re-sorteio de um vetor de amplitude todo nulo) não reduzem a
    quantidade final de casos, só substituem a entrada sorteada.

    Cada par (encoder, tamanho) tem um fluxo próprio derivado de `seed`. Assim,
    diminuir a quantidade preserva o prefixo em cada estrato, inclusive quando
    S3 solicita menos origens que S2. Reordenar ou ampliar a grade não altera as
    entradas dos estratos existentes. A revisão do gerador e os valores efetivos
    devem ser registrados: esta divisão em fluxos muda os sorteios da versão
    anterior, que usava um único fluxo para todos os estratos.
    """
    if samples_per_size < 0:
        raise ValueError("samples_per_size deve ser maior ou igual a zero.")
    return tuple(
        (
            *_generate_basis_cases(seed, samples_per_size),
            *_generate_angle_cases(seed, samples_per_size),
            *_generate_amplitude_cases(seed, samples_per_size),
        )
    )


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
