"""Validação e síntese descritiva das evidências materializadas da campanha.

A unidade de detecção é o mutante por estrato/suíte/semente. Repetir detecções
em casos não aumenta o numerador. Timeouts permanecem no denominador elegível.
Este módulo não realiza testes de hipótese nem trata S1 como amostra aleatória.
"""

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from qml_encoding.campaign import (
    PLAN_VERSION,
    SCHEMA_VERSION,
    CampaignConfig,
    CampaignInfrastructureError,
    materialize_plans,
)
from qml_encoding.mutations import ALL_MUTATION_CATALOG, CONTROL_CATALOG
from qml_encoding.suites.s2_generated import GENERATOR_VERSION

_ARTIFACTS = ("config.json", "qualification.json", "plans.jsonl", "trials.jsonl", "cases.jsonl")
_DETECTIONS = {"semantic", "exception", "invalid_output"}
_STATUSES = _DETECTIONS | {"passed", "not_applicable", "timeout"}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CampaignInfrastructureError(message)


def _read_json(path: Path) -> Any:
    def reject_constant(value: str) -> Any:
        raise CampaignInfrastructureError(f"Nonfinite JSON value in {path.name}: {value}")

    return json.loads(path.read_text(), parse_constant=reject_constant)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    result = []
    for line in path.read_text().splitlines():
        _require(bool(line.strip()), f"Blank row in {path.name}")
        row = json.loads(line)
        _require(isinstance(row, dict), f"Nonobject row in {path.name}")
        result.append(row)
    return result


def _canonical(value: Any) -> Any:
    return json.loads(json.dumps(value, allow_nan=False))


