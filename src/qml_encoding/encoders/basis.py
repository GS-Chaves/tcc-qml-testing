"""Codificação de bits na base computacional."""

from qiskit import QuantumCircuit

from qml_encoding.encoders.validation import NumericVector, validate_basis_input


def basis_encode(bits: NumericVector) -> QuantumCircuit:
    """Prepara os bits com X, associando a posição i ao qubit i inicialmente em zero."""
    values = validate_basis_input(bits)
    circuit = QuantumCircuit(len(values), name="basis_encoding")
    for qubit, bit in enumerate(values):
        if bit:
            circuit.x(qubit)
    return circuit
