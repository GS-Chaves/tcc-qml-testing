"""Testa evidências independentes e denominadores por estrato, sem executar suítes."""

import math

import pytest
from qiskit import QuantumCircuit

from qml_encoding import mutation_qualification
from qml_encoding.encoders import angle_encode, basis_encode
from qml_encoding.mutation_qualification import qualify_mutants
from qml_encoding.mutations import ALL_MUTATION_CATALOG, EncoderKind, MutationId, build_mutant
from qml_encoding.observations import fidelity, logical_statevector
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis

FULL_GRID = {
    EncoderKind.BASIS: tuple(range(1, 6)),
    EncoderKind.ANGLE: tuple(range(1, 6)),
    EncoderKind.AMPLITUDE: tuple(range(2, 33)),
}
ORACLES = {
    EncoderKind.BASIS: expected_basis,
    EncoderKind.ANGLE: expected_angle,
    EncoderKind.AMPLITUDE: expected_amplitude,
}


def test_every_catalog_mutant_is_classified_in_every_compatible_dimension() -> None:
    records = qualify_mutants(FULL_GRID)
    expected_keys = {
        (spec.id.value, dimension)
        for spec in ALL_MUTATION_CATALOG.values()
        for dimension in FULL_GRID[spec.encoder]
    }
    assert {(record["mutation_id"], record["dimension"]) for record in records} == expected_keys
    assert len(records) == len(expected_keys)
    assert {record["status"] for record in records} == {"eligible", "equivalent", "duplicate"}
    for record in records:
        assert record["category"]
        assert record["justification"]
        if record["status"] in ("equivalent", "duplicate"):
            assert record["detection_mode"] == "proof"
            assert record["witness"] is None
            continue
        witness = record["witness"]
        assert len(witness) == record["dimension"]
        encoder = EncoderKind(record["encoder"])
        mutation = MutationId(record["mutation_id"])
        expected = ORACLES[encoder](witness)
        if encoder is EncoderKind.ANGLE:
            assert all(-math.pi <= value <= math.pi for value in witness)
        if record["detection_mode"] == "exception":
            assert record["fidelity"] is None
            with pytest.raises(ValueError):
                build_mutant(encoder, witness, mutation)
        else:
            actual = logical_statevector(build_mutant(encoder, witness, mutation))
            score = fidelity(expected, actual)
            assert 1.0 - score > 1e-10
            assert record["fidelity"] == pytest.approx(score)


def test_only_explicit_equivalence_arguments_exclude_dimensional_candidates() -> None:
    records = qualify_mutants(FULL_GRID)
    equivalent = {
        (record["mutation_id"], record["dimension"])
        for record in records
        if record["status"] == "equivalent"
    }
    assert equivalent == {
        (MutationId.BASIS_REVERSE_FEATURES.value, 1),
        (MutationId.ANGLE_REVERSE_FEATURES.value, 1),
        (MutationId.AMPLITUDE_REVERSE_QUBIT_ORDER.value, 2),
        *{
            (mutation.value, dimension)
            for mutation in (
                MutationId.AMPLITUDE_PREPEND_PADDING,
                MutationId.AMPLITUDE_REJECT_NON_POWER_TWO,
            )
            for dimension in (2, 4, 8, 16, 32)
        },
    }


def test_surviving_probes_do_not_become_an_equivalence_claim(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        mutation_qualification,
        "build_mutant",
        lambda encoder, values, mutation: angle_encode(values),
    )
    records = qualify_mutants({EncoderKind.ANGLE: (3,)})
    assert all(record["status"] == "unresolved" for record in records)
    assert all(record["probe_count"] > 0 for record in records)
    assert all(record["witness"] is None for record in records)


def test_unexpected_infrastructure_failure_is_not_an_eligible_mutant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed_builder(*args: object) -> QuantumCircuit:
        raise RuntimeError("unavailable simulation backend")

    monkeypatch.setattr(mutation_qualification, "build_mutant", failed_builder)
    records = qualify_mutants({EncoderKind.BASIS: (2,)})
    assert all(record["status"] == "invalid" for record in records)
    assert all(record["detection_mode"] == "qualification_error" for record in records)
    assert all(record["witness"] is None for record in records)


def test_dimension_violation_is_qualified_without_comparing_different_sized_states(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        mutation_qualification,
        "build_mutant",
        lambda encoder, values, mutation: QuantumCircuit(len(values) + 1),
    )
    records = qualify_mutants({EncoderKind.BASIS: (2,)})
    assert all(record["status"] == "eligible" for record in records)
    assert all(record["detection_mode"] == "dimension" for record in records)
    assert all(record["fidelity"] is None for record in records)


def test_declared_rejection_of_valid_inputs_is_a_separate_detection_mode() -> None:
    records = qualify_mutants({EncoderKind.ANGLE: (1,), EncoderKind.AMPLITUDE: (3,)})
    by_id = {record["mutation_id"]: record for record in records}
    for mutation in (
        MutationId.ANGLE_REJECT_NEGATIVE,
        MutationId.AMPLITUDE_REJECT_NON_POWER_TWO,
    ):
        assert by_id[mutation]["status"] == "eligible"
        assert by_id[mutation]["detection_mode"] == "exception"


def test_qualification_is_reproducible_and_has_no_suite_seed_dependency() -> None:
    grid = {EncoderKind.BASIS: (2,), EncoderKind.ANGLE: (3,), EncoderKind.AMPLITUDE: (3, 4)}
    assert qualify_mutants(grid) == qualify_mutants(grid)


def test_invalid_strata_are_recorded_instead_of_silently_excluded() -> None:
    records = qualify_mutants({EncoderKind.BASIS: (0, 6), EncoderKind.AMPLITUDE: (1, 33)})
    assert records
    assert all(record["status"] == "invalid" for record in records)


@pytest.mark.parametrize("tolerance", (0.0, -1e-10, 1.0, float("nan"), float("inf")))
def test_invalid_tolerance_is_rejected(tolerance: float) -> None:
    with pytest.raises(ValueError, match="tolerance"):
        qualify_mutants(FULL_GRID, tolerance=tolerance)


def test_unknown_failure_is_not_confused_with_declared_input_rejection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed_builder(*args: object) -> QuantumCircuit:
        raise ValueError("wrong library configuration")

    monkeypatch.setattr(mutation_qualification, "build_mutant", failed_builder)
    records = qualify_mutants({EncoderKind.BASIS: (2,), EncoderKind.ANGLE: (2,)})
    assert all(record["status"] == "invalid" for record in records)


def test_identical_defects_in_one_bit_are_identified_without_calling_them_correct() -> None:
    records = qualify_mutants({EncoderKind.BASIS: (1, 2)})
    last_x = {
        record["dimension"]: record
        for record in records
        if record["mutation_id"] == MutationId.BASIS_OMIT_LAST_X.value
    }
    assert last_x[1]["status"] == "duplicate"
    assert last_x[1]["equivalent_to_mutant"] == MutationId.BASIS_OMIT_FIRST_X.value
    assert last_x[2]["equivalent_to_mutant"] is None


def test_equivalence_proof_is_not_created_for_one_inactive_witness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Forçar apenas zeros oculta a omissão de X. Não muda o contrato nem prova equivalência.
    monkeypatch.setattr(
        mutation_qualification, "_qualification_probes", lambda encoder, dimension: [(0, 0)]
    )
    records = qualify_mutants({EncoderKind.BASIS: (2,)})
    assert all(record["status"] == "unresolved" for record in records)
    assert fidelity(expected_basis((0, 0)), logical_statevector(basis_encode((0, 0)))) == 1.0
