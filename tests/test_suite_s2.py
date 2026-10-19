"""S2 deve ser reprodutível pela semente e passar contra os encoders corretos."""

import pytest

from qml_encoding.suites.s2_generated import generate_s2_cases, run_s2


def test_same_seed_generates_the_same_cases():
    first = generate_s2_cases(seed=99, samples_per_size=3)
    second = generate_s2_cases(seed=99, samples_per_size=3)
    assert first == second


def test_different_seeds_generate_different_values():
    first = generate_s2_cases(seed=1, samples_per_size=3)
    second = generate_s2_cases(seed=2, samples_per_size=3)
    assert first != second


def test_generated_case_ids_are_unique():
    cases = generate_s2_cases(seed=99, samples_per_size=4)
    ids = [case.id for case in cases]
    assert len(ids) == len(set(ids))


def test_s2_passes_every_generated_case_against_the_reference_encoders():
    results = run_s2(seed=99, samples_per_size=3)
    assert len(results) > 0
    assert all(result.passed for result in results)


def test_samples_per_size_cannot_be_negative():
    with pytest.raises(ValueError, match="maior ou igual a zero"):
        generate_s2_cases(samples_per_size=-1)
