"""Codificação de bits na base computacional."""

from qiskit import QuantumCircuit

from qml_encoding.encoders.validation import NumericVector, validate_basis_input


def basis_encode(bits: NumericVector) -> QuantumCircuit:
    """Prepara os bits com X, associando a posição i ao qubit n - 1 - i em zero."""
    values = validate_basis_input(bits)
    circuit = QuantumCircuit(len(values), name="basis_encoding")
    for index, bit in enumerate(values):
        if bit:
            circuit.x(circuit.num_qubits - 1 - index)
    return circuit
