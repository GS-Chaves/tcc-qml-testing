"""Qualificação dos mutantes e dos controles de equivalência."""

from dataclasses import FrozenInstanceError
from typing import cast

import numpy as np
import pytest
from qiskit.quantum_info import Statevector

from qml_encoding.encoders.validation import NumericVector
from qml_encoding.mutations import (
    CONTROL_CATALOG,
    FIRST_ANGLE_OFFSET_RADIANS,
    FIRST_ANGLE_SCALE_FACTOR,
    MUTATION_CATALOG,
    ControlId,
    EncoderKind,
    EvidenceOrigin,
    MutationId,
    MutationSpec,
    build_control,
    build_mutant,
)
from qml_encoding.observations import (
    MeasurementBasis,
    fidelity,
    logical_statevector,
    probabilities,
)
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis

EXPECTED_STATE = {
    EncoderKind.BASIS: expected_basis,
    EncoderKind.ANGLE: expected_angle,
    EncoderKind.AMPLITUDE: expected_amplitude,
}


def test_catalog_covers_all_ids_with_immutable_evidence() -> None:
    """Confere a completude e a imutabilidade das evidências do catálogo."""
    assert set(MUTATION_CATALOG) == set(MutationId)
    assert set(CONTROL_CATALOG) == set(ControlId)
    for mutation_id, specification in MUTATION_CATALOG.items():
        assert specification.id is mutation_id
        assert specification.origin is EvidenceOrigin.SYNTHETIC
        assert specification.description
        assert specification.violated_contract
        assert specification.activation
        assert specification.interpretation
    with pytest.raises(TypeError):
        MUTATION_CATALOG[MutationId.BASIS_REVERSE_FEATURES] = MUTATION_CATALOG[  # type: ignore[index]
            MutationId.BASIS_REVERSE_FEATURES
        ]
    with pytest.raises(FrozenInstanceError):
        MUTATION_CATALOG[MutationId.BASIS_REVERSE_FEATURES].description = "changed"  # type: ignore[misc]


@pytest.mark.parametrize("specification", MUTATION_CATALOG.values(), ids=lambda item: item.id)
def test_each_mutant_has_a_non_equivalent_witness(specification: MutationSpec) -> None:
    """Compara cada testemunha ao oráculo matemático independente."""
    expected = EXPECTED_STATE[specification.encoder](specification.witness)
    circuit = build_mutant(specification.encoder, specification.witness, specification.id)
    actual = logical_statevector(circuit)
    assert np.linalg.norm(actual) == pytest.approx(1.0)
    assert fidelity(expected, actual) < 1.0 - 1e-8
    assert circuit.num_clbits == 0
    assert not {"reset", "measure"}.intersection(circuit.count_ops())


@pytest.mark.parametrize("specification", MUTATION_CATALOG.values(), ids=lambda item: item.id)
def test_documented_unchanged_inputs_preserve_the_state(specification: MutationSpec) -> None:
    """Evita tratar uma entrada que não distingue o mutante como prova de equivalência."""
    assert specification.unchanged_input is not None
    expected = EXPECTED_STATE[specification.encoder](specification.unchanged_input)
    actual = logical_statevector(
        build_mutant(specification.encoder, specification.unchanged_input, specification.id)
    )
    assert fidelity(expected, actual) == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize(
    "mutation",
    (
        MutationId.ANGLE_REPLACE_RY_WITH_RX,
        MutationId.ANGLE_NEGATE_ANGLES,
        MutationId.AMPLITUDE_ABSOLUTE_VALUES,
    ),
)
def test_phase_sensitive_mutants_escape_z_but_change_x(mutation: MutationId) -> None:
    """Mostra que probabilidades iguais em Z não bastam para qualificar o estado."""
    specification = MUTATION_CATALOG[mutation]
    expected = EXPECTED_STATE[specification.encoder](specification.witness)
    actual = logical_statevector(
        build_mutant(specification.encoder, specification.witness, mutation)
    )
    np.testing.assert_allclose(
        probabilities(expected, MeasurementBasis.Z),
        probabilities(actual, MeasurementBasis.Z),
        atol=1e-12,
        rtol=0.0,
    )
    assert not np.allclose(
        probabilities(expected, MeasurementBasis.X),
        probabilities(actual, MeasurementBasis.X),
        atol=1e-8,
        rtol=0.0,
    )


