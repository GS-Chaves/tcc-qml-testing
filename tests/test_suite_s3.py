"""As seis relações metamórficas de S3, isoladas e sobre a execução completa."""

import math

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites import s3_metamorphic
from qml_encoding.suites.s2_generated import generate_s2_cases
from qml_encoding.suites.s3_metamorphic import S3_RELATIONS, evaluate_relation, run_s3


def test_s3_declares_exactly_six_relations_across_the_three_encoders():
    assert len(S3_RELATIONS) == 6
    encoders = [encoder for encoder, _relation in S3_RELATIONS]
    assert encoders.count(EncoderKind.BASIS) == 2
    assert encoders.count(EncoderKind.ANGLE) == 2
    assert encoders.count(EncoderKind.AMPLITUDE) == 2


def test_basis_bit_flip_detects_the_expected_follow_up_state():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_bit_flip", (1.0, 0.0))
    assert result.applicable
    assert result.follow_up_values == (0.0, 0.0)
    assert result.passed


def test_basis_swap_positions_is_not_applicable_when_bits_are_equal():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_swap_positions", (1.0, 1.0))
    assert not result.applicable
    assert result.follow_up_values is None
    assert result.passed is None


def test_basis_swap_positions_is_applicable_when_bits_differ():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_swap_positions", (1.0, 0.0))
    assert result.applicable
    assert result.follow_up_values == (0.0, 1.0)
    assert result.passed


@pytest.mark.parametrize("n_qubits", [1, 2, 3, 4, 5])
def test_basis_bit_flip_matches_x_on_a_complex_superposition(n_qubits):
    generator = np.random.default_rng(321 + n_qubits)
    source = generator.normal(size=2**n_qubits) + 1j * generator.normal(size=2**n_qubits)
    source /= np.linalg.norm(source)
    original = source.copy()
    operation = QuantumCircuit(n_qubits)
    # O vetor lógico coloca a primeira característica no fator mais significativo.
    operation.x(n_qubits - 1)
    expected = Statevector(source).evolve(operation).data

    predicted = s3_metamorphic._predict_basis_bit_flip(source)

    np.testing.assert_allclose(predicted, expected, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(source, original)


@pytest.mark.parametrize("n_qubits", [2, 3, 4, 5])
def test_basis_swap_matches_swap_on_a_complex_superposition(n_qubits):
    generator = np.random.default_rng(654 + n_qubits)
    source = generator.normal(size=2**n_qubits) + 1j * generator.normal(size=2**n_qubits)
    source /= np.linalg.norm(source)
    original = source.copy()
    operation = QuantumCircuit(n_qubits)
    operation.swap(0, n_qubits - 1)
    expected = Statevector(source).evolve(operation).data

    predicted = s3_metamorphic._predict_basis_swap_positions(source)

    np.testing.assert_allclose(predicted, expected, rtol=0, atol=1e-12)
    np.testing.assert_array_equal(source, original)


@pytest.mark.parametrize("preserves_relation", [False, True])
def test_basis_bit_flip_judges_observed_superposition_without_projection(
    monkeypatch, preserves_relation
):
    def faulty_encoder(values):
        circuit = QuantumCircuit(1)
        # A origem é sqrt(.6)|0> + sqrt(.4)|1>, sem empate entre amplitudes.
        if values[0] == 0 or preserves_relation:
            circuit.ry(2 * math.acos(math.sqrt(0.6)), 0)
        if values[0] == 1:
            circuit.x(0)
        return circuit

    monkeypatch.setitem(s3_metamorphic._ENCODE_BY_KIND, EncoderKind.BASIS, faulty_encoder)

    result = evaluate_relation("superposition", EncoderKind.BASIS, "basis_bit_flip", (0.0,))

    assert result.passed is preserves_relation
    assert result.fidelity == pytest.approx(1.0 if preserves_relation else 0.6)


def test_angle_negate_relation_holds_for_a_known_pair():
    result = evaluate_relation("case", EncoderKind.ANGLE, "angle_negate", (math.pi / 3, -1.1))
    assert result.applicable
    assert result.passed


def test_angle_bounded_shift_holds_for_a_known_angle():
    result = evaluate_relation(
        "case", EncoderKind.ANGLE, "angle_bounded_shift", (math.pi / 4, -1.1)
    )
    assert result.applicable
    assert result.passed


def test_angle_bounded_shift_is_not_applicable_outside_the_experimental_range():
    result = evaluate_relation("case", EncoderKind.ANGLE, "angle_bounded_shift", (4.0,))
    assert not result.applicable


def test_amplitude_positive_scale_preserves_the_normalized_state():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_positive_scale", (1.0, -2.0, 3.0)
    )
    assert result.applicable
    assert result.passed


def test_amplitude_permute_components_is_not_applicable_for_a_single_value():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_permute_components", (1.0,)
    )
    assert not result.applicable


def test_amplitude_permute_components_is_applicable_for_two_values():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_permute_components", (0.0, 1.0)
    )
    assert result.applicable
    assert result.passed


def test_run_s3_only_marks_failures_when_applicable():
    results = run_s3(samples_per_size=2)
    assert len(results) > 0
    for result in results:
        if not result.applicable:
            assert result.passed is None
        else:
            assert result.passed is not None
            assert result.passed, f"{result.id} falhou a relação {result.relation}."


@pytest.mark.parametrize("relation", [relation for _encoder, relation in S3_RELATIONS])
def test_every_declared_relation_is_exercised_by_run_s3(relation):
    results = run_s3(samples_per_size=2)
    assert any(result.relation == relation for result in results)


def test_default_s3_generated_sources_match_default_s2_inputs():
    s2_cases = {case.id: case for case in generate_s2_cases()}
    generated_ids = set()

    for result in run_s3():
        source_id = result.id.split("::", 1)[1]
        if source_id.startswith("s2-"):
            generated_ids.add(source_id)
            assert result.encoder == s2_cases[source_id].encoder
            assert result.source_values == s2_cases[source_id].values

    expected_ids = {case.id for case in generate_s2_cases(samples_per_size=2)}
    assert generated_ids == expected_ids
    assert generated_ids
