"""As seis relações metamórficas de S3, isoladas e sobre a execução completa."""

import math

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites import s3_metamorphic
from qml_encoding.suites.s2_generated import ANGLE_SIZES, BASIS_SIZES, generate_s2_cases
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
    assert any(
        result.relation == relation and result.applicable and result.passed for result in results
    )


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


@pytest.mark.parametrize("feature", [0, 1, 2])
def test_basis_flip_varies_every_feature_on_complex_states(feature):
    source = np.arange(1, 9) + 1j * np.arange(8, 0, -1)
    source /= np.linalg.norm(source)
    operation = QuantumCircuit(3)
    operation.x(2 - feature)
    np.testing.assert_allclose(
        s3_metamorphic._predict_basis_bit_flip(source, feature),
        Statevector(source).evolve(operation).data,
        atol=1e-12,
        rtol=0,
    )


@pytest.mark.parametrize("pair", [(0, 1), (0, 2), (1, 2)])
def test_basis_swap_varies_internal_pairs_on_complex_states(pair):
    source = np.arange(1, 9) + 1j * np.arange(8, 0, -1)
    source /= np.linalg.norm(source)
    operation = QuantumCircuit(3)
    operation.swap(2 - pair[0], 2 - pair[1])
    np.testing.assert_allclose(
        s3_metamorphic._predict_basis_swap_positions(source, *pair),
        Statevector(source).evolve(operation).data,
        atol=1e-12,
        rtol=0,
    )


@pytest.mark.parametrize("relation", ["angle_negate", "angle_bounded_shift"])
@pytest.mark.parametrize("feature", [0, 1, 2])
def test_angle_prediction_matches_independent_gate_evolution(relation, feature):
    generator = np.random.default_rng(889)
    source = generator.normal(size=8) + 1j * generator.normal(size=8)
    source /= np.linalg.norm(source)
    original = source.copy()
    operation = QuantumCircuit(3)
    if relation == "angle_negate":
        operation.z(2 - feature)
        predicted = s3_metamorphic._predict_angle_negate(source, 3, feature)
    else:
        operation.ry(-math.pi / 2, 2 - feature)
        predicted = s3_metamorphic._predict_angle_bounded_shift(source, 3, -math.pi / 2, feature)
    np.testing.assert_allclose(
        predicted, Statevector(source).evolve(operation).data, rtol=0, atol=1e-12
    )
    np.testing.assert_array_equal(source, original)


def _circuit_preparing(state, global_phase=0.0):
    circuit = QuantumCircuit(len(state).bit_length() - 1)
    circuit.prepare_state(state, list(range(circuit.num_qubits)))
    circuit.global_phase = global_phase
    return circuit


@pytest.mark.parametrize(
    "relation",
    [
        "angle_negate",
        "angle_bounded_shift",
        "amplitude_positive_scale",
        "amplitude_permute_components",
    ],
)
@pytest.mark.parametrize("preserves_relation", [True, False])
def test_each_nonbasis_judge_accepts_global_phase_and_detects_relative_phase(
    relation,
    preserves_relation,
):
    """A referência vem de portas independentes/índices explícitos, nunca do predictor S3."""
    if relation.startswith("angle"):
        encoder = EncoderKind.ANGLE
        values = (0.3, 2.0, -0.7)
        source = np.arange(1, 9) + 1j * np.arange(8, 0, -1)
        source /= np.linalg.norm(source)
        operation = QuantumCircuit(3)
        if relation == "angle_negate":
            operation.z(1)
        else:
            operation.ry(-math.pi / 2, 1)
        follow_up = Statevector(source).evolve(operation).data
        parameters = {"feature_index": 1}
    else:
        encoder = EncoderKind.AMPLITUDE
        values = (1.0, 2.0, 3.0)
        source = np.array([1.0, 2.0j, 3.0, 0.0], dtype=complex) / math.sqrt(14)
        follow_up = source.copy() if relation.endswith("scale") else source[[2, 0, 1, 3]]
        parameters = {"scale_factor": 0.5, "permutation": (2, 0, 1)}
    if not preserves_relation:
        # Um erro relativo preserva norma e probabilidades, mas altera o estado físico.
        follow_up = follow_up.copy()
        follow_up[0] *= 1j

    def encoder_for_pair(input_values):
        return _circuit_preparing(
            source if input_values == values else follow_up,
            0.0 if input_values == values else 0.713,
        )

    result = evaluate_relation(
        "pair", encoder, relation, values, encode_fn=encoder_for_pair, **parameters
    )
    assert result.applicable
    assert result.passed is preserves_relation
    assert result.source_norm == pytest.approx(1)
    assert result.follow_up_norm == pytest.approx(1)
    assert result.infidelity == pytest.approx(1 - result.fidelity)
    if preserves_relation:
        assert result.fidelity == pytest.approx(1)
    else:
        assert result.fidelity < 0.999


