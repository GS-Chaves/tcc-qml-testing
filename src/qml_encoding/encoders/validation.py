"""Validação dos dados aceitos pelos três encoders."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

MAX_QUBITS = 5
MAX_AMPLITUDES = 2**MAX_QUBITS

NumericVector = Sequence[float] | NDArray[np.generic]


def _numeric_vector(
    values: NumericVector,
    *,
    minimum_size: int,
    maximum_size: int,
    allow_boolean: bool,
) -> NDArray[np.generic]:
    """Valida tipo, forma e finitude, preservando os valores antes da conversão."""
    if isinstance(values, np.ma.MaskedArray):
        raise TypeError("Masked arrays are not supported.")
    # Confere antes que o NumPy converta booleanos de uma lista mista em números comuns.
    if not allow_boolean and isinstance(values, Sequence) and not isinstance(values, np.ndarray):
        if any(isinstance(value, (bool, np.bool_)) for value in values):
            raise TypeError("Boolean values are not accepted as real features.")

    array = np.asarray(values)
    if array.ndim != 1:
        raise ValueError("Input must be a one-dimensional vector.")
    if not minimum_size <= array.size <= maximum_size:
        raise ValueError(f"Input must contain between {minimum_size} and {maximum_size} values.")
    # Tipos do NumPy: b=booleano, i=inteiro com sinal, u=inteiro sem sinal, f=real.
    allowed_kinds = "biuf" if allow_boolean else "iuf"
    if array.dtype.kind not in allowed_kinds:
        raise TypeError("Input must contain real numeric values of a supported type.")
    if not np.all(np.isfinite(array)):
        raise ValueError("Input values must be finite.")
    return np.array(array, copy=True)


def _as_float64(values: NDArray[np.generic]) -> NDArray[np.float64]:
    """Copia reais validados para float64 e rejeita conversões que gerem valores não finitos.

    Um valor finito em um tipo mais amplo pode transbordar na conversão.
    O aviso é suprimido localmente, mas o resultado é conferido e rejeitado em seguida.
    """
    with np.errstate(over="ignore", invalid="ignore"):
        result = np.array(values, dtype=np.float64, copy=True)
    if not np.all(np.isfinite(result)):
        raise ValueError("Input values must be representable as finite float64 values.")
    return result


def validate_basis_input(bits: NumericVector) -> NDArray[np.int64]:
    """Aceita de um a cinco bits exatos e devolve uma cópia inteira."""
    values = _numeric_vector(bits, minimum_size=1, maximum_size=MAX_QUBITS, allow_boolean=True)
    # Confere bits exatos antes que a conversão arredonde um valor próximo para zero ou um.
    if not np.all((values == 0) | (values == 1)):
        raise ValueError("Basis input must contain only exact binary values 0 and 1.")
    return values.astype(np.int64)


def validate_angle_input(angles: NumericVector) -> NDArray[np.float64]:
    """Aceita de um a cinco ângulos reais finitos, medidos em radianos."""
    return _as_float64(
        _numeric_vector(angles, minimum_size=1, maximum_size=MAX_QUBITS, allow_boolean=False)
    )


def validate_amplitude_input(features: NumericVector) -> NDArray[np.float64]:
    """Aceita de dois a 32 reais finitos em um vetor não nulo, sem preenchê-lo."""
    values = _as_float64(
        _numeric_vector(features, minimum_size=2, maximum_size=MAX_AMPLITUDES, allow_boolean=False)
    )
    # Confere após a conversão: valores pequenos demais podem ter sido arredondados para zero.
    if not np.any(values):
        raise ValueError("Amplitude input must contain at least one nonzero value.")
    return values
