"""Qualificação de tipos, precedência e aceitação, fora das métricas S1/S2/S3."""

import numpy as np
import pytest
from qiskit import QuantumCircuit

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.invalid_inputs import (
    INVALID_INPUT_CASES,
    VALID_INPUT_CASES,
    InvalidInputCase,
    evaluate_invalid_case,
    evaluate_valid_case,
    run_invalid_inputs,
    run_valid_inputs,
)


def test_complementary_cases_cover_all_three_encoders_with_unique_ids():
    for cases in (INVALID_INPUT_CASES, VALID_INPUT_CASES):
        assert {case.encoder for case in cases} == set(EncoderKind)
        assert len({case.id for case in cases}) == len(cases)


def test_every_invalid_input_is_rejected_with_its_specific_exception():
    results = run_invalid_inputs()
    assert len(results) == len(INVALID_INPUT_CASES)
    for case, result in zip(INVALID_INPUT_CASES, results, strict=True):
        assert result.rejected, f"{result.id} deveria ser rejeitado ({result.reason})."
        assert result.unexpected_error is None
        assert result.observed_exception == result.expected_exception
        assert result.observed_exception == case.expected_exception.__name__


@pytest.mark.parametrize("expected,observed", [(TypeError, ValueError), (ValueError, TypeError)])
def test_wrong_exception_type_is_a_failure(expected, observed):
    case = InvalidInputCase("typed-error", EncoderKind.BASIS, (), "Exceção exata.", expected)

    def wrong_type(values):
        raise observed("Outra categoria de violação")

    result = evaluate_invalid_case(case, encode_fn=wrong_type)
    assert not result.rejected
    assert result.expected_exception == expected.__name__
    assert result.observed_exception == observed.__name__
    assert result.unexpected_error == observed.__name__


def test_accepting_an_invalid_input_is_a_failure():
    result = evaluate_invalid_case(INVALID_INPUT_CASES[0], encode_fn=lambda _: QuantumCircuit(1))
    assert not result.rejected
    assert result.observed_exception is None


def test_unrelated_exception_is_a_failure():
    def broken_encoder(values):
        raise RuntimeError("Implementação quebrada")

    result = evaluate_invalid_case(INVALID_INPUT_CASES[0], encode_fn=broken_encoder)
    assert not result.rejected
    assert result.unexpected_error == "RuntimeError"


def test_every_valid_complementary_case_is_accepted_with_correct_state():
    results = run_valid_inputs()
    assert len(results) == len(VALID_INPUT_CASES)
    for result in results:
        assert result.accepted, result.id
        assert result.passed, result.id
        assert result.fidelity >= 1 - 1e-10
        assert result.unexpected_error is None


def test_valid_input_rejection_is_distinguished_from_an_invalid_output():
    case = VALID_INPUT_CASES[0]

    def rejecting_encoder(values):
        raise ValueError("Rejeição indevida")

    rejected = evaluate_valid_case(case, encode_fn=rejecting_encoder)
    assert not rejected.accepted
    assert not rejected.passed
    assert rejected.unexpected_error == "ValueError"
    invalid_output = evaluate_valid_case(case, encode_fn=lambda _: QuantumCircuit(1))
    assert invalid_output.accepted
    assert not invalid_output.passed


def test_boolean_origin_is_only_rejected_while_identifiable():
    for encoder in (EncoderKind.ANGLE, EncoderKind.AMPLITUDE):
        invalid = [
            case
            for case in INVALID_INPUT_CASES
            if case.encoder is encoder and case.id.endswith("mixed-boolean")
        ]
        valid = [
            case
            for case in VALID_INPUT_CASES
            if case.encoder is encoder and case.id.endswith("converted-boolean")
        ]
        assert len(invalid) == len(valid) == 1
        assert isinstance(invalid[0].values[0], bool)
        assert isinstance(valid[0].values, np.ndarray)
        assert valid[0].values.dtype.kind == "f"
        assert evaluate_invalid_case(invalid[0]).rejected
        assert evaluate_valid_case(valid[0]).passed


def test_rejection_precedence_is_exercised_in_each_contract():
    cases = {case.id: case for case in INVALID_INPUT_CASES}
    for encoder in EncoderKind:
        assert cases[f"invalid-{encoder.value}-shape-before-dtype"].expected_exception is ValueError
        assert cases[f"invalid-{encoder.value}-size-before-dtype"].expected_exception is ValueError
    for encoder in (EncoderKind.ANGLE, EncoderKind.AMPLITUDE):
        assert cases[f"invalid-{encoder.value}-boolean-before-size"].expected_exception is TypeError
        assert (
            cases[f"invalid-{encoder.value}-array-size-before-boolean"].expected_exception
            is ValueError
        )