@pytest.mark.parametrize("control", tuple(ControlId))
def test_controls_are_physically_equivalent(control: ControlId) -> None:
    """Confere controles que devem ficar fora do denominador da pontuação."""
    specification = CONTROL_CATALOG[control]
    expected = EXPECTED_STATE[specification.encoder](specification.witness)
    actual = logical_statevector(
        build_control(specification.encoder, specification.witness, control)
    )
    assert fidelity(expected, actual) == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize("first_angle", (0.0, -2.1, 1e16, -1e100, 1e308))
def test_full_turn_control_handles_large_finite_angles(first_angle: float) -> None:
    """A composição evita arredondar theta mais 2 pi para uma rotação diferente."""
    values = (first_angle, 0.5)
    actual = logical_statevector(
        build_control(EncoderKind.ANGLE, values, ControlId.ANGLE_FULL_TURN)
    )
    assert fidelity(expected_angle(values), actual) == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize("specification", MUTATION_CATALOG.values(), ids=lambda item: item.id)
def test_mutations_preserve_read_only_input_arrays(specification: MutationSpec) -> None:
    """Garante que a injeção não modifica o vetor que identifica o caso de teste."""
    values = np.array(specification.witness, dtype=float)
    original = values.copy()
    values.flags.writeable = False
    build_mutant(specification.encoder, values, specification.id)
    np.testing.assert_array_equal(values, original)


@pytest.mark.parametrize("control", tuple(ControlId))
def test_controls_preserve_read_only_input_arrays(control: ControlId) -> None:
    """Mantém os dados originais também nos controles equivalentes."""
    specification = CONTROL_CATALOG[control]
    values = np.array(specification.witness, dtype=float)
    original = values.copy()
    values.flags.writeable = False
    build_control(specification.encoder, values, control)
    np.testing.assert_array_equal(values, original)


def test_mutant_rejects_strings_and_cross_encoder_ids_before_input_validation() -> None:
    """Exige os enums públicos e recusa combinações incorretas antes dos dados."""
    invalid_input = cast(NumericVector, object())
    with pytest.raises(TypeError, match="EncoderKind"):
        build_mutant(cast(EncoderKind, "basis"), invalid_input, MutationId.BASIS_OMIT_FIRST_X)
    with pytest.raises(TypeError, match="MutationId"):
        build_mutant(EncoderKind.BASIS, invalid_input, cast(MutationId, "basis_omit_first_x"))
    with pytest.raises(ValueError, match="does not belong"):
        build_mutant(EncoderKind.BASIS, invalid_input, MutationId.ANGLE_NEGATE_ANGLES)


def test_control_rejects_strings_and_cross_encoder_ids_before_input_validation() -> None:
    """Aplica aos controles a mesma fronteira de tipos e compatibilidade."""
    invalid_input = cast(NumericVector, object())
    with pytest.raises(TypeError, match="EncoderKind"):
        build_control(cast(EncoderKind, "basis"), invalid_input, ControlId.BASIS_DOUBLE_X)
    with pytest.raises(TypeError, match="ControlId"):
        build_control(EncoderKind.BASIS, invalid_input, cast(ControlId, "basis_double_x"))
    with pytest.raises(ValueError, match="does not belong"):
        build_control(EncoderKind.BASIS, invalid_input, ControlId.ANGLE_FULL_TURN)


@pytest.mark.parametrize("specification", MUTATION_CATALOG.values(), ids=lambda item: item.id)
def test_each_mutation_rejects_nonfinite_original_input(specification: MutationSpec) -> None:
    """Impede que a transformação esconda uma entrada originalmente inválida."""
    values = list(specification.witness)
    values[0] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        build_mutant(specification.encoder, values, specification.id)


