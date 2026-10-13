"""Codificação de ângulos com rotações independentes no eixo Y."""

from qiskit import QuantumCircuit

from qml_encoding.encoders.validation import NumericVector, validate_angle_input


def angle_encode(angles: NumericVector) -> QuantumCircuit:
    """Aplica RY em radianos no qubit de mesma posição, partindo do estado zero."""
    values = validate_angle_input(angles)
    circuit = QuantumCircuit(len(values), name="angle_encoding")
    for qubit, angle in enumerate(values):
        circuit.ry(float(angle), qubit)
    return circuit
