"""Qualifica Basis exaustivamente na grade n=1..4; não adiciona casos a S1.

O índice é calculado aqui por pesos posicionais explícitos. Encoder e oráculo
são comparados separadamente com esse vetor, para não mascarar um erro comum.
"""

from itertools import product

import numpy as np
import pytest

from qml_encoding.encoders import basis_encode
from qml_encoding.observations import logical_statevector
from qml_encoding.oracles import expected_basis

_BASIS_INPUTS = [bits for size in (1, 2, 3, 4) for bits in product((0, 1), repeat=size)]


def test_exhaustive_basis_grid_has_thirty_unique_inputs():
    assert len(_BASIS_INPUTS) == len(set(_BASIS_INPUTS)) == 30


@pytest.mark.parametrize("bits", _BASIS_INPUTS)
def test_basis_encoder_and_oracle_match_independent_positional_index(bits):
    size = len(bits)
    index = sum(bit * 2 ** (size - position - 1) for position, bit in enumerate(bits))
    expected = np.zeros(2**size, dtype=np.complex128)
    expected[index] = 1.0
    np.testing.assert_allclose(expected_basis(bits), expected, atol=1e-12, rtol=0)
    np.testing.assert_allclose(
        logical_statevector(basis_encode(bits)), expected, atol=1e-12, rtol=0
    )
