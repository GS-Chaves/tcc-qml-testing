"""Codificação de ângulos com rotações independentes no eixo Y."""

from qiskit import QuantumCircuit

from qml_encoding.encoders.validation import NumericVector, validate_angle_input


def angle_encode(angles: NumericVector) -> QuantumCircuit:
    """Aplica RY em radianos, associando a posição i ao qubit n - 1 - i em zero."""
    values = validate_angle_input(angles)
    circuit = QuantumCircuit(len(values), name="angle_encoding")
    for index, angle in enumerate(values):
        circuit.ry(float(angle), circuit.num_qubits - 1 - index)
    return circuit
