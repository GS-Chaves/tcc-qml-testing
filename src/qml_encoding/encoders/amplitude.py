"""Preparação explícita de amplitudes reais por uma árvore de rotações Y."""

import math

import numpy as np
from numpy.typing import NDArray
from qiskit import QuantumCircuit
from qiskit.circuit.library import RYGate

from qml_encoding.encoders.validation import NumericVector, validate_amplitude_input


def normalize_amplitudes(values: NDArray[np.float64]) -> NDArray[np.float64]:
    """Normaliza dados não nulos já validados sem elevar valores extremos ao quadrado."""
    # Ao menos um módulo vira 1 após a escala, evitando que a norma seja infinita ou zero.
    scaled_values = values / np.max(np.abs(values))
    return scaled_values / math.hypot(*scaled_values)


def _append_conditioned_rotation(
    circuit: QuantumCircuit, target: int, prefix: int, angle: float
) -> None:
    """Aplica a rotação ao nível lógico alvo, do qubit mais ao menos significativo."""
    qubits = [circuit.num_qubits - 1 - index for index in range(target + 1)]
    if target == 0:
        # Mantém a raiz mesmo com ângulo zero, dando um alvo explícito ao mutante de omissão.
        circuit.ry(angle, qubits[-1])
        return
    if angle == 0.0:
        return

    # O prefixo começa em q(n-1); X permite selecionar controles que eram zero.
    zero_controls = [
        qubits[control] for control in range(target) if not (prefix >> (target - control - 1)) & 1
    ]
    for control in zero_controls:
        circuit.x(control)
    circuit.append(RYGate(angle).control(target, annotated=False), qubits)
    # Desfaz os X temporários para preservar os valores dos qubits de controle.
    for control in reversed(zero_controls):
        circuit.x(control)


def amplitude_encode(features: NumericVector) -> QuantumCircuit:
    """Prepara amplitudes reais normalizadas na ordem nativa do Qiskit, com zeros ao fim.

    O circuito parte de um a cinco qubits em zero e preserva os sinais nas folhas.
    Não inclui medição nem reset.
    """
    values = normalize_amplitudes(validate_amplitude_input(features))
    # ceil(log2(tamanho)) qubits comportam os valores; os zeros extras não somam probabilidade.
    qubit_count = (len(values) - 1).bit_length()
    amplitudes = np.pad(values, (0, 2**qubit_count - len(values)))
    circuit = QuantumCircuit(qubit_count, name="amplitude_encoding")

    # Cada nível separa o bloco de um prefixo nas metades em que o qubit-alvo vale 0 ou 1.
    for target in range(qubit_count):
        block_size = 2 ** (qubit_count - target)
        for prefix in range(2**target):
            start = prefix * block_size
            block = amplitudes[start : start + block_size]
            if not np.any(block):
                continue
            if block_size == 2:
                # atan2 preserva os sinais do par; RY usa metade do ângulo da porta.
                angle = 2.0 * math.atan2(float(block[1]), float(block[0]))
            else:
                middle = block_size // 2
                # As normas das metades definem os pesos dos ramos; os sinais vêm nas folhas.
                left_weight = math.hypot(*block[:middle])
                right_weight = math.hypot(*block[middle:])
                angle = 2.0 * math.atan2(right_weight, left_weight)
            _append_conditioned_rotation(circuit, target, prefix, angle)
    return circuit
