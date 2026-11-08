"""Qualifica preparações e mutantes em simulação ideal, com evidências locais."""

import argparse
import csv
import hashlib
import json
import math
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from enum import StrEnum
from functools import partial
from pathlib import Path
from types import MappingProxyType
from typing import Any

import numpy as np
from qiskit import QuantumCircuit

from qml_encoding.cases import DEFAULT_CASES_PER_SIZE, DEFAULT_SEED, qualification_cases
from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutations import (
    CONTROL_CATALOG,
    MUTATION_CATALOG,
    EncoderKind,
    build_control,
    build_mutant,
)
from qml_encoding.observations import (
    COMPARISON_ATOL,
    STATE_ATOL,
    MeasurementBasis,
    fidelity,
    logical_statevector,
    phase_aligned_error,
    probabilities,
    validate_state,
)
from qml_encoding.oracles import expected_amplitude, expected_angle, expected_basis
from qml_encoding.provenance import environment_manifest, source_hashes

REPORT_SCHEMA_VERSION = "1.0"
CONTRACT_VERSION = "2.0"
CATALOG_VERSION = "3.0"

ENCODERS = MappingProxyType(
    {
        EncoderKind.BASIS: basis_encode,
        EncoderKind.ANGLE: angle_encode,
        EncoderKind.AMPLITUDE: amplitude_encode,
    }
)
ORACLES = MappingProxyType(
    {
        EncoderKind.BASIS: expected_basis,
        EncoderKind.ANGLE: expected_angle,
        EncoderKind.AMPLITUDE: expected_amplitude,
    }
)


class Relation(StrEnum):
    """Identifica a relação física observada ou esperada entre os estados."""

    EQUIVALENT = "equivalent"
    DIFFERENT = "different"


class ExecutionStatus(StrEnum):
    """Distingue resultados utilizáveis de falhas na preparação ou observação."""

    SUCCESS = "success"
    ORACLE_ERROR = "oracle_error"
    EXECUTION_ERROR = "execution_error"
    INVALID_STATE = "invalid_state"


def _complex_values(state: np.ndarray) -> list[list[float]]:
    """Serializa amplitudes como pares real e imaginário sem perder os sinais."""
    return [[float(value.real), float(value.imag)] for value in state]


def _record_number(value: float) -> float | str:
    """Identifica valores não finitos sem gravar números inválidos em JSON."""
    number = float(value)
    return number if math.isfinite(number) else str(number)


def qualify_case(
    case_id: str,
    encoder: EncoderKind,
    values: Sequence[float],
    build_circuit: Callable[[], QuantumCircuit],
    expected_relation: Relation,
    *,
    category: str,
    variant: str | None = None,
    source: str = "known",
) -> dict[str, Any]:
    """Compara um preparo ao contrato sem classificar erros como sobrevivência."""
    started = time.perf_counter()
    record: dict[str, Any] = {
        "case_id": case_id,
        "encoder": encoder.value,
        "category": category,
        "variant": variant,
        "source": source,
        "input": [_record_number(value) for value in values],
        "expected_relation": expected_relation.value,
        "observed_relation": None,
        "status": ExecutionStatus.ORACLE_ERROR.value,
        "qualified": False,
        "error_type": None,
        "error_message": None,
    }
    try:
        expected = validate_state(ORACLES[encoder](values))
        record["expected_state"] = _complex_values(expected)
        record["status"] = ExecutionStatus.EXECUTION_ERROR.value
        circuit = build_circuit()
        if not isinstance(circuit, QuantumCircuit):
            raise TypeError("The encoder did not return a QuantumCircuit.")
        record["circuit"] = {
            "num_qubits": circuit.num_qubits,
            "depth_before_transpilation": circuit.depth(),
            "operations_before_transpilation": dict(circuit.count_ops()),
            "global_phase": _record_number(circuit.global_phase),
            "instructions": [
                {
                    "operation": instruction.operation.name,
                    "qubits": [circuit.find_bit(qubit).index for qubit in instruction.qubits],
                    "parameters": [_record_number(p) for p in instruction.operation.params],
                }
                for instruction in circuit.data
            ],
        }
        record["status"] = ExecutionStatus.INVALID_STATE.value
        actual = validate_state(logical_statevector(circuit))
        record["actual_state"] = _complex_values(actual)
        error = phase_aligned_error(expected, actual)
        overlap = fidelity(expected, actual)
        observed = Relation.EQUIVALENT if error <= COMPARISON_ATOL else Relation.DIFFERENT
        record.update(
            {
                "status": ExecutionStatus.SUCCESS.value,
                "observed_relation": observed.value,
                "qualified": observed is expected_relation,
                "phase_aligned_error": error,
                "state_fidelity": overlap,
                "probability_errors": {
                    basis.value: float(
                        np.max(
                            np.abs(probabilities(expected, basis) - probabilities(actual, basis))
                        )
                    )
                    for basis in MeasurementBasis
                },
            }
        )
    except Exception as error:
        record["error_type"] = type(error).__name__
        record["error_message"] = str(error)
    record["elapsed_seconds"] = time.perf_counter() - started
    return record


