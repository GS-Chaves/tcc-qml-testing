"""Verifica os limites e as rejeições dos contratos de entrada."""

from collections import UserList

import numpy as np
import pytest

from qml_encoding.encoders.validation import (
    validate_amplitude_input,
    validate_angle_input,
    validate_basis_input,
)


@pytest.mark.parametrize("values", [[True, False], [0, 1], [0.0, 1.0], (1, 0, 1)])
def test_basis_accepts_only_exact_binary_values(values):
    """Confere as representações binárias permitidas no contrato."""
    np.testing.assert_array_equal(validate_basis_input(values), values)


@pytest.mark.parametrize("values", [[0.5, 1], [0, -1], [0, 2]])
def test_basis_rejects_nonbinary_values(values):
    """Rejeita números finitos que não representam um bit exato."""
    with pytest.raises(ValueError, match="exact binary"):
        validate_basis_input(values)


@pytest.mark.parametrize("validator", [validate_angle_input, validate_amplitude_input])
@pytest.mark.parametrize(
    "values",
    [
        [True, 1.0],
        [1.0, False],
        (True, 1.0),
        np.array([True, False]),
        UserList([True, 1.0]),
        UserList([1.0, np.bool_(False)]),
    ],
)
def test_real_encoders_reject_boolean_features(validator, values):
    """Evita que a coerção transforme booleanos em dados reais aceitos."""
    with pytest.raises(TypeError):
        validator(values)


@pytest.mark.parametrize("validator", [validate_angle_input, validate_amplitude_input])
def test_real_encoders_accept_numeric_user_list(validator):
    """Mantém o suporte a sequências gerais quando seus valores são reais válidos."""
    values = UserList([0.2, -0.3])
    np.testing.assert_array_equal(validator(values), [0.2, -0.3])


@pytest.mark.parametrize(
    "validator", [validate_basis_input, validate_angle_input, validate_amplitude_input]
)
@pytest.mark.parametrize(
    "values",
    [
        ["0", "1"],
        [0j, 1 + 0j],
        np.array([0, 1], dtype=complex),
        np.array([0, 1], dtype=object),
        np.ma.array([0, 1], mask=[False, True]),
    ],
)
def test_encoders_reject_unsupported_types_before_conversion(validator, values):
    """Rejeita tipos que perderiam informação ou ganhariam significado por coerção."""
    with pytest.raises(TypeError):
        validator(values)


@pytest.mark.parametrize(
    "validator", [validate_basis_input, validate_angle_input, validate_amplitude_input]
)
@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_encoders_reject_nonfinite_values(validator, value):
    """Impede a construção de circuitos com valores não finitos."""
    with pytest.raises(ValueError, match="finite"):
        validator([value, 1])


@pytest.mark.parametrize(
    "validator", [validate_basis_input, validate_angle_input, validate_amplitude_input]
)
@pytest.mark.parametrize("values", [[], 1, [[0, 1]], [[0], [1]], [[0], [1, 0]]])
def test_encoders_reject_invalid_shapes(validator, values):
    """Exige um vetor simples, sem escalares, matrizes ou listas irregulares."""
    with pytest.raises(ValueError):
        validator(values)


@pytest.mark.parametrize("validator", [validate_basis_input, validate_angle_input])
def test_bit_and_angle_vectors_require_one_to_five_entries(validator):
    """Confere os dois limites aceitos e a primeira dimensão acima do máximo."""
    assert len(validator([1])) == 1
    assert len(validator([1] * 5)) == 5
    with pytest.raises(ValueError):
        validator([1] * 6)


def test_amplitude_length_and_nonzero_contract():
    """Confere os limites de amplitude sem introduzir padding na validação."""
    assert len(validate_amplitude_input([1, 2])) == 2
    assert len(validate_amplitude_input([1, 2, 3])) == 3
    assert len(validate_amplitude_input([1] * 32)) == 32
    for values in ([1], [1] * 33, [0, 0], [-0.0, 0.0]):
        with pytest.raises(ValueError):
            validate_amplitude_input(values)


@pytest.mark.parametrize(
    "validator", [validate_basis_input, validate_angle_input, validate_amplitude_input]
)
def test_validation_returns_an_independent_copy(validator):
    """Garante que usar o resultado da validação não modifica a entrada."""
    values = np.array([0.0, 1.0])
    validated = validator(values)
    validated[0] = 1
    np.testing.assert_array_equal(values, [0.0, 1.0])


def test_basis_does_not_round_nonbinary_values_before_validation():
    """Preserva a rejeição de um real que só vira um após arredondamento."""
    near_one = np.nextafter(np.longdouble(1), np.longdouble(2))
    with pytest.raises(ValueError, match="exact binary"):
        validate_basis_input(np.array([near_one, 0], dtype=np.longdouble))
