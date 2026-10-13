"""Verifica a preparação explícita e a composição dos circuitos."""

import itertools
import math

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode


def _logical_state(circuit):
    """Lê o estado na ordem lógica em que q0 aparece à esquerda."""
    raw_state = Statevector.from_instruction(circuit).data
    return raw_state.reshape((2,) * circuit.num_qubits).transpose().reshape(-1)


@pytest.mark.parametrize("qubit_count", range(1, 6))
def test_basis_prepares_every_binary_input(qubit_count):
    """Confere todas as entradas binárias dentro do domínio de um a cinco qubits."""
    for bits in itertools.product((0, 1), repeat=qubit_count):
        expected = np.zeros(2**qubit_count)
        expected[int("".join(map(str, bits)), 2)] = 1
        np.testing.assert_allclose(_logical_state(basis_encode(bits)), expected, atol=1e-14)


@pytest.mark.parametrize(
    "angles",
    [[0], [math.pi], [-math.pi / 2], [0.2, -0.7], [0, 0.1, 1.5, -2.3, math.pi]],
)
def test_angle_preserves_radians_sign_and_feature_order(angles):
    """Compara as rotações com amplitudes calculadas por produto tensorial."""
    expected = np.array([1.0])
    for angle in angles:
        expected = np.kron(expected, [math.cos(angle / 2), math.sin(angle / 2)])
    np.testing.assert_allclose(_logical_state(angle_encode(angles)), expected, atol=1e-14)


@pytest.mark.parametrize("length", range(2, 33))
def test_amplitude_prepares_every_supported_length(length):
    """Confere amplitudes com sinais alternados e padding em todos os tamanhos."""
    features = np.arange(1, length + 1, dtype=float)
    features[::2] *= -1
    expected = features / math.hypot(*features)
    size = 2 ** (length - 1).bit_length()
    expected = np.pad(expected, (0, size - length))
    circuit = amplitude_encode(features)
    assert circuit.num_qubits == (length - 1).bit_length()
    np.testing.assert_allclose(_logical_state(circuit), expected, atol=1e-13)


@pytest.mark.parametrize("qubit_count", range(1, 6))
def test_amplitude_handles_zero_branches_and_negative_leaves(qubit_count):
    """Confere cada posição isolada com sinal negativo, incluindo ramos vazios."""
    for position in range(2**qubit_count):
        features = np.zeros(2**qubit_count)
        features[position] = -1
        np.testing.assert_allclose(_logical_state(amplitude_encode(features)), features, atol=1e-13)


@pytest.mark.parametrize("scale", [1e308, 1e-300, np.nextafter(0.0, 1.0)])
def test_amplitude_normalization_survives_extreme_finite_scales(scale):
    """Reproduz os extremos que causavam overflow ou underflow na PoC."""
    np.testing.assert_allclose(
        _logical_state(amplitude_encode([scale, -scale, scale, scale])),
        [0.5, -0.5, 0.5, 0.5],
        atol=1e-14,
    )
    np.testing.assert_allclose(
        _logical_state(amplitude_encode([scale, 0, 0, 0])),
        [1, 0, 0, 0],
        atol=1e-14,
    )


@pytest.mark.parametrize(
    ("encoder", "features"),
    [
        (basis_encode, [1, 0, 1]),
        (angle_encode, [0.2, -0.4, 0.6]),
        (amplitude_encode, [-1, 2, 0, -3, 4]),
    ],
)
def test_encoders_do_not_modify_inputs_or_add_nonunitary_operations(encoder, features):
    """Permite composição e inversão sem alterar os dados do chamador."""
    values = np.array(features)
    original = values.copy()
    circuit = encoder(values)
    np.testing.assert_array_equal(values, original)
    assert circuit.num_clbits == 0
    assert not {"reset", "measure", "initialize", "state_preparation"}.intersection(
        circuit.count_ops()
    )
    combined = QuantumCircuit(circuit.num_qubits)
    combined.compose(circuit, inplace=True)
    combined.compose(circuit.inverse(), inplace=True)
    expected = np.zeros(2**circuit.num_qubits)
    expected[0] = 1
    np.testing.assert_allclose(_logical_state(combined), expected, atol=1e-13)


def test_amplitude_preserves_small_subtree_weight():
    """Mantém ramos pequenos cuja norma por soma de quadrados poderia zerar."""
    features = np.array([1.0, 0.0, 1e-170, -1e-170])
    actual = _logical_state(amplitude_encode(features))
    np.testing.assert_allclose(actual[2:], features[2:], rtol=1e-13, atol=0)
