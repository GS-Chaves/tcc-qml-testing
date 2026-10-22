import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from qiskit import QuantumCircuit

import qml_encoding.mutations as mutations
import qml_encoding.provenance as provenance
import qml_encoding.qualification as qualification
from qml_encoding.cases import CaseSource, qualification_cases
from qml_encoding.mutations import EncoderKind
from qml_encoding.qualification import (
    ExecutionStatus,
    Relation,
    main,
    qualify_case,
    run_qualification,
    save_report,
)


def test_corpus_covers_every_supported_dimension_and_is_reproducible():
    first = qualification_cases(seed=42, cases_per_size=1)
    assert first == qualification_cases(seed=42, cases_per_size=1)
    assert first != qualification_cases(seed=43, cases_per_size=1)
    assert len({case.id for case in first}) == len(first)
    for encoder, sizes in (
        (EncoderKind.BASIS, set(range(1, 6))),
        (EncoderKind.ANGLE, set(range(1, 6))),
        (EncoderKind.AMPLITUDE, set(range(2, 33))),
    ):
        assert {len(case.values) for case in first if case.encoder is encoder} == sizes
    assert sum(case.source is CaseSource.EXHAUSTIVE for case in first) == 62


@pytest.mark.parametrize("seed,count", [(-1, 1), (2**32, 1), (True, 1), (0, -1), (0, 65)])
def test_generation_has_explicit_bounds(seed, count):
    with pytest.raises(ValueError):
        qualification_cases(seed, count)


def test_report_qualifies_baseline_mutant_witnesses_and_equivalent_controls():
    report = run_qualification(cases_per_size=0)
    assert report["summary"]["qualified"]
    assert report["summary"]["cases_by_category"]["mutant_witness"] == len(
        mutations.MUTATION_CATALOG
    )
    assert report["summary"]["cases_by_category"]["equivalent_control"] == 3
    assert report["configuration"]["shots"] is None
    assert all(record["status"] == ExecutionStatus.SUCCESS for record in report["records"])
    witness = next(
        record
        for record in report["records"]
        if record["case_id"] == "angle_replace_ry_with_rx-witness"
    )
    assert witness["probability_errors"]["Z"] < 1e-10
    assert witness["probability_errors"]["X"] > 1e-3
    assert witness["state_fidelity"] < 0.99
    assert report["environment"]["source_hashes"]


def test_nan_observation_fails_instead_of_becoming_an_equivalent_state(monkeypatch):
    monkeypatch.setattr(qualification, "logical_statevector", lambda circuit: np.array([np.nan, 0]))
    record = qualify_case(
        "invalid",
        EncoderKind.BASIS,
        (0,),
        lambda: QuantumCircuit(1),
        Relation.EQUIVALENT,
        category="baseline",
    )
    assert not record["qualified"]
    assert record["status"] == ExecutionStatus.INVALID_STATE
    assert record["observed_relation"] is None
    assert "state_fidelity" not in record
    json.dumps(record, allow_nan=False)


def test_execution_error_is_distinct_from_a_semantic_difference():
    def broken_circuit():
        raise RuntimeError("synthetic execution failure")

    record = qualify_case(
        "execution",
        EncoderKind.BASIS,
        (0,),
        broken_circuit,
        Relation.DIFFERENT,
        category="mutant_witness",
    )
    assert record["status"] == ExecutionStatus.EXECUTION_ERROR
    assert not record["qualified"]
    assert record["observed_relation"] is None


def test_mutants_are_not_evaluated_when_baseline_qualification_fails(monkeypatch):
    encoders = dict(qualification.ENCODERS)
    encoders[EncoderKind.BASIS] = lambda values: QuantumCircuit(len(values))
    monkeypatch.setattr(qualification, "ENCODERS", encoders)
    report = run_qualification(cases_per_size=0)
    assert not report["summary"]["qualified"]
    assert not report["summary"]["mutants_evaluated"]
    assert {record["category"] for record in report["records"]} == {"baseline"}


def test_every_catalog_input_is_qualified_on_the_original_encoder(monkeypatch):
    original = mutations.amplitude_encode

    def defective_encoder(values):
        if tuple(values) == (-1, 1, 1, 1):
            return QuantumCircuit(2)
        return original(values)

    encoders = dict(qualification.ENCODERS)
    encoders[EncoderKind.AMPLITUDE] = defective_encoder
    monkeypatch.setattr(qualification, "ENCODERS", encoders)
    monkeypatch.setattr(mutations, "amplitude_encode", defective_encoder)
    report = run_qualification(cases_per_size=0)
    assert not report["summary"]["qualified"]
    assert not report["summary"]["mutants_evaluated"]
    assert any(
        not record["qualified"] and record["input"] == [-1, 1, 1, 1] for record in report["records"]
    )


def test_installed_package_does_not_inherit_an_unrelated_parent_checkout(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    (tmp_path / "pyproject.toml").write_text("[project]\nname='unrelated'\n")
    wheel_module = tmp_path / ".venv/lib/python3.13/site-packages/qml_encoding/provenance.py"
    monkeypatch.setattr(provenance, "__file__", str(wheel_module))
    assert provenance.repository_root() is None
    source_module = tmp_path / "src/qml_encoding/provenance.py"
    monkeypatch.setattr(provenance, "__file__", str(source_module))
    assert provenance.repository_root() == tmp_path


def test_source_changes_invalidate_the_run(monkeypatch):
    monkeypatch.setattr(qualification, "source_hashes", lambda: {"different.py": "changed"})
    report = run_qualification(cases_per_size=0)
    assert not report["summary"]["sources_unchanged_during_run"]
    assert not report["summary"]["qualified"]


def test_saved_evidence_has_valid_hashes_and_cannot_be_overwritten(tmp_path):
    report = run_qualification(cases_per_size=0)
    output = tmp_path / "evidence"
    save_report(report, output)
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["complete"]
    for name, digest in manifest["files"].items():
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == digest
    assert b"\r\n" not in (output / "qualification.csv").read_bytes()
    with (output / "qualification.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == report["summary"]["total_cases"]
    with pytest.raises(FileExistsError):
        save_report(report, output)


@pytest.mark.parametrize("extra", [["--seed", "-1"], ["--cases-per-size", "1000000"]])
def test_cli_rejects_invalid_configuration_before_writing(tmp_path, extra):
    output = tmp_path / "evidence"
    with pytest.raises(SystemExit) as error:
        main(["--output", str(output), *extra])
    assert error.value.code == 2
    assert not output.exists()


def test_cli_returns_failure_for_unsatisfied_qualification(tmp_path, monkeypatch):
    encoders = dict(qualification.ENCODERS)
    encoders[EncoderKind.BASIS] = lambda values: QuantumCircuit(len(values))
    monkeypatch.setattr(qualification, "ENCODERS", encoders)
    output = tmp_path / "failed"
    assert main(["--output", str(output), "--cases-per-size", "0"]) == 1
    assert (output / "manifest.json").is_file()


def test_report_refuses_nonfinite_values_before_creating_output(tmp_path):
    output = tmp_path / "evidence"
    with pytest.raises(ValueError):
        save_report({"bad_metric": float("nan")}, output)
    assert not output.exists()


def test_main_preserves_existing_output(tmp_path: Path):
    sentinel = tmp_path / "preserved.txt"
    sentinel.write_text("original")
    with pytest.raises(SystemExit) as error:
        main(["--output", str(tmp_path)])
    assert error.value.code == 2
    assert sentinel.read_text() == "original"
