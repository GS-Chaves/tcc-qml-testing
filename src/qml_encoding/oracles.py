"""Referências matemáticas independentes da construção dos circuitos."""

import math
from collections.abc import Sequence
from decimal import Decimal, localcontext

import numpy as np
from numpy.typing import NDArray

RealInput = Sequence[float] | NDArray[np.generic]

#1231231

def _real_values(
    values: RealInput,
    *,
    minimum_count: int,
    maximum_count: int,
    allow_boolean: bool = False,
) -> tuple[float, ...]:
    """Valida o contrato separadamente para não compartilhar defeitos da validação do encoder."""
    if isinstance(values, np.ma.MaskedArray):
        raise ValueError("Masked inputs are not supported.")
    try:
        if not allow_boolean and any(isinstance(value, (bool, np.bool_)) for value in values):
            raise ValueError("Boolean values are not accepted.")
        array = np.asarray(values)
    except (TypeError, OverflowError) as error:
        raise ValueError("Input must be a one-dimensional real sequence.") from error

    accepted_kinds = "biuf" if allow_boolean else "iuf"
    if array.ndim != 1 or array.dtype.kind not in accepted_kinds:
        raise ValueError("Input must be a one-dimensional real numeric sequence.")
    if not minimum_count <= array.size <= maximum_count:
        raise ValueError(f"Input must contain between {minimum_count} and {maximum_count} values.")

    # Um valor finito de maior precisão pode virar infinito ao ser convertido para float64.
    converted = tuple(float(value) for value in array)
    if not all(math.isfinite(value) for value in converted):
        raise ValueError("Input values must be finite binary64 real numbers.")
    return converted


def expected_basis(bits: RealInput) -> NDArray[np.complex128]:
    """Retorna o estado de um a cinco bits, com a primeira entrada mais significativa.

    Os bits formam um índice binário; só essa posição do vetor recebe amplitude 1.
    Por exemplo, [1, 0] gera índice 2 e estado [0, 0, 1, 0], na ordem 00, 01, 10, 11.
    """
    values = _real_values(bits, minimum_count=1, maximum_count=5, allow_boolean=True)
    if any(value not in (0.0, 1.0) for value in values):
        raise ValueError("Basis input values must be exactly zero or one.")

    # Cada passo desloca o prefixo binário e acrescenta o próximo bit: [1, 0, 1] -> 5.
    index = 0
    for value in values:
        index = 2 * index + int(value)
    state = np.zeros(2 ** len(values), dtype=np.complex128)
    state[index] = 1.0
    return state


def expected_angle(angles: RealInput) -> NDArray[np.complex128]:
    """Calcula o estado esperado para um a cinco ângulos reais finitos, em radianos.

    Cada ângulo gera [cos(ângulo/2), sin(ângulo/2)], o estado de RY(ângulo)|0>.
    O produto tensorial mantém a primeira característica à esquerda, associada a q(n-1).
    """
    values = _real_values(angles, minimum_count=1, maximum_count=5)
    state = np.array([1.0], dtype=np.complex128)
    for angle in values:
        local_state = np.array([math.cos(angle / 2.0), math.sin(angle / 2.0)], dtype=np.complex128)
        # Acrescentar o estado local à direita preserva a ordem das características.
        state = np.asarray(np.kron(state, local_state), dtype=np.complex128)
    return state


def expected_amplitude(features: RealInput) -> NDArray[np.complex128]:
    """Normaliza de dois a 32 valores reais, preservando sinais e os índices das amplitudes.

    A norma usa Decimal com 80 dígitos, sem reutilizar o encoder. Os coeficientes
    voltam à precisão float64 e são armazenados em um vetor de tipo complexo.
    Zeros completam a potência de dois: [1, -2, 3] gera [1, -2, 3, 0]/sqrt(14).
    """
    values = _real_values(features, minimum_count=2, maximum_count=32)
    if not any(value != 0.0 for value in values):
        raise ValueError("Amplitude input must contain a nonzero value.")

    # Decimal calcula a norma por outro caminho, independente da escala usada no encoder.
    with localcontext() as context:
        context.prec = 80
        # from_float preserva o float recebido; os cálculos seguintes usam 80 dígitos.
        decimal_values = tuple(Decimal.from_float(value) for value in values)
        squared_norm = sum((value * value for value in decimal_values), Decimal(0))
        norm = squared_norm.sqrt()
        # Só os coeficientes normalizados voltam à precisão float64 para comparar o circuito.
        normalized = tuple(float(value / norm) for value in decimal_values)

    # O tamanho sobe até a próxima potência de dois; zeros ao fim não alteram a norma.
    state_size = 1 << (len(values) - 1).bit_length()
    state = np.zeros(state_size, dtype=np.complex128)
    state[: len(values)] = normalized
    return state
