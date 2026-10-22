"""Elegibilidade independente dos mutantes em cada dimensão da campanha.

Uma testemunha refuta a equivalência; a sobrevivência de sondagens não a prova.
As entradas deste módulo não são obtidas de S1, S2 ou S3, nem ajustadas aos
resultados dessas suítes. Rejeições indevidas de entradas válidas são separadas
dos defeitos que produzem estados diferentes.
"""

import itertools
import math
from typing import Any

import numpy as np
from qiskit import QuantumCircuit

from qml_encoding.mutations import (
    ALL_MUTATION_CATALOG,
    CONTRACT_MUTATION_CATALOG,
    MUTATION_CATEGORIES,
    EncoderKind,
    InjectedInputRejection,
    MutationId,
    Witness,
    build_mutant,
)
from qml_encoding.observations import fidelity, logical_statevector
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis

# Distinta da seed de geração de S2/S3. Fixada antes da execução da campanha.
QUALIFICATION_SEED = 104729
_ORACLES = {
    EncoderKind.BASIS: expected_basis,
    EncoderKind.ANGLE: expected_angle,
    EncoderKind.AMPLITUDE: expected_amplitude,
}


def _equivalence_proof(mutation: MutationId, dimension: int) -> str | None:
    """Retorna somente argumentos decorrentes do código e de toda a dimensão."""
    if dimension == 1 and mutation in (
        MutationId.BASIS_REVERSE_FEATURES,
        MutationId.ANGLE_REVERSE_FEATURES,
    ):
        return "Um vetor de comprimento 1 é idêntico à sua inversão para toda entrada."
    if dimension == 2 and mutation is MutationId.AMPLITUDE_REVERSE_QUBIT_ORDER:
        return "Dois valores usam um único qubit: o laço de SWAP não executa nenhuma troca."
    if (
        mutation
        in (
            MutationId.AMPLITUDE_PREPEND_PADDING,
            MutationId.AMPLITUDE_REJECT_NON_POWER_TWO,
        )
        and dimension & (dimension - 1) == 0
    ):
        return (
            "A dimensão é potência de dois: nenhum zero é acrescentado e a restrição "
            "indevida de tamanho não é ativada; a preparação original é executada."
        )
    return None


def _qualification_probes(encoder: EncoderKind, dimension: int) -> list[Witness]:
    """Combina casos analíticos e sondagens reproduzíveis fora das suítes avaliadas."""
    if encoder is EncoderKind.BASIS:
        # O domínio binário é finito e pequeno. Ainda assim, a API só declara
        # equivalência mediante os argumentos explícitos acima, não pela amostra.
        return list(itertools.product((0, 1), repeat=dimension))

    encoder_tag = 1 if encoder is EncoderKind.ANGLE else 2
    rng = np.random.default_rng(
        np.random.SeedSequence([QUALIFICATION_SEED, encoder_tag, dimension])
    )
    probes: list[Witness] = []
    if encoder is EncoderKind.ANGLE:
        # Todas as testemunhas pertencem ao intervalo da campanha, embora o
        # contrato da interface aceite também outros reais finitos.
        probes.append(tuple((-1) ** index * (0.31 + 0.37 * index) for index in range(dimension)))
        probes.append(tuple(-0.5 for _ in range(dimension)))
        probes.append(tuple(0.5 for _ in range(dimension)))
        probes.append(tuple(0.0 for _ in range(dimension)))
        for index in range(dimension):
            isolated = [0.0] * dimension
            isolated[index] = 0.7
            probes.append(tuple(isolated))
        probes.extend(
            tuple(float(x) for x in row) for row in rng.uniform(-math.pi, math.pi, (8, dimension))
        )
    else:
        probes.append(tuple((-1) ** index * (index + 1.0) for index in range(dimension)))
        probes.append(tuple(index + 1.0 for index in range(dimension)))
        probes.append(tuple(1.0 for _ in range(dimension)))
        for index in range(dimension):
            isolated = [0.0] * dimension
            isolated[index] = 1.0
            probes.append(tuple(isolated))
        probes.extend(tuple(float(x) for x in row) for row in rng.normal(size=(8, dimension)))
    return probes


def _record(mutation: MutationId, dimension: int) -> dict[str, Any]:
    return {
        "mutation_id": mutation.value,
        "encoder": ALL_MUTATION_CATALOG[mutation].encoder.value,
        "dimension": dimension,
        "status": "unresolved",
        "category": MUTATION_CATEGORIES[mutation],
        "witness": None,
        "justification": "",
        "fidelity": None,
        "detection_mode": "none",
        "probe_count": 0,
        "qualification_seed": QUALIFICATION_SEED,
        # Ambos violam o original, mas são o mesmo defeito no estrato de um bit.
        "equivalent_to_mutant": (
            MutationId.BASIS_OMIT_FIRST_X.value
            if mutation is MutationId.BASIS_OMIT_LAST_X and dimension == 1
            else None
        ),
    }


