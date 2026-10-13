"""Casos analíticos e fronteiras dos oráculos independentes."""

import math

import numpy as np
import pytest

from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis


@pytest.mark.parametrize("oracle", [expected_basis, expected_angle, expected_amplitude])
def test_oracles_reject_masked_values_before_reading_hidden_data(oracle):
    """Mantém o contrato dos encoders sem descartar silenciosamente uma máscara."""
    values = np.ma.array([1, 0], mask=[True, False])
    with pytest.raises(ValueError, match="Masked inputs"):
        oracle(values)


@pytest.mark.parametrize(
    ("bits", "index"),
    [([0], 0), ([1], 1), ([1, 0], 2), ([0, 1], 1), ([True, False, True], 5), ([1] * 5, 31)],
)
def test_basis_places_first_bit_at_most_significant_position(bits, index):
    """Confere os índices conhecidos da convenção lógica."""
    state = expected_basis(bits)
    assert state.size == 2 ** len(bits)
    assert np.count_nonzero(state) == 1
    assert state[index] == 1.0


def test_basis_accepts_exact_real_binary_values():
    """Aceita zero e um reais sem arredondar valores próximos."""
    np.testing.assert_array_equal(expected_basis([1.0, 0.0]), [0, 0, 1, 0])
    with pytest.raises(ValueError):
        expected_basis([1.0 - 1e-15, 0.0])


@pytest.mark.parametrize(
    "bits",
    [
        [],
        [0] * 6,
        [2, 0],
        [-1, 0],
        [0.5],
        [math.nan],
        [math.inf],
        [1 + 0j],
        ["1"],
        [[0, 1]],
        np.array([0, 1], dtype=object),
    ],
)
def test_basis_rejects_values_outside_its_contract(bits):
    """Recusa entradas que não representam uma sequência binária válida."""
    with pytest.raises(ValueError):
        expected_basis(bits)


def test_angle_matches_a_known_two_qubit_product():
    """Confere RY de pi no primeiro qubit e de pi sobre dois no segundo."""
    state = expected_angle([math.pi, math.pi / 2])
    np.testing.assert_allclose(
        state, [0, 0, 1 / math.sqrt(2), 1 / math.sqrt(2)], atol=1e-12, rtol=0
    )


def test_angle_preserves_negative_rotation_sign():
    """Mantém o sinal relativo introduzido por uma rotação negativa."""
    np.testing.assert_allclose(
        expected_angle([-math.pi / 2]), [1 / math.sqrt(2), -1 / math.sqrt(2)], atol=1e-12, rtol=0
    )


def test_angle_two_pi_shift_changes_only_global_sign():
    """Confere a fase global resultante de acrescentar dois pi a um ângulo."""
    original = expected_angle([0.3, -0.7])
    shifted = expected_angle([0.3 + 2 * math.pi, -0.7])
    np.testing.assert_allclose(shifted, -original, atol=1e-12, rtol=0)


@pytest.mark.parametrize(
    "angles",
    [
        [],
        [0] * 6,
        [True],
        [True, 0.2],
        [math.nan],
        [math.inf],
        [1 + 0j],
        ["1"],
        [[0.1]],
        np.array([0.1], dtype=object),
    ],
)
def test_angle_rejects_values_outside_its_contract(angles):
    """Recusa dimensões e tipos incompatíveis com ângulos reais finitos."""
    with pytest.raises(ValueError):
        expected_angle(angles)


def test_amplitude_preserves_signed_values_and_appends_zero_padding():
    """Normaliza os valores originais antes de completar o vetor com zeros."""
    actual = expected_amplitude([-1, 2, 3])
    np.testing.assert_allclose(actual, np.array([-1, 2, 3, 0]) / math.sqrt(14), atol=1e-12, rtol=0)


@pytest.mark.parametrize("count", range(2, 33))
def test_amplitude_uses_the_next_power_of_two(count):
    """Confere todos os comprimentos de entrada aceitos e seus preenchimentos."""
    state = expected_amplitude([1.0] * count)
    assert state.size == 1 << (count - 1).bit_length()
    np.testing.assert_allclose(state[:count], 1 / math.sqrt(count), atol=1e-12, rtol=0)
    np.testing.assert_array_equal(state[count:], 0)


@pytest.mark.parametrize("scale", [np.finfo(float).max, np.nextafter(0.0, 1.0)])
def test_amplitude_normalization_handles_extreme_finite_scales(scale):
    """Evita overflow e underflow ao normalizar valores finitos extremos."""
    np.testing.assert_allclose(
        expected_amplitude([scale, -scale, scale, -scale]),
        [0.5, -0.5, 0.5, -0.5],
        atol=1e-12,
        rtol=0,
    )


def test_amplitude_does_not_modify_the_input():
    """Preserva o vetor fornecido mesmo quando a normalização é necessária."""
    features = np.array([3.0, 4.0, -5.0])
    before = features.copy()
    expected_amplitude(features)
    np.testing.assert_array_equal(features, before)


@pytest.mark.parametrize(
    "features",
    [
        [],
        [1],
        [1] * 33,
        [0, 0],
        [True, 1.0],
        [math.nan, 1],
        [math.inf, 1],
        [1 + 0j, 2],
        ["1", "2"],
        [[1, 2]],
        np.array([1, 2], dtype=object),
    ],
)
def test_amplitude_rejects_values_outside_its_contract(features):
    """Recusa o vetor nulo e entradas fora dos limites de tipo e dimensão."""
    with pytest.raises(ValueError):
        expected_amplitude(features)