def test_amplitude_permutation_preserves_padding_and_relative_phases():
    source = np.array([1.0, 2.0j, -3.0, 4.0j], dtype=complex) / math.sqrt(30)
    original = source.copy()
    predicted = s3_metamorphic._predict_amplitude_permute_components(source, 3, (1, 2, 0))
    np.testing.assert_allclose(
        predicted, [2j / math.sqrt(30), -3 / math.sqrt(30), 1 / math.sqrt(30), 4j / math.sqrt(30)]
    )
    np.testing.assert_array_equal(source, original)


@pytest.mark.parametrize("relation", ["amplitude_positive_scale", "amplitude_permute_components"])
def test_amplitude_judges_reject_consistently_wrong_dimensions(relation):
    from qml_encoding.suites.common import InvalidOutputError

    with pytest.raises(InvalidOutputError, match="Input requires state dimension"):
        evaluate_relation(
            "dimension",
            EncoderKind.AMPLITUDE,
            relation,
            (1.0, 2.0),
            encode_fn=lambda _: QuantumCircuit(2),
        )


def test_basis_judge_rejects_consistently_wrong_dimensions():
    from qml_encoding.suites.common import InvalidOutputError

    with pytest.raises(InvalidOutputError, match="Input requires state dimension"):
        evaluate_relation(
            "dimension",
            EncoderKind.BASIS,
            "basis_bit_flip",
            (0.0,),
            encode_fn=lambda _: QuantumCircuit(2),
        )


@pytest.mark.parametrize("relation", ["angle_negate", "angle_bounded_shift"])
@pytest.mark.parametrize("values", [(0.0, math.pi + 0.01), (-math.pi - 0.01, 0.0)])
def test_angle_experimental_range_applies_to_all_source_components(relation, values):
    calls = []
    result = evaluate_relation(
        "range",
        EncoderKind.ANGLE,
        relation,
        values,
        encode_fn=lambda x: calls.append(x),
        feature_index=0,
    )
    assert not result.applicable
    assert result.passed is None
    assert calls == []


@pytest.mark.parametrize("theta", [-math.pi, -math.pi / 2, 0, math.pi / 2, math.pi])
def test_bounded_shift_preserves_range_at_every_boundary(theta):
    transformed, _ = s3_metamorphic.transform_relation(
        "angle_bounded_shift", (math.pi, theta, -math.pi), feature_index=1
    )
    assert transformed is not None
    assert all(-math.pi <= value <= math.pi for value in transformed)
    assert abs(transformed[1] - theta) == pytest.approx(math.pi / 2)


@pytest.mark.parametrize(
    ("relation", "values", "parameters"),
    [
        ("unknown", (0.0,), {}),
        ("basis_bit_flip", (0.0, 1.0), {"feature_index": 2}),
        ("basis_bit_flip", (0.0, 1.0), {"feature_index": True}),
        ("basis_bit_flip", (0.0, 0.5), {}),
        ("basis_swap_positions", (0.0, 1.0), {"swap_index": 0}),
        ("basis_swap_positions", (0.0, 1.0), {"swap_index": -1}),
        ("amplitude_positive_scale", (1.0, 2.0), {"scale_factor": 0.0}),
        ("amplitude_positive_scale", (1.0, 2.0), {"scale_factor": float("inf")}),
        ("amplitude_positive_scale", (0.0, 0.0), {}),
        ("amplitude_permute_components", (1.0, 2.0), {"permutation": (0, 0)}),
        ("angle_negate", (float("nan"),), {}),
    ],
)
def test_invalid_transformation_is_configuration_error(relation, values, parameters):
    with pytest.raises(ValueError):
        s3_metamorphic.transform_relation(relation, values, **parameters)


