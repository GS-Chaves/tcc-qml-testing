"""Verificação dos casos de S1 e qualificação separada das testemunhas do catálogo."""

import pytest

from qml_encoding.mutations import MUTATION_CATALOG, EncoderKind, MutationId, build_mutant
from qml_encoding.observations import fidelity, logical_statevector
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis
from qml_encoding.suites.common import evaluate_case
from qml_encoding.suites.s1_fixed import S1_CASES, run_s1

_ORACLE_BY_KIND = {
    EncoderKind.BASIS: expected_basis,
    EncoderKind.ANGLE: expected_angle,
    EncoderKind.AMPLITUDE: expected_amplitude,
}


def test_s1_cases_cover_all_three_encoders():
    encoders = {case.encoder for case in S1_CASES}
    assert len(encoders) == 3


def test_s1_case_ids_are_unique():
    ids = [case.id for case in S1_CASES]
    assert len(ids) == len(set(ids))


def test_s1_passes_every_case_against_the_reference_encoders():
    results = run_s1()
    assert len(results) == len(S1_CASES)
    assert all(result.passed for result in results)
    assert all(result.fidelity >= 1.0 - 1e-9 for result in results)


def test_s1_basis_cases_detect_reversed_feature_order():
    """Exercita a cobertura posicional usando somente as entradas reais de S1."""

    def reversed_basis(values):
        return build_mutant(EncoderKind.BASIS, values, MutationId.BASIS_REVERSE_FEATURES)

    results = [
        evaluate_case(case.id, case.encoder, case.values, encode_fn=reversed_basis)
        for case in S1_CASES
        if case.encoder is EncoderKind.BASIS
    ]
    assert any(not result.passed for result in results)


@pytest.mark.parametrize("mutation_id", list(MUTATION_CATALOG))
def test_catalog_witnesses_reveal_their_mutants_against_the_oracle(mutation_id):
    """Qualifica testemunhas do catálogo; não mede a detecção dos casos de S1 ou S3."""
    spec = MUTATION_CATALOG[mutation_id]
    circuit = build_mutant(spec.encoder, spec.witness, mutation_id)
    mutant_state = logical_statevector(circuit)
    expected_state = _ORACLE_BY_KIND[spec.encoder](spec.witness)
    score = fidelity(expected_state, mutant_state)
    assert score < 1.0 - 1e-9, (
        f"A testemunha de {mutation_id.value} não revelou o mutante pela fidelidade."
    )