def _qualify_one(mutation: MutationId, dimension: int, tolerance: float) -> dict[str, Any]:
    specification = ALL_MUTATION_CATALOG[mutation]
    encoder = specification.encoder
    record = _record(mutation, dimension)
    minimum, maximum = (2, 32) if encoder is EncoderKind.AMPLITUDE else (1, 5)
    if (
        isinstance(dimension, bool)
        or not isinstance(dimension, int)
        or not minimum <= dimension <= maximum
    ):
        record.update(
            status="invalid",
            justification=f"Dimensão fora do contrato do encoder: intervalo {minimum}..{maximum}.",
            detection_mode="qualification_error",
        )
        return record

    if record["equivalent_to_mutant"] is not None:
        record.update(
            status="duplicate",
            justification=(
                "Com um único bit, o primeiro e o último índice são zero. "
                "Omitir o último X executa exatamente a mesma transformação de "
                "basis_omit_first_x para toda entrada do estrato. Não é equivalente ao original."
            ),
            detection_mode="proof",
        )
        return record

    proof = _equivalence_proof(mutation, dimension)
    if proof is not None:
        record.update(status="equivalent", justification=proof, detection_mode="proof")
        return record

    for values in _qualification_probes(encoder, dimension):
        record["probe_count"] += 1
        try:
            # O oráculo valida a entrada de forma independente antes de se
            # interpretar uma exceção do mutante como violação do contrato.
            expected = _ORACLES[encoder](values)
            try:
                circuit = build_mutant(encoder, values, mutation)
            except ValueError as error:
                declared_rejection = (
                    mutation in CONTRACT_MUTATION_CATALOG
                    and isinstance(error, InjectedInputRejection)
                ) or (mutation is MutationId.AMPLITUDE_DROP_LAST_COMPONENT and not any(values[:-1]))
                if not declared_rejection:
                    raise
                record.update(
                    status="eligible",
                    witness=list(values),
                    fidelity=None,
                    justification=(
                        "O oráculo independente aceita a entrada, mas o defeito declarado "
                        f"provoca rejeição: {type(error).__name__}: {error}"
                    ),
                    detection_mode="exception",
                )
                return record

            if not isinstance(circuit, QuantumCircuit):
                raise TypeError("Mutation builder did not return a QuantumCircuit.")
            expected_qubits = (len(expected) - 1).bit_length()
            if circuit.num_qubits != expected_qubits:
                record.update(
                    status="eligible",
                    witness=list(values),
                    fidelity=None,
                    justification=(
                        f"O contrato exige {expected_qubits} qubits; "
                        f"o circuito devolveu {circuit.num_qubits}."
                    ),
                    detection_mode="dimension",
                )
                return record
            actual = logical_statevector(circuit)
            score = fidelity(expected, actual)
            record["fidelity"] = score
            if 1.0 - score > tolerance:
                record.update(
                    status="eligible",
                    witness=list(values),
                    justification=(
                        "Testemunha independente no estrato: a infidelidade "
                        f"{1.0 - score:.12g} excede a tolerância {tolerance:.12g}."
                    ),
                    detection_mode="state",
                )
                return record
        except Exception as error:
            # Uma falha não prevista no mecanismo de injeção/observação não
            # constitui evidência de eficácia de nenhuma suíte.
            record.update(
                status="invalid",
                fidelity=None,
                justification=f"Falha na qualificação: {type(error).__name__}: {error}",
                detection_mode="qualification_error",
            )
            return record

    record.update(
        justification=(
            "Nenhuma sondagem produziu uma diferença acima da tolerância. "
            "Isso não demonstra equivalência; o estrato permanece não resolvido."
        ),
        fidelity=None,
    )
    return record


def qualify_mutants(
    grid: dict[EncoderKind, tuple[int, ...]], *, tolerance: float = 1e-10
) -> list[dict[str, Any]]:
    """Classifica cada mutante em cada dimensão compatível, antes de aplicar as suítes.

    Somente ``eligible`` entra no denominador da pontuação de mutação. ``equivalent``
    exige argumento explícito válido para todo o estrato. ``duplicate`` identifica
    uma transformação idêntica a outro mutante, com prova e ID canônico, evitando
    contar duas vezes o mesmo defeito naquela dimensão. ``unresolved`` significa
    ausência de testemunha nas sondagens, e ``invalid`` registra falhas inesperadas
    da qualificação ou dimensões fora do contrato. Controles equivalentes não são
    candidatos a mutantes e permanecem em seu catálogo próprio.
    """
    if not math.isfinite(tolerance) or not 0.0 < tolerance < 1.0:
        raise ValueError(
            "Qualification tolerance must be finite and strictly between zero and one."
        )
    if any(not isinstance(encoder, EncoderKind) for encoder in grid):
        raise TypeError("Grid keys must be EncoderKind members.")
    return [
        _qualify_one(mutation, dimension, tolerance)
        for mutation, specification in ALL_MUTATION_CATALOG.items()
        for dimension in grid.get(specification.encoder, ())
    ]
