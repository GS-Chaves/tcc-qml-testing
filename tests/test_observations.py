"""Verificações das observações exatas na ordem nativa do Qiskit."""

import math

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate

from qml_encoding.observations import (
    MeasurementBasis,
    fidelity,
    logical_statevector,
    phase_aligned_error,
    probabilities,
    validate_state,
)


@pytest.mark.parametrize("qubit_count", range(1, 6))
def test_statevector_preserves_native_bit_significance_for_every_qubit(qubit_count):
    """Confere todos os pesos binários sem converter a ordem do estado observado."""
    for qubit in range(qubit_count):
        circuit = QuantumCircuit(qubit_count)
        circuit.x(qubit)
        expected = np.zeros(2**qubit_count)
        expected[2**qubit] = 1
        np.testing.assert_allclose(logical_statevector(circuit), expected, atol=1e-12, rtol=0)


def test_statevector_preserves_complex_relative_phase_and_global_phase():
    """Mantém as fases e os índices nativos das amplitudes do estado simulado."""
    circuit = QuantumCircuit(2, global_phase=0.3)
    circuit.h(0)
    circuit.s(0)
    expected = np.exp(0.3j) * np.array([1, 1j, 0, 0]) / math.sqrt(2)
    np.testing.assert_allclose(logical_statevector(circuit), expected, atol=1e-12, rtol=0)


@pytest.mark.parametrize("qubit_count", [0, 6])
def test_statevector_rejects_unsupported_circuit_sizes(qubit_count):
    """Impede a simulação fora do limite de um a cinco qubits."""
    with pytest.raises(ValueError):
        logical_statevector(QuantumCircuit(qubit_count))


@pytest.mark.parametrize("operation", ["measure", "reset"])
def test_statevector_rejects_measurements_and_resets(operation):
    """Evita apresentar operações com amostragem como preparação pura exata."""
    circuit = QuantumCircuit(1, 1)
    if operation == "measure":
        circuit.measure(0, 0)
    else:
        circuit.reset(0)
    with pytest.raises(ValueError):
        logical_statevector(circuit)


def test_statevector_rejects_reset_inside_nested_instructions():
    """Recusa um reset encapsulado antes que sua amostragem possa produzir um estado."""
    inner = QuantumCircuit(2)
    inner.h(0)
    inner.cx(0, 1)
    inner.reset(0)
    middle = QuantumCircuit(2)
    middle.append(inner.to_instruction(), [0, 1])
    outer = QuantumCircuit(2)
    outer.append(middle.to_instruction(), [0, 1])
    for _ in range(3):
        with pytest.raises(ValueError, match="fully unitary"):
            logical_statevector(outer)


def test_statevector_rejects_measurement_inside_an_instruction():
    """Recusa a medição mesmo quando ela está escondida na definição de uma operação."""
    inner = QuantumCircuit(1, 1)
    inner.h(0)
    inner.measure(0, 0)
    outer = QuantumCircuit(1, 1)
    outer.append(inner.to_instruction(), [0], [0])
    with pytest.raises(ValueError, match="classical bits"):
        logical_statevector(outer)


def test_statevector_rejects_initialize_inside_an_instruction():
    """Rejeita a inicialização, que contém reset mesmo ao preparar um estado válido."""
    inner = QuantumCircuit(1)
    inner.initialize([1.0, 0.0], 0)
    outer = QuantumCircuit(1)
    outer.append(inner.to_instruction(), [0])
    with pytest.raises(ValueError, match="fully unitary"):
        logical_statevector(outer)


def test_statevector_checks_the_entire_operator_not_only_the_output_norm():
    """Recusa uma matriz não unitária mesmo se ela preservar o estado inicial zero."""
    circuit = QuantumCircuit(1)
    circuit.append(UnitaryGate(np.diag([1.0, 2.0]), check_input=False), [0])
    with pytest.raises(ValueError, match="fully unitary"):
        logical_statevector(circuit)


def test_statevector_accepts_nested_unitary_instructions():
    """Mantém a composição legítima de portas sem aceitar operações com amostragem."""
    inner = QuantumCircuit(2)
    inner.h(0)
    inner.cx(0, 1)
    outer = QuantumCircuit(2)
    outer.append(inner.to_instruction(), [0, 1])
    np.testing.assert_allclose(
        logical_statevector(outer), np.array([1, 0, 0, 1]) / math.sqrt(2), atol=1e-12, rtol=0
    )


def test_fidelity_accepts_global_phase_and_distinguishes_orthogonal_states():
    """Compara equivalência física sem exigir amplitudes literalmente iguais."""
    state = np.array([1, 1j]) / math.sqrt(2)
    assert fidelity(state, np.exp(0.7j) * state) == pytest.approx(1, abs=1e-12)
    assert fidelity([1, 0], [0, 1]) == 0