def run_qualification(
    seed: int = DEFAULT_SEED, cases_per_size: int = DEFAULT_CASES_PER_SIZE
) -> dict[str, Any]:
    """Qualifica originais antes dos mutantes e registra controles equivalentes."""
    cases = qualification_cases(seed, cases_per_size)
    manifest = environment_manifest()
    records = []
    for case in cases:
        records.append(
            qualify_case(
                case.id,
                case.encoder,
                case.values,
                partial(ENCODERS[case.encoder], case.values),
                Relation.EQUIVALENT,
                category="baseline",
                source=case.source.value,
            )
        )
    baseline_passed = all(record["qualified"] for record in records)
    if baseline_passed:
        for specification in MUTATION_CATALOG.values():
            for suffix, values, relation in (
                ("witness", specification.witness, Relation.DIFFERENT),
                ("unchanged", specification.unchanged_input, Relation.EQUIVALENT),
            ):
                if values is None:
                    continue
                records.append(
                    qualify_case(
                        f"{specification.id.value}-{suffix}",
                        specification.encoder,
                        values,
                        partial(build_mutant, specification.encoder, values, specification.id),
                        relation,
                        category=f"mutant_{suffix}",
                        variant=specification.id.value,
                        source="catalog",
                    )
                )
        for control in CONTROL_CATALOG.values():
            records.append(
                qualify_case(
                    control.id.value,
                    control.encoder,
                    control.witness,
                    partial(build_control, control.encoder, control.witness, control.id),
                    Relation.EQUIVALENT,
                    category="equivalent_control",
                    variant=control.id.value,
                    source="catalog",
                )
            )
    unchanged_sources = manifest["source_hashes"] == source_hashes()
    category_counts = Counter(record["category"] for record in records)
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "purpose": "ideal_state_preparation_qualification",
        "contract_version": CONTRACT_VERSION,
        "catalog_version": CATALOG_VERSION,
        "configuration": {
            "seed": seed,
            "generated_cases_per_size": cases_per_size,
            "state_norm_absolute_tolerance": STATE_ATOL,
            "phase_aligned_amplitude_absolute_tolerance": COMPARISON_ATOL,
            "probability_absolute_tolerance": COMPARISON_ATOL,
            "relative_tolerance": 0,
            "logical_order": "Qiskit native order |q(n-1) ... q0>; q0 is the least significant bit",
            "shots": None,
            "measurement_bases": [basis.value for basis in MeasurementBasis],
        },
        "environment": manifest,
        "summary": {
            "qualified": unchanged_sources and all(record["qualified"] for record in records),
            "baseline_qualified": baseline_passed,
            "mutants_evaluated": baseline_passed,
            "sources_unchanged_during_run": unchanged_sources,
            "total_cases": len(records),
            "qualified_cases": sum(record["qualified"] for record in records),
            "cases_by_category": dict(category_counts),
            "execution_status_counts": dict(Counter(record["status"] for record in records)),
        },
        "mutation_catalog": [asdict(specification) for specification in MUTATION_CATALOG.values()],
        "control_catalog": [asdict(control) for control in CONTROL_CATALOG.values()],
        "records": records,
    }


def save_report(report: dict[str, Any], output: Path) -> None:
    """Grava evidências sem sobrescrever diretórios e finaliza com um manifesto de hashes."""
    serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    output.mkdir(parents=True, exist_ok=False)
    json_path = output / "qualification.json"
    json_path.write_text(serialized, encoding="utf-8")
    columns = [
        "case_id",
        "encoder",
        "category",
        "variant",
        "input",
        "status",
        "expected_relation",
        "observed_relation",
        "qualified",
        "state_fidelity",
        "phase_aligned_error",
        "probability_error_Z",
        "probability_error_X",
        "probability_error_Y",
        "elapsed_seconds",
        "error_type",
        "error_message",
    ]
    csv_path = output / "qualification.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for record in report["records"]:
            row = {column: record.get(column) for column in columns}
            row["input"] = json.dumps(record["input"], allow_nan=False)
            for basis, error in record.get("probability_errors", {}).items():
                row[f"probability_error_{basis}"] = error
            writer.writerow(row)
    hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (json_path, csv_path)
    }
    completion = {"complete": True, "schema_version": REPORT_SCHEMA_VERSION, "files": hashes}
    (output / "manifest.json").write_text(
        json.dumps(completion, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def main(arguments: Sequence[str] | None = None) -> int:
    """Executa a qualificação local e retorna erro se uma evidência não for satisfeita."""
    parser = argparse.ArgumentParser(
        description="Qualifica encoders e mutantes em simulação ideal."
    )
    parser.add_argument(
        "--output", required=True, type=Path, help="Diretório novo para as evidências."
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Semente dos casos gerados.")
    parser.add_argument(
        "--cases-per-size",
        type=int,
        default=DEFAULT_CASES_PER_SIZE,
        help="Quantidade de casos gerados por tamanho, entre 0 e 64.",
    )
    options = parser.parse_args(arguments)
    if options.output.exists():
        parser.error("O diretório de saída já existe. Escolha outro para preservar as evidências.")
    try:
        report = run_qualification(options.seed, options.cases_per_size)
        save_report(report, options.output)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    summary = report["summary"]
    print(f"Casos qualificados: {summary['qualified_cases']}/{summary['total_cases']}.")
    print(f"Evidências: {options.output}")
    if not summary["qualified"]:
        print("A qualificação falhou. Consulte os estados e erros registrados.")
        return 1
    print("Qualificação ideal concluída. Este resultado não é uma comparação de estratégias.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
