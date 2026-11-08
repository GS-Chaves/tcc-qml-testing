"""S2 deve ser reprodutível pela semente e passar contra os encoders corretos."""

import pytest

from qml_encoding.suites import s2_generated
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


@pytest.mark.parametrize("seed", [0, 99, 2024])
def test_fewer_samples_preserve_the_prefix_in_every_stratum(seed):
    short_run = generate_s2_cases(seed=seed, samples_per_size=2)
    long_run = {case.id: case for case in generate_s2_cases(seed=seed, samples_per_size=5)}

    assert all(long_run[case.id] == case for case in short_run)


def test_reordering_and_extending_the_grid_preserves_existing_inputs(monkeypatch):
    original = generate_s2_cases(seed=2024, samples_per_size=2)
    monkeypatch.setattr(s2_generated, "BASIS_SIZES", (5, *reversed(s2_generated.BASIS_SIZES)))
    monkeypatch.setattr(s2_generated, "ANGLE_SIZES", (5, *reversed(s2_generated.ANGLE_SIZES)))
    monkeypatch.setattr(
        s2_generated, "AMPLITUDE_SIZES", (32, *reversed(s2_generated.AMPLITUDE_SIZES))
    )

    extended = {case.id: case for case in generate_s2_cases(seed=2024, samples_per_size=2)}

    assert all(extended[case.id] == case for case in original)


def test_every_stratum_has_a_complete_declared_class_cycle():
    from collections import Counter

    from qml_encoding.mutations import EncoderKind

    cases = generate_s2_cases(seed=99, samples_per_size=8)
    for encoder in EncoderKind:
        sizes = {len(case.values) for case in cases if case.encoder is encoder}
        for size in sizes:
            selected = [
                case for case in cases if case.encoder is encoder and len(case.values) == size
            ]
            assert len(selected) == 8
            assert Counter(case.class_label for case in selected) == {
                label: 2 for label in s2_generated.CLASS_CYCLE_BY_ENCODER[encoder]
            }


def test_structured_inputs_respect_domains_and_include_exact_boundaries():
    import math

    from qml_encoding.mutations import EncoderKind

    cases = generate_s2_cases(seed=99, samples_per_size=8)
    for case in cases:
        if case.encoder is EncoderKind.BASIS:
            assert set(case.values) <= {0.0, 1.0}
            if case.class_label == "ordered_bits" and len(case.values) > 1:
                assert case.values != tuple(reversed(case.values))
        elif case.encoder is EncoderKind.ANGLE:
            assert all(-math.pi <= value <= math.pi for value in case.values)
        else:
            assert all(-1 <= value <= 1 for value in case.values)
            assert any(value != 0 for value in case.values)
            if case.class_label in {"signed_sparse", "ordered_mixed"}:
                assert min(case.values) < 0 < max(case.values)
    for size in (1, 2, 3, 4):
        angle_values = [
            value
            for case in cases
            if case.encoder is EncoderKind.ANGLE and len(case.values) == size
            for value in case.values
        ]
        assert -math.pi in angle_values
        assert math.pi in angle_values


def test_zero_samples_produces_no_cases():
    assert generate_s2_cases(samples_per_size=0) == ()


def test_s2_all_classes_pass_at_the_reference():
    results = run_s2(seed=2024, samples_per_size=4)
    assert len(results) == 60
    assert all(result.passed for result in results)