def _summary_stats(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {
            "n": 0,
            "median": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "min": None,
            "max": None,
            "std": None,
        }
    array = np.asarray(values, dtype=float)
    q1, median, q3 = np.percentile(array, [25, 50, 75], method="linear")
    return {
        "n": len(values),
        "median": float(median),
        "q1": float(q1),
        "q3": float(q3),
        "iqr": float(q3 - q1),
        "min": float(array.min()),
        "max": float(array.max()),
        "std": float(array.std(ddof=0)),
    }


def _sample_score_std(values: list[float]) -> float:
    """Dispersão amostral entre sementes, distinta da descrição com ddof=0."""
    if len(values) < 2:
        raise ValueError("Sample standard deviation requires at least two seeds")
    return float(np.asarray(values, dtype=float).std(ddof=1))


def _load_and_validate(
    output: Path,
) -> tuple[
    CampaignConfig,
    dict[str, Any],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    manifest = _read_json(output / "manifest.json")
    _require(manifest.get("status") == "complete", "Manifest is not complete")
    _require(manifest.get("schema_version") == SCHEMA_VERSION, "Unsupported schema version")
    _require(manifest.get("plan_version") == PLAN_VERSION, "Unsupported plan version")
    _require(
        manifest.get("generator_version") == GENERATOR_VERSION, "Unsupported generator version"
    )
    hashes = manifest.get("artifact_hashes", {})
    for name in _ARTIFACTS:
        digest = hashlib.sha256((output / name).read_bytes()).hexdigest()
        _require(hashes.get(name) == digest, f"Artifact hash mismatch: {name}")
    _require(manifest.get("config_sha256") == hashes["config.json"], "Config hash mismatch")
    config = CampaignConfig.from_dict(_read_json(output / "config.json"))
    _require(manifest.get("phase") == config.phase, "Manifest phase differs from config")
    qualification = _read_json(output / "qualification.json")
    expected_qualification = {
        (spec.encoder.value, size, mutation.value)
        for mutation, spec in ALL_MUTATION_CATALOG.items()
        for size in config.resolved_grid.get(spec.encoder, ())
    }
    qualifications = {}
    key: tuple[Any, ...]
    for record in qualification:
        key = record["encoder"], record["dimension"], record["mutation_id"]
        _require(key not in qualifications, "Duplicate qualification record")
        _require(
            record["status"] in {"eligible", "equivalent", "duplicate", "unresolved"},
            "Invalid qualification status",
        )
        _require(bool(record.get("justification")), "Qualification has no justification")
        qualifications[key] = record
    _require(set(qualifications) == expected_qualification, "Incomplete qualification coverage")
    for (encoder, dimension, mutation_id), record in qualifications.items():
        if record["status"] == "eligible":
            _require(
                isinstance(record.get("witness"), list) and len(record["witness"]) == dimension,
                "Eligible mutant lacks a witness in its stratum",
            )
        if record["status"] in {"equivalent", "duplicate"}:
            _require(
                record.get("detection_mode") == "proof", "Exclusion lacks an equivalence proof"
            )
        if record["status"] == "duplicate":
            canonical = record.get("equivalent_to_mutant")
            target = qualifications.get((encoder, dimension, canonical), {})
            _require(
                canonical != mutation_id and target.get("status") == "eligible",
                "Duplicate lacks a distinct eligible canonical mutant",
            )

    plans = _read_jsonl(output / "plans.jsonl")
    indexed_plans = {}
    for record in plans:
        key = record["seed"], record["encoder"], record["dimension"], record["suite"]
        _require(key not in indexed_plans, "Duplicate plan")
        indexed_plans[key] = record["cases"]
    rebuilt_plans = {
        (seed, encoder.value, size, suite): _canonical([asdict(case) for case in cases])
        for seed in config.seeds
        for (encoder, size, suite), cases in materialize_plans(config, seed).items()
    }
    _require(indexed_plans == rebuilt_plans, "Materialized plans differ from config or generator")

    expected_trials = {}
    for seed in config.seeds:
        for encoder, dimensions in config.resolved_grid.items():
            for dimension in dimensions:
                variants = {"reference": "reference"}
                variants.update(
                    {
                        control.value: "equivalent_control"
                        for control, spec in CONTROL_CATALOG.items()
                        if spec.encoder is encoder
                    }
                )
                variants.update(
                    {
                        mutation_id: "mutant"
                        for (kind, size, mutation_id), record in qualifications.items()
                        if kind == encoder.value
                        and size == dimension
                        and record["status"] == "eligible"
                    }
                )
                for suite in ("S1", "S2", "S3"):
                    for variant_id, kind in variants.items():
                        trial_id = f"{seed}/{encoder.value}/{dimension}/{suite}/{variant_id}"
                        expected_trials[trial_id] = (
                            seed,
                            encoder.value,
                            dimension,
                            suite,
                            variant_id,
                            kind,
                        )
    trials = _read_jsonl(output / "trials.jsonl")
    indexed_trials = {}
    for trial in trials:
        trial_id = trial["trial_id"]
        _require(trial_id not in indexed_trials, "Duplicate trial")
        indexed_trials[trial_id] = trial
        actual = tuple(
            trial[key] for key in ("seed", "encoder", "dimension", "suite", "variant_id", "kind")
        )
        _require(expected_trials.get(trial_id) == actual, f"Unexpected trial: {trial_id}")
    _require(set(indexed_trials) == set(expected_trials), "Incomplete trial coverage")
    _require(
        manifest.get("expected_trials") == len(expected_trials), "Expected trial count differs"
    )
    events = _read_jsonl(output / "cases.jsonl")
    grouped_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        _require(event["trial_id"] in indexed_trials, "Case refers to unknown trial")
        grouped_events[event["trial_id"]].append(event)
    for trial_id, trial in indexed_trials.items():
        key = trial["seed"], trial["encoder"], trial["dimension"], trial["suite"]
        _validate_trial(trial, grouped_events[trial_id], indexed_plans[key], config)
    return config, manifest, qualification, trials, events, plans


def _validate_trial(
    trial: dict[str, Any],
    events: list[dict[str, Any]],
    plan: list[dict[str, Any]],
    config: CampaignConfig,
) -> None:
    trial_id = trial["trial_id"]
    _require(len(events) <= len(plan), f"Too many cases: {trial_id}")
    calls = []
    detection_modes = set()
    first_detection = None
    for index, event in enumerate(events):
        planned = plan[index]
        for event_key, plan_key in (
            ("case_id", "id"),
            ("relation", "relation"),
            ("class_label", "class_label"),
            ("origin", "origin"),
            ("values", "values"),
            ("follow_up", "follow_up"),
            ("parameters", "parameters"),
        ):
            _require(event[event_key] == planned[plan_key], f"Case differs from plan: {trial_id}")
        status = event["status"]
        _require(status in _STATUSES, f"Unknown case status: {trial_id}")
        attempts = event["calls"]
        expected_values = [planned["values"]]
        if planned["relation"] is not None:
            expected_values = (
                [] if planned["follow_up"] is None else [planned["values"], planned["follow_up"]]
            )
        _require(len(attempts) <= len(expected_values), f"Excess case calls: {trial_id}")
        for attempt, expected in zip(attempts, expected_values, strict=False):
            _require(attempt["values"] == expected, f"Call input differs from plan: {trial_id}")
            _require(
                attempt["status"] in {"returned", "exception", "interrupted"},
                f"Unknown call status: {trial_id}",
            )
            calls.append(attempt)
            _require(attempt["index"] == len(calls), f"Noncontiguous call index: {trial_id}")
        _require(
            all(call["status"] == "returned" for call in attempts[:-1]),
            f"Execution continued after exception or interruption: {trial_id}",
        )
        _require(
            not attempts or attempts[-1]["status"] != "interrupted" or status == "timeout",
            f"Interrupted call lacks timeout event: {trial_id}",
        )
        if status in {"passed", "semantic"}:
            _require(
                bool(expected_values)
                and len(attempts) == len(expected_values)
                and all(call["status"] == "returned" for call in attempts),
                f"Completed case has incomplete calls: {trial_id}",
            )
            score = event["fidelity"]
            _require(
                isinstance(score, (int, float)) and math.isfinite(score) and 0 <= score <= 1,
                f"Invalid fidelity: {trial_id}",
            )
            _require(
                (status == "passed") == (score >= 1 - config.tolerance),
                f"Fidelity/status mismatch: {trial_id}",
            )
            norms = event["norms"]
            _require(
                len(norms) == len(expected_values)
                and all(isinstance(norm, (int, float)) and math.isfinite(norm) for norm in norms),
                f"Missing or invalid norms: {trial_id}",
            )
        elif status == "not_applicable":
            _require(not expected_values and not attempts, f"Invalid nonapplicability: {trial_id}")
        elif status == "exception":
            _require(
                bool(attempts) and attempts[-1]["status"] == "exception",
                f"Exception lacks call evidence: {trial_id}",
            )
        elif status == "invalid_output":
            _require(
                bool(attempts) and attempts[-1]["status"] == "returned",
                f"Invalid output lacks return evidence: {trial_id}",
            )
        elif status == "timeout":
            _require(
                trial["timed_out"] and index == len(events) - 1,
                f"Timeout inconsistent with trial: {trial_id}",
            )
        if status in _DETECTIONS:
            detection_modes.add(status)
            if first_detection is None:
                first_detection = len(calls)
    _require(len(calls) <= config.budget, f"Call budget exceeded: {trial_id}")
    call_counts = Counter(call["status"] for call in calls)
    for key, count in (
        ("calls_started", len(calls)),
        ("calls_returned", call_counts["returned"]),
        ("calls_exception", call_counts["exception"]),
        ("calls_interrupted", call_counts["interrupted"]),
        (
            "pairs_completed",
            sum(
                event["relation"] is not None and event["status"] in {"passed", "semantic"}
                for event in events
            ),
        ),
        ("not_applicable", sum(event["status"] == "not_applicable" for event in events)),
    ):
        _require(trial[key] == count, f"Trial/event count mismatch ({key}): {trial_id}")
    _require(
        trial["detected"] == bool(detection_modes)
        and trial["detection_modes"] == sorted(detection_modes)
        and trial["first_detection_call"] == first_detection,
        f"Trial/event detection mismatch: {trial_id}",
    )
    _require(
        trial["complete"] == (not trial["timed_out"])
        and trial["inconclusive"] == (trial["timed_out"] and not detection_modes),
        f"Trial completion mismatch: {trial_id}",
    )
    _require(
        not call_counts["interrupted"] or trial["timed_out"],
        f"Interrupted call without timeout: {trial_id}",
    )
    _require(
        math.isfinite(trial["elapsed_seconds"]) and trial["elapsed_seconds"] >= 0,
        f"Invalid elapsed time: {trial_id}",
    )
    if trial["complete"]:
        exhausted = len(events) == len(plan)
        _require(
            trial["plan_exhausted"] == exhausted and trial["budget_stopped"] == (not exhausted),
            f"Invalid stopping reason: {trial_id}",
        )
        if not exhausted:
            following = plan[len(events)]
            next_cost = (
                1
                if following["relation"] is None
                else (2 if following["follow_up"] is not None else 0)
            )
            _require(
                len(calls) + next_cost > config.budget,
                f"Trial stopped before exhausting budget: {trial_id}",
            )


def _cell_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    first = rows[0]
    detected = {row["variant_id"] for row in rows if row["detected"]}
    eligible = {row["variant_id"] for row in rows}
    return {
        **{key: first[key] for key in ("encoder", "dimension", "suite", "seed")},
        "eligible": len(eligible),
        "detected": len(detected),
        "mutation_score": len(detected) / len(eligible) if eligible else None,
        "timeouts": sum(row["timed_out"] for row in rows),
        "inconclusive": sum(row["inconclusive"] for row in rows),
        "complete_trials": sum(row["complete"] for row in rows),
        "calls_started": sum(row["calls_started"] for row in rows),
        "elapsed_seconds": sum(row["elapsed_seconds"] for row in rows),
        "complete_elapsed_seconds": sum(row["elapsed_seconds"] for row in rows if row["complete"]),
        "first_detection_call": _summary_stats(
            [float(row["first_detection_call"]) for row in rows if row["detected"]]
        ),
        "not_detected": sorted(eligible - detected),
        "survivors": sorted(
            row["variant_id"] for row in rows if row["complete"] and not row["detected"]
        ),
        "inconclusive_ids": sorted(row["variant_id"] for row in rows if row["inconclusive"]),
    }


def _build_summary(
    config: CampaignConfig,
    manifest: dict[str, Any],
    qualification: list[dict[str, Any]],
    trials: list[dict[str, Any]],
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    mutants = [trial for trial in trials if trial["kind"] == "mutant"]
    controls = [trial for trial in trials if trial["kind"] != "mutant"]
    cells: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for trial in mutants:
        cells[tuple(trial[key] for key in ("encoder", "dimension", "suite", "seed"))].append(trial)
    scores = [_cell_summary(rows) for _, rows in sorted(cells.items())]
    strata: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for score in scores:
        strata[tuple(score[key] for key in ("encoder", "dimension", "suite"))].append(score)
    statistics = []
    for (encoder, dimension, suite), rows in sorted(strata.items()):
        statistics.append(
            {
                "encoder": encoder,
                "dimension": dimension,
                "suite": suite,
                "efficacy_fixed": suite == "S1",
                "mutation_score": _summary_stats([row["mutation_score"] for row in rows]),
                "elapsed_seconds": _summary_stats([row["elapsed_seconds"] for row in rows]),
                "complete_elapsed_seconds": _summary_stats(
                    [
                        trial["elapsed_seconds"]
                        for trial in mutants
                        if trial["encoder"] == encoder
                        and trial["dimension"] == dimension
                        and trial["suite"] == suite
                        and trial["complete"]
                    ]
                ),
                "timeouts": sum(row["timeouts"] for row in rows),
                "inconclusive": sum(row["inconclusive"] for row in rows),
            }
        )
    s1_patterns: dict[tuple[Any, ...], set[bool]] = defaultdict(set)
    for trial in mutants:
        if trial["suite"] == "S1" and trial["complete"]:
            s1_patterns[trial["encoder"], trial["dimension"], trial["variant_id"]].add(
                trial["detected"]
            )
    _require(
        all(len(pattern) == 1 for pattern in s1_patterns.values()),
        "S1 fixed efficacy changed between complete repetitions",
    )
    paired = []
    score_map = {
        (row["encoder"], row["dimension"], row["suite"], row["seed"]): row for row in scores
    }
    for key, s2 in sorted(score_map.items()):
        encoder, dimension, suite, seed = key
        if suite == "S2":
            s3 = score_map[encoder, dimension, "S3", seed]
            _require(s2["eligible"] == s3["eligible"], "Paired denominators differ")
            paired.append(
                {
                    "encoder": encoder,
                    "dimension": dimension,
                    "seed": seed,
                    "eligible": s2["eligible"],
                    "s2_score": s2["mutation_score"],
                    "s3_score": s3["mutation_score"],
                    "s2_minus_s3": s2["mutation_score"] - s3["mutation_score"],
                    "incomplete": bool(s2["timeouts"] or s3["timeouts"]),
                }
            )
    paired_groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in paired:
        paired_groups[row["encoder"], row["dimension"]].append(row)
    paired_statistics = [
        {
            "encoder": key[0],
            "dimension": key[1],
            "s2_minus_s3": _summary_stats([row["s2_minus_s3"] for row in rows]),
            "incomplete_pairs": sum(row["incomplete"] for row in rows),
        }
        for key, rows in sorted(paired_groups.items())
    ]
    coverage: dict[tuple[Any, ...], dict[str, Any]] = {}
    trial_map = {trial["trial_id"]: trial for trial in trials}
    for event in events:
        trial = trial_map[event["trial_id"]]
        key = trial["encoder"], trial["dimension"], trial["suite"], trial["seed"]
        item = coverage.setdefault(
            key,
            {
                "classes": set(),
                "relations": set(),
                "features": set(),
                "swap_indices": set(),
                "scale_factors": set(),
                "permutations": set(),
                "origins": set(),
                "case_ids": set(),
                "not_applicable": set(),
            },
        )
        if not event["calls"]:
            if event["status"] == "not_applicable":
                item["not_applicable"].add(event["case_id"])
            continue
        item["classes"].add(event["class_label"])
        item["origins"].add(event["origin"])
        item["case_ids"].add(event["case_id"])
        if event["relation"] is not None:
            item["relations"].add(event["relation"])
            parameters = event["parameters"]
            item["features"].add(parameters["feature_index"])
            if parameters["swap_index"] is not None:
                item["swap_indices"].add(parameters["swap_index"])
            item["scale_factors"].add(parameters["scale_factor"])
            item["permutations"].add(tuple(parameters["permutation"]))
    coverage_rows = [
        {
            "encoder": key[0],
            "dimension": key[1],
            "suite": key[2],
            "seed": key[3],
            **{name: sorted(values) for name, values in item.items()},
        }
        for key, item in sorted(coverage.items())
    ]
    control_ids = {trial["trial_id"] for trial in controls}
    control_events = [event for event in events if event["trial_id"] in control_ids]
    complete_elapsed = [trial["elapsed_seconds"] for trial in trials if trial["complete"]]
    control_cells: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for trial in controls:
        control_cells[
            tuple(trial[key] for key in ("encoder", "dimension", "suite", "seed", "kind"))
        ].append(trial)
    control_statistics = [
        {
            "encoder": key[0],
            "dimension": key[1],
            "suite": key[2],
            "seed": key[3],
            "kind": key[4],
            "trials": len(rows),
            "false_positives": sum(row["detected"] for row in rows),
            "false_positive_rate": sum(row["detected"] for row in rows) / len(rows),
            "incomplete": sum(not row["complete"] for row in rows),
        }
        for key, rows in sorted(control_cells.items())
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "phase": config.phase,
        "validation": "complete_artifacts_and_accounting_verified",
        "config": _canonical(asdict(config)),
        "trial_count": len(trials),
        "scores": scores,
        "statistics": statistics,
        "paired_s2_s3": paired,
        "paired_statistics": paired_statistics,
        "coverage": coverage_rows,
        "control_statistics": control_statistics,
        "s1_incomplete": any(row["suite"] == "S1" and row["timed_out"] for row in mutants),
        "qualification": {
            "counts": dict(Counter(row["status"] for row in qualification)),
            "excluded": [row for row in qualification if row["status"] != "eligible"],
            "registry": qualification,
        },
        "controls": {
            "trials": len(controls),
            "false_positives": sum(row["detected"] for row in controls),
            "incomplete": sum(not row["complete"] for row in controls),
            "passed": all(not row["detected"] and row["complete"] for row in controls),
        },
        "timing": {
            "scope": manifest["timing_scope"],
            "total_trial_seconds": sum(row["elapsed_seconds"] for row in trials),
            "complete_trial_seconds": _summary_stats(complete_elapsed),
            "timeout_trial_seconds": sum(
                row["elapsed_seconds"] for row in trials if row["timed_out"]
            ),
            "timeouts": sum(row["timed_out"] for row in trials),
        },
        "calibration": {
            "max_control_infidelity": max(
                (1 - row["fidelity"] for row in control_events if row["fidelity"] is not None),
                default=0.0,
            ),
            "max_control_norm_error": max(
                (
                    abs(norm - 1)
                    for row in control_events
                    for norm in row["norms"]
                    if norm is not None
                ),
                default=0.0,
            ),
            "max_complete_elapsed_seconds": max(complete_elapsed, default=0.0),
            "score_seed_count": len(config.seeds),
            "incomplete_trials": sum(not row["complete"] for row in trials),
            "max_score_std": max(
                (
                    _sample_score_std([row["mutation_score"] for row in rows])
                    for (_, _, suite), rows in strata.items()
                    if suite in {"S2", "S3"} and len(rows) >= 2
                ),
                default=None,
            ),
        },
    }


def _write_reports(output: Path, summary: dict[str, Any], trials: list[dict[str, Any]]) -> None:
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    fields = [
        "encoder",
        "dimension",
        "suite",
        "seed",
        "variant_id",
        "kind",
        "category",
        "detected",
        "detection_modes",
        "complete",
        "timed_out",
        "inconclusive",
        "calls_started",
        "calls_returned",
        "calls_exception",
        "calls_interrupted",
        "first_detection_call",
        "pairs_completed",
        "elapsed_seconds",
    ]
    with (output / "detection_matrix.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for trial in sorted(trials, key=lambda row: row["trial_id"]):
            row = {field: trial[field] for field in fields if field != "category"}
            row["category"] = next(
                (
                    item["category"]
                    for item in summary["qualification"]["registry"]
                    if item["mutation_id"] == trial["variant_id"]
                    and item["dimension"] == trial["dimension"]
                ),
                trial["kind"],
            )
            row["detection_modes"] = ";".join(row["detection_modes"])
            writer.writerow(row)
    lines = [
        "# Relatório descritivo da campanha",
        "",
        f"Fase: {summary['phase']}. Tentativas validadas: {summary['trial_count']}.",
        "",
        "Cada score conta mutantes distintos elegíveis no estrato. Controles são separados; "
        "timeouts permanecem no denominador, e sem detecção são inconclusivos. "
        "S1 tem eficácia fixa: repetições medem tempo. Não foram calculados valores-p.",
        "",
        f"Controles: {summary['controls']['false_positives']} falsos positivos; "
        f"{summary['controls']['incomplete']} incompletos. "
        f"Timeouts totais: {summary['timing']['timeouts']}.",
        "",
        "| Encoder | Dimensão | Suíte | Mediana score | IQR | Mín–máx | Timeouts |",
        "|---|---:|---|---:|---:|---|---:|",
    ]
    for row in summary["statistics"]:
        score = row["mutation_score"]
        lines.append(
            f"| {row['encoder']} | {row['dimension']} | {row['suite']} | "
            f"{score['median']:.4f} | {score['iqr']:.4f} | "
            f"{score['min']:.4f}–{score['max']:.4f} | {row['timeouts']} |"
        )
    lines.extend(
        [
            "",
            "Tempos incluem encoders, observação, julgamento e registro em memória; "
            "excluem geração, qualificação, gravação em disco e inicialização do contêiner.",
            "Tempos completos, diferenças pareadas S2−S3, cobertura efetivamente executada "
            "e sobreviventes por estrato/semente estão em summary.json. "
            "A matriz preserva cada tentativa e seu tipo em detection_matrix.csv.",
            "",
        ]
    )
    (output / "report.md").write_text("\n".join(lines))


def summarize_directory(output: Path) -> dict[str, Any]:
    """Valida evidências, calcula estatísticas e grava os três relatórios determinísticos."""
    try:
        config, manifest, qualification, trials, events, _ = _load_and_validate(output)
        summary = _build_summary(config, manifest, qualification, trials, events)
        summary["manifest_sha256"] = hashlib.sha256(
            (output / "manifest.json").read_bytes()
        ).hexdigest()
        _write_reports(output, summary, trials)
        return summary
    except (KeyError, TypeError, ValueError, OSError) as error:
        raise CampaignInfrastructureError(f"Invalid campaign evidence: {error}") from error
