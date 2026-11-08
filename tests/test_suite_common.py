"""Contrato comum da observação e distinção entre defeito e infraestrutura."""

import numpy as np
import pytest
from qiskit import QuantumCircuit

from qml_encoding.mutations import EncoderKind
from qml_encoding.suites import common
from qml_encoding.suites.common import (
    EncoderExecutionError,
    InvalidOutputError,
    evaluate_case,
    expected_state_size,
    observe_encoded,
)


@pytest.mark.parametrize(
    ("encoder", "values", "size"),
    [
        (EncoderKind.BASIS, (1.0, 0.0, 1.0), 8),
        (EncoderKind.ANGLE, (0.3, -0.4), 4),
        (EncoderKind.AMPLITUDE, (1.0, 2.0, 3.0), 4),
        (EncoderKind.AMPLITUDE, tuple(range(17)), 32),
    ],
)
def test_expected_size_is_a_property_of_the_input(encoder, values, size):
    assert expected_state_size(encoder, values) == size
    expected_qubits = size.bit_length() - 1
    for wrong_count in (expected_qubits - 1, expected_qubits + 1):
        with pytest.raises(InvalidOutputError, match="Input requires state dimension"):
            observe_encoded(encoder, values, lambda _, count=wrong_count: QuantumCircuit(count))


@pytest.mark.parametrize("bad_output", [None, [1, 0], "circuit"])
def test_non_circuit_outputs_are_contract_failures(bad_output):
    with pytest.raises(InvalidOutputError, match="QuantumCircuit") as caught:
        observe_encoded(EncoderKind.BASIS, (0.0,), lambda _: bad_output)
    assert caught.value.original_type == "TypeError"


@pytest.mark.parametrize("nonunitary", ["reset", "classical"])
def test_output_contract_rejects_nonunitary_or_classical_circuits(nonunitary):
    circuit = QuantumCircuit(1, 1) if nonunitary == "classical" else QuantumCircuit(1)
    if nonunitary == "reset":
        circuit.reset(0)
    with pytest.raises(InvalidOutputError):
        observe_encoded(EncoderKind.BASIS, (0.0,), lambda _: circuit)


@pytest.mark.parametrize(
    "bad_state",
    [
        np.array([np.nan, 0]),
        np.array([1, 1]),
        np.array([1, 0, 0, 0]),
    ],
)
def test_observer_output_is_rechecked_for_norm_finitude_and_dimension(monkeypatch, bad_state):
    monkeypatch.setattr(common, "logical_statevector", lambda _: bad_state)
    with pytest.raises(InvalidOutputError):
        observe_encoded(EncoderKind.BASIS, (0.0,), lambda _: QuantumCircuit(1))


def test_encoder_exception_preserves_original_type():
    def broken(_):
        raise ArithmeticError("encoder failed")

    with pytest.raises(EncoderExecutionError, match="encoder failed") as caught:
        observe_encoded(EncoderKind.BASIS, (0.0,), broken)
    assert caught.value.original_type == "ArithmeticError"
    assert isinstance(caught.value.__cause__, ArithmeticError)


def test_unknown_observer_failure_is_infrastructure_not_mutant_failure(monkeypatch):
    def broken(_):
        raise RuntimeError("observer unavailable")

    monkeypatch.setattr(common, "logical_statevector", broken)
    with pytest.raises(RuntimeError, match="observer unavailable"):
        observe_encoded(EncoderKind.BASIS, (0.0,), lambda _: QuantumCircuit(1))


def test_oracle_failure_happens_before_encoder_execution(monkeypatch):
    calls = []

    def broken_oracle(_):
        raise RuntimeError("oracle unavailable")

    monkeypatch.setitem(common._ORACLE_BY_KIND, EncoderKind.BASIS, broken_oracle)
    with pytest.raises(RuntimeError, match="oracle unavailable"):
        evaluate_case("case", EncoderKind.BASIS, (0.0,), encode_fn=lambda x: calls.append(x))
    assert calls == []


def test_oracle_dimension_failure_is_not_a_mutant_kill(monkeypatch):
    monkeypatch.setitem(common._ORACLE_BY_KIND, EncoderKind.BASIS, lambda _: np.array([1, 0, 0, 0]))
    with pytest.raises(ValueError, match="Oracle dimension"):
        evaluate_case("case", EncoderKind.BASIS, (0.0,))


def test_timeout_and_interrupt_base_exceptions_propagate():
    class CampaignTimeout(BaseException):
        pass

    def interrupted(_):
        raise CampaignTimeout()

    with pytest.raises(CampaignTimeout):
        observe_encoded(EncoderKind.BASIS, (0.0,), interrupted)


@pytest.mark.parametrize("tolerance", [-1e-5, 1.0, float("nan"), float("inf"), True])
def test_invalid_tolerance_is_configuration_error(tolerance):
    with pytest.raises(ValueError, match="tolerance"):
        evaluate_case("case", EncoderKind.BASIS, (0.0,), tolerance=tolerance)


def test_case_preserves_global_phase_and_records_numerical_evidence():
    circuit = QuantumCircuit(1)
    circuit.global_phase = 0.75
    result = evaluate_case("phase", EncoderKind.BASIS, (0.0,), encode_fn=lambda _: circuit)
    assert result.passed
    assert result.norm == pytest.approx(1)
    assert result.infidelity == pytest.approx(0)