def test_incompatible_relation_encoder_is_configuration_error():
    with pytest.raises(ValueError, match="incompatible"):
        evaluate_relation("bad", EncoderKind.BASIS, "angle_negate", (0.0,))


@pytest.mark.parametrize(("values", "scale"), [((1e308, 1e308), 2.0), ((5e-324, 1.0), 0.5)])
def test_scale_rejects_nonrepresentable_follow_up_without_running_encoder(values, scale):
    calls = []
    result = evaluate_relation(
        "scale",
        EncoderKind.AMPLITUDE,
        "amplitude_positive_scale",
        values,
        scale_factor=scale,
        encode_fn=lambda x: calls.append(x),
    )
    assert not result.applicable
    assert result.passed is None
    assert calls == []


def test_parameters_are_recorded_and_used_by_predictions():
    flipped = evaluate_relation(
        "flip", EncoderKind.BASIS, "basis_bit_flip", (1.0, 0.0, 1.0), feature_index=1
    )
    swapped = evaluate_relation(
        "swap",
        EncoderKind.BASIS,
        "basis_swap_positions",
        (1.0, 0.0, 1.0),
        feature_index=1,
        swap_index=2,
    )
    permuted = evaluate_relation(
        "perm",
        EncoderKind.AMPLITUDE,
        "amplitude_permute_components",
        (1.0, 2.0, 3.0),
        permutation=(1, 2, 0),
    )
    assert flipped.feature_index == 1 and flipped.follow_up_values == (1, 1, 1)
    assert swapped.swap_index == 2 and swapped.follow_up_values == (1, 1, 0)
    assert permuted.permutation == (1, 2, 0) and permuted.follow_up_values == (2, 3, 1)
    assert flipped.passed and swapped.passed and permuted.passed


def test_s3_does_not_consult_analytic_oracles(monkeypatch):
    from qml_encoding.suites import common

    def forbidden(_):
        raise AssertionError("S3 must not use an analytic oracle")

    for encoder in EncoderKind:
        monkeypatch.setitem(common._ORACLE_BY_KIND, encoder, forbidden)
    results = run_s3(samples_per_size=2)
    assert all(result.passed for result in results if result.applicable)


def test_s3_interleaves_relations_and_varies_positions():
    results = run_s3(samples_per_size=2)
    assert results[0].relation != results[1].relation
    for encoder, sizes in ((EncoderKind.BASIS, BASIS_SIZES), (EncoderKind.ANGLE, ANGLE_SIZES)):
        for count in sizes:
            if count < 2:
                continue
            positions = {
                result.feature_index
                for result in results
                if result.encoder is encoder and len(result.source_values) == count
            }
            assert len(positions) > 1


@pytest.mark.parametrize("preserves_relation", [True, False])
def test_basis_swap_judges_an_observed_superposition_without_projection(preserves_relation):
    source = np.array([1.0j, 2.0, -3.0j, 4.0], dtype=complex) / math.sqrt(30)
    operation = QuantumCircuit(2)
    operation.swap(0, 1)
    follow_up = Statevector(source).evolve(operation).data if preserves_relation else source

    def encoder_for_pair(values):
        return _circuit_preparing(source if values == (0.0, 1.0) else follow_up)

    result = evaluate_relation(
        "swap-superposition",
        EncoderKind.BASIS,
        "basis_swap_positions",
        (0.0, 1.0),
        encode_fn=encoder_for_pair,
    )
    assert result.passed is preserves_relation


def test_scale_rejects_large_relative_rounding_even_if_all_components_remain_nonzero():
    values = (1e-323, 1.5e-323)
    follow_up, reason = s3_metamorphic.transform_relation(
        "amplitude_positive_scale", values, scale_factor=0.5
    )
    assert all(value * 0.5 != 0 for value in values)
    assert follow_up is None
    assert "precisão" in reason


def test_prediction_failure_is_not_wrapped_as_an_encoder_failure(monkeypatch):
    def broken_prediction(*args, **kwargs):
        raise RuntimeError("prediction unavailable")

    monkeypatch.setattr(s3_metamorphic, "_predict_follow_up_state", broken_prediction)
    with pytest.raises(RuntimeError, match="prediction unavailable"):
        evaluate_relation("broken", EncoderKind.BASIS, "basis_bit_flip", (0.0,))