def test_scale_overflow_is_rejected_without_masking_the_defect() -> None:
    """Uma escala que produz infinito não deve ser corrigida silenciosamente."""
    with pytest.raises(ValueError, match="finite"):
        build_mutant(EncoderKind.ANGLE, (1e308,), MutationId.ANGLE_SCALE_FIRST_ANGLE)


def test_rx_replacement_preserves_feature_order_in_native_statevector() -> None:
    """Trocar o eixo mantém cada fator na posição da feature, sem inverter os ângulos."""
    angles = (0.3, -0.7, 1.1)
    circuit = build_mutant(EncoderKind.ANGLE, angles, MutationId.ANGLE_REPLACE_RY_WITH_RX)
    expected = np.array([1.0 + 0.0j])
    for angle in angles:
        expected = np.kron(expected, [np.cos(angle / 2), -1j * np.sin(angle / 2)])
    np.testing.assert_allclose(Statevector.from_instruction(circuit).data, expected, atol=1e-12)


def test_angle_constants_determine_the_declared_perturbations() -> None:
    """A escala e o deslocamento afetam somente o primeiro fator na ordem nativa."""
    angles = (0.5, -0.8, 1.2)
    scaled = Statevector.from_instruction(
        build_mutant(EncoderKind.ANGLE, angles, MutationId.ANGLE_SCALE_FIRST_ANGLE)
    ).data
    offset = Statevector.from_instruction(
        build_mutant(EncoderKind.ANGLE, angles, MutationId.ANGLE_OFFSET_FIRST_ANGLE)
    ).data
    assert fidelity(
        expected_angle((angles[0] * FIRST_ANGLE_SCALE_FACTOR, *angles[1:])), scaled
    ) == pytest.approx(1.0)
    assert fidelity(
        expected_angle((angles[0] + FIRST_ANGLE_OFFSET_RADIANS, *angles[1:])), offset
    ) == pytest.approx(1.0)


def test_amplitude_qubit_reversal_uses_bit_permutation_after_padding() -> None:
    """Distingue inversão de qubits de inversão dos valores e inclui o zero de padding."""
    values = (1.0, 2.0, 3.0)
    actual = Statevector.from_instruction(
        build_mutant(EncoderKind.AMPLITUDE, values, MutationId.AMPLITUDE_REVERSE_QUBIT_ORDER)
    ).data
    expected = np.array((1.0, 3.0, 2.0, 0.0)) / np.sqrt(14.0)
    assert fidelity(expected, actual) == pytest.approx(1.0, abs=1e-12)


@pytest.mark.parametrize("qubit_count", range(1, 6))
@pytest.mark.parametrize("first_bit", (0, 1))
def test_omitted_x_targets_only_first_feature(qubit_count: int, first_bit: int) -> None:
    """Zera somente o primeiro bit e preserva os demais, mesmo quando a omissão é inativa."""
    bits = (first_bit,) + (1,) * (qubit_count - 1)
    actual = Statevector.from_instruction(
        build_mutant(EncoderKind.BASIS, bits, MutationId.BASIS_OMIT_FIRST_X)
    ).data
    expected = np.zeros(2**qubit_count)
    expected[2 ** (qubit_count - 1) - 1] = 1.0
    np.testing.assert_array_equal(actual, expected)


@pytest.mark.parametrize("qubit_count", range(1, 6))
def test_omitted_root_rotation_preserves_conditional_rotations(qubit_count: int) -> None:
    """Sem a raiz, o ramo de índice mais significativo zero mantém suas proporções."""
    values = np.arange(1, 2**qubit_count + 1, dtype=float)
    values[1::2] *= -1
    actual = Statevector.from_instruction(
        build_mutant(EncoderKind.AMPLITUDE, values, MutationId.AMPLITUDE_OMIT_ROOT_ROTATION)
    ).data
    midpoint = len(values) // 2
    expected = np.zeros(len(values))
    expected[:midpoint] = values[:midpoint] / np.linalg.norm(values[:midpoint])
    np.testing.assert_allclose(actual, expected, atol=1e-12)
