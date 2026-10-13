"""Preparação explícita de amplitudes reais por uma árvore de rotações Y."""

import math

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit
from qiskit.circuit.library import RYGate

from qml_encoding.encoders.validation import NumericVector, validate_amplitude_input


def normalize_amplitudes(values: NDArray[np.float64]) -> NDArray[np.float64]:
    """Normaliza dados já validados usando escala para evitar norma infinita ou nula."""
    scaled_values = values / np.max(np.abs(values))
    return scaled_values / math.hypot(*scaled_values)


def _append_conditioned_rotation(
    circuit: QuantumCircuit, target: int, prefix: int, angle: float
) -> None:
    """Aplica uma rotação somente no ramo indicado pelos qubits anteriores."""
    if target == 0:
        circuit.ry(angle, target)
        return
    if angle == 0.0:
        return

    zero_controls = [
        control for control in range(target) if not (prefix >> (target - control - 1)) & 1
    ]
    for control in zero_controls:
        circuit.x(control)
    circuit.append(RYGate(angle).control(target, annotated=False), list(range(target + 1)))
    for control in reversed(zero_controls):
        circuit.x(control)


def amplitude_encode(features: NumericVector) -> QuantumCircuit:
    """Prepara amplitudes reais normalizadas, com zeros ao fim e q0 à esquerda.

    O circuito parte de qubits em zero, usa de um a cinco qubits e preserva
    os sinais com rotações nas folhas da árvore. Não inclui medição nem reset.
    """
    values = normalize_amplitudes(validate_amplitude_input(features))
    qubit_count = (len(values) - 1).bit_length()
    amplitudes = np.pad(values, (0, 2**qubit_count - len(values)))
    circuit = QuantumCircuit(qubit_count, name="amplitude_encoding")

    for target in range(qubit_count):
        block_size = 2 ** (qubit_count - target)
        for prefix in range(2**target):
            start = prefix * block_size
            block = amplitudes[start : start + block_size]
            if not np.any(block):
                continue
            if block_size == 2:
                angle = 2.0 * math.atan2(float(block[1]), float(block[0]))
            else:
                middle = block_size // 2
                left_weight = math.hypot(*block[:middle])
                right_weight = math.hypot(*block[middle:])
                angle = 2.0 * math.atan2(right_weight, left_weight)
            _append_conditioned_rotation(circuit, target, prefix, angle)
    return circuit
