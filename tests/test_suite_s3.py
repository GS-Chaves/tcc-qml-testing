"""As seis relações metamórficas de S3, isoladas e sobre a execução completa."""

import math

import pytest

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.s3_metamorphic import S3_RELATIONS, evaluate_relation, run_s3


def test_s3_declares_exactly_six_relations_across_the_three_encoders():
    assert len(S3_RELATIONS) == 6
    encoders = [encoder for encoder, _relation in S3_RELATIONS]
    assert encoders.count(EncoderKind.BASIS) == 2
    assert encoders.count(EncoderKind.ANGLE) == 2
    assert encoders.count(EncoderKind.AMPLITUDE) == 2


def test_basis_bit_flip_detects_the_expected_follow_up_state():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_bit_flip", (1.0, 0.0))
    assert result.applicable
    assert result.follow_up_values == (0.0, 0.0)
    assert result.passed


def test_basis_swap_positions_is_not_applicable_when_bits_are_equal():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_swap_positions", (1.0, 1.0))
    assert not result.applicable
    assert result.follow_up_values is None
    assert result.passed is None


def test_basis_swap_positions_is_applicable_when_bits_differ():
    result = evaluate_relation("case", EncoderKind.BASIS, "basis_swap_positions", (1.0, 0.0))
    assert result.applicable
    assert result.follow_up_values == (0.0, 1.0)
    assert result.passed


def test_angle_negate_relation_holds_for_a_known_pair():
    result = evaluate_relation(
        "case", EncoderKind.ANGLE, "angle_negate", (math.pi / 3, -1.1)
    )
    assert result.applicable
    assert result.passed


def test_angle_bounded_shift_holds_for_a_known_angle():
    result = evaluate_relation(
        "case", EncoderKind.ANGLE, "angle_bounded_shift", (math.pi / 4, -1.1)
    )
    assert result.applicable
    assert result.passed


def test_angle_bounded_shift_is_not_applicable_outside_the_domain_contract():
    result = evaluate_relation(
        "case", EncoderKind.ANGLE, "angle_bounded_shift", (4.0,)
    )
    assert not result.applicable


def test_amplitude_positive_scale_preserves_the_normalized_state():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_positive_scale", (1.0, -2.0, 3.0)
    )
    assert result.applicable
    assert result.passed


def test_amplitude_permute_components_is_not_applicable_for_a_single_value():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_permute_components", (1.0,)
    )
    assert not result.applicable


def test_amplitude_permute_components_is_applicable_for_two_values():
    result = evaluate_relation(
        "case", EncoderKind.AMPLITUDE, "amplitude_permute_components", (0.0, 1.0)
    )
    assert result.applicable
    assert result.passed


def test_run_s3_only_marks_failures_when_applicable():
    results = run_s3(samples_per_size=2)
    assert len(results) > 0
    for result in results:
        if not result.applicable:
            assert result.passed is None
        else:
            assert result.passed is not None
            assert result.passed, f"{result.id} falhou a relação {result.relation}."


@pytest.mark.parametrize("relation", [relation for _encoder, relation in S3_RELATIONS])
def test_every_declared_relation_is_exercised_by_run_s3(relation):
    results = run_s3(samples_per_size=2)
    assert any(result.relation == relation for result in results)
