"""Entradas inválidas devem ser rejeitadas, e esse resultado fica fora de S1/S2/S3."""

from qml_encoding.suites.invalid_inputs import INVALID_INPUT_CASES, run_invalid_inputs


def test_invalid_input_cases_cover_all_three_encoders():
    encoders = {case.encoder for case in INVALID_INPUT_CASES}
    assert len(encoders) == 3


def test_every_invalid_input_is_rejected_without_an_unexpected_error():
    results = run_invalid_inputs()
    assert len(results) == len(INVALID_INPUT_CASES)
    for result in results:
        assert result.rejected, f"{result.id} deveria ter sido rejeitado ({result.reason})."
        assert result.unexpected_error is None