def test_fidelity_rejects_dimension_mismatch():
    """Recusa comparar estados pertencentes a espaços de tamanhos diferentes."""
    with pytest.raises(ValueError):
        fidelity([1, 0], [1, 0, 0, 0])


def test_fidelity_clips_only_numerical_roundoff_above_one():
    """Limita a um um excesso compatível com a tolerância de normalização."""
    near_unit = [1 + 2e-13, 0]
    assert fidelity(near_unit, near_unit) == 1.0


def test_phase_aligned_error_accepts_global_phase():
    """Remove uma fase global sem modificar as amplitudes relativas."""
    state = np.array([1, 1j]) / math.sqrt(2)
    assert phase_aligned_error(state, np.exp(0.7j) * state) == pytest.approx(0, abs=1e-12)


def test_phase_aligned_error_resolves_small_normalized_changes():
    """Detecta um desvio pequeno mesmo quando a fidelidade arredonda para um."""
    expected = np.array([1.0, 0.0])
    actual = np.array([math.cos(1e-9), math.sin(1e-9)])
    assert fidelity(expected, actual) == 1.0
    assert phase_aligned_error(expected, actual) == pytest.approx(1e-9, abs=1e-15)


def test_phase_aligned_error_handles_zero_overlap():
    """Compara estados ortogonais sem dividir por uma sobreposição nula."""
    assert phase_aligned_error([1, 0], [0, 1]) == 1.0


def test_phase_aligned_error_rejects_dimension_mismatch():
    """Recusa comparar amplitudes de espaços com dimensões diferentes."""
    with pytest.raises(ValueError):
        phase_aligned_error([1, 0], [1, 0, 0, 0])


def test_equal_z_probabilities_do_not_imply_equal_states():
    """Mostra a perda de fase relativa que uma observação apenas em Z oculta."""
    plus = np.array([1, 1]) / math.sqrt(2)
    minus = np.array([1, -1]) / math.sqrt(2)
    np.testing.assert_allclose(probabilities(plus), probabilities(minus), atol=1e-12, rtol=0)
    np.testing.assert_allclose(probabilities(plus, MeasurementBasis.X), [1, 0], atol=1e-12, rtol=0)
    np.testing.assert_allclose(probabilities(minus, MeasurementBasis.X), [0, 1], atol=1e-12, rtol=0)
    assert fidelity(plus, minus) == pytest.approx(0, abs=1e-12)


@pytest.mark.parametrize("sign, expected", [(1, [1, 0]), (-1, [0, 1])])
def test_y_basis_resolves_its_positive_and_negative_eigenstates(sign, expected):
    """Confere o sinal da mudança de base Y usando seus estados próprios."""
    state = np.array([1, sign * 1j]) / math.sqrt(2)
    np.testing.assert_allclose(
        probabilities(state, MeasurementBasis.Y), expected, atol=1e-12, rtol=0
    )


def test_bell_state_observations_preserve_joint_correlations():
    """Distingue distribuições conjuntas correlacionadas de marginais uniformes."""
    bell = np.array([1, 0, 0, 1]) / math.sqrt(2)
    np.testing.assert_allclose(probabilities(bell), [0.5, 0, 0, 0.5], atol=1e-12, rtol=0)
    np.testing.assert_allclose(
        probabilities(bell, MeasurementBasis.X), [0.5, 0, 0, 0.5], atol=1e-12, rtol=0
    )
    np.testing.assert_allclose(
        probabilities(bell, MeasurementBasis.Y), [0, 0.5, 0.5, 0], atol=1e-12, rtol=0
    )


def test_probability_basis_requires_enum_member():
    """Recusa identificadores de base que não usam o enum compartilhado."""
    with pytest.raises(TypeError):
        probabilities([1, 0], "Z")


@pytest.mark.parametrize(
    "state",
    [
        [],
        [1],
        [1, 0, 0],
        [1] + [0] * 63,
        [[1, 0]],
        [0, 0],
        [1, 1],
        [1 + 1e-8, 0],
        [math.nan, 0],
        [math.inf, 0],
        [1j * math.inf, 0],
        ["1", "0"],
        np.array([1, 0], dtype=object),
        np.ma.array([1, 0], mask=[True, False]),
    ],
)
def test_observations_reject_invalid_states_instead_of_renormalizing(state):
    """Faz todas as observações recusarem estados inválidos sem ocultar o defeito."""
    with pytest.raises(ValueError):
        validate_state(state)
    with pytest.raises(ValueError):
        probabilities(state)
    with pytest.raises(ValueError):
        fidelity([1, 0], state)
    with pytest.raises(ValueError):
        phase_aligned_error([1, 0], state)


def test_validation_does_not_mutate_or_alias_the_input():
    """Retorna uma cópia e preserva integralmente as amplitudes fornecidas."""
    state = np.array([1.0, 0.0])
    result = validate_state(state)
    result[0] = 0
    np.testing.assert_array_equal(state, [1, 0])
