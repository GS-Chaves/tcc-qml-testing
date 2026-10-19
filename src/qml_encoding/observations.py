"""Observações exatas de estados puros na ordem lógica dos encoders."""

import math
from enum import StrEnum

import numpy as np
from numpy.typing import ArrayLike, NDArray
from qiskit import QuantumCircuit
from qiskit.exceptions import QiskitError
from qiskit.quantum_info import Operator

STATE_ATOL = 1e-12
COMPARISON_ATOL = 1e-10


class MeasurementBasis(StrEnum):
    """Bases aplicadas a todos os qubits para observar a distribuição conjunta."""

    Z = "Z"
    X = "X"
    Y = "Y"


def validate_state(state: ArrayLike) -> NDArray[np.complex128]:
    """Devolve uma cópia complexa de um estado normalizado de um a cinco qubits.

    Rejeita dimensão inválida, amplitudes não finitas e norma diferente de um.
    Não renormaliza a saída, pois isso poderia ocultar um defeito na preparação.
    """
    if isinstance(state, np.ma.MaskedArray):
        raise ValueError("Masked states are not supported.")
    try:
        array = np.asarray(state)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("State must be a one-dimensional numeric sequence.") from error
    if array.ndim != 1 or array.dtype.kind not in "iufc":
        raise ValueError("State must be a one-dimensional numeric sequence.")
    state_size = array.size
    # Uma potência de dois tem só um bit 1; por isso, size & (size - 1) deve ser zero.
    if not 2 <= state_size <= 32 or state_size & (state_size - 1):
        raise ValueError("State length must be a power of two between 2 and 32.")

    with np.errstate(over="ignore", invalid="ignore"):
        converted = np.array(array, dtype=np.complex128, copy=True)
    if not np.isfinite(converted).all():
        raise ValueError("State amplitudes must be finite.")
    # hypot calcula a norma euclidiana sem elevar valores extremos diretamente ao quadrado.
    norm = math.hypot(*(abs(complex(value)) for value in converted))
    if not math.isclose(norm, 1.0, rel_tol=0.0, abs_tol=STATE_ATOL):
        raise ValueError("State must have unit norm.")
    return converted


def logical_statevector(circuit: QuantumCircuit) -> NDArray[np.complex128]:
    """Aplica um circuito unitário ao estado zero e devolve amplitudes na ordem lógica.

    O vetor coloca q0 à esquerda. Conferir o operador inteiro também rejeita
    transformações não unitárias que preservem a norma apenas do estado zero.
    A matriz tem 4**n elementos, justificando o limite de cinco qubits neste helper.
    """
    if not isinstance(circuit, QuantumCircuit):
        raise TypeError("Circuit must be a Qiskit QuantumCircuit.")
    qubit_count = circuit.num_qubits
    if not 1 <= qubit_count <= 5:
        raise ValueError("Circuit must contain between one and five qubits.")
    if circuit.num_clbits:
        raise ValueError("State observation requires a circuit without classical bits.")

    try:
        operator = Operator(circuit)
    except (QiskitError, TypeError, ValueError) as error:
        raise ValueError("State observation requires a fully unitary circuit.") from error
    if not np.isfinite(operator.data).all() or not operator.is_unitary(atol=STATE_ATOL, rtol=0.0):
        raise ValueError("State observation requires a fully unitary circuit.")

    # Multiplicar a matriz por |0...0> seleciona sua primeira coluna.
    raw_state = operator.data[:, 0]
    axes = tuple(reversed(range(qubit_count)))
    # Inverte os eixos: q0 tem o menor peso no vetor nativo do Qiskit e o maior na ordem lógica.
    logical_state = raw_state.reshape((2,) * qubit_count).transpose(axes).reshape(-1)
    return validate_state(logical_state)


def fidelity(expected: ArrayLike, actual: ArrayLike) -> float:
    """Calcula |<expected|actual>|**2 para estados normalizados de mesma dimensão.

    O módulo ao quadrado elimina a fase global: estados puros equivalentes dão
    um e estados ortogonais dão zero, dentro da precisão numérica.
    """
    expected_state = validate_state(expected)
    actual_state = validate_state(actual)
    if expected_state.shape != actual_state.shape:
        raise ValueError("States must have the same dimension.")

    result = float(abs(np.vdot(expected_state, actual_state)) ** 2)
    if result > 1.0 + COMPARISON_ATOL:
        raise ValueError("Fidelity exceeds one beyond the comparison tolerance.")
    # Limita a um apenas o pequeno excesso já aceito pela verificação de tolerância.
    return min(1.0, result)


def phase_aligned_error(expected: ArrayLike, actual: ArrayLike) -> float:
    """Mede o maior desvio de amplitude após alinhar a fase da sobreposição.

    Uma mesma fase em todas as amplitudes não muda o estado físico.
    Removê-la mantém visíveis os erros de amplitude e de fase relativa.
    """
    expected_state = validate_state(expected)
    actual_state = validate_state(actual)
    if expected_state.shape != actual_state.shape:
        raise ValueError("States must have the same dimension.")

    # vdot soma conj(expected[i]) * actual[i]; conj troca o sinal da parte imaginária.
    # Se actual difere apenas por exp(i*phi), a sobreposição revela essa fase.
    # complex converte o escalar NumPy para o tipo complexo nativo de Python.
    overlap = complex(np.vdot(expected_state, actual_state))
    # Dividir pelo módulo isola a fase. Com sobreposição zero, não há fase a alinhar;
    # usamos um para manter o estado obtido e evitar uma divisão por zero.
    phase = overlap / abs(overlap) if overlap != 0.0 else 1.0 + 0.0j
    aligned_state = actual_state / phase
    return float(np.max(np.abs(expected_state - aligned_state)))


def probabilities(
    state: ArrayLike, basis: MeasurementBasis = MeasurementBasis.Z
) -> NDArray[np.float64]:
    """Retorna probabilidades conjuntas ideais na mesma base, com q0 à esquerda.

    Para X ou Y, muda as coordenadas para Z antes de elevar os módulos ao quadrado.
    A distribuição é dos resultados conjuntos, não de cada qubit isolado nem de shots.
    """
    checked_state = validate_state(state)
    if not isinstance(basis, MeasurementBasis):
        raise TypeError("Measurement basis must be a MeasurementBasis member.")
    if basis is MeasurementBasis.Z:
        return np.abs(checked_state) ** 2

    hadamard = np.array([[1.0, 1.0], [1.0, -1.0]], dtype=np.complex128) / math.sqrt(2.0)
    local_transform = hadamard
    if basis is MeasurementBasis.Y:
        # S† = diag(1, -i), seguida de H, leva os estados da base Y aos da base Z.
        # As matrizes atuam da direita para a esquerda; por isso, usamos H @ S†.
        local_transform = hadamard @ np.diag([1.0, -1.0j])

    # [[1]] é o elemento neutro para construir o produto tensorial das transformações.
    transform = np.array([[1.0]], dtype=np.complex128)
    # Como a dimensão validada é 2**n, bit_length() - 1 recupera o número de qubits.
    qubit_count = checked_state.size.bit_length() - 1
    # Cada produto de Kronecker estende a mesma mudança de base ao próximo qubit lógico.
    # complex128 preserva as componentes imaginárias necessárias para observar em Y.
    for _ in range(qubit_count):
        transform = np.asarray(np.kron(transform, local_transform), dtype=np.complex128)
    observed_state = transform @ checked_state
    return np.abs(observed_state) ** 2
