"""Campanha pareada, com planos materializados e contabilidade por chamada.

O catálogo é qualificado antes da coleta. Os planos independem do mutante; um
controle incorreto interrompe a campanha. Dados incompletos nunca viram score.
"""

import argparse
import hashlib
import json
import math
import signal
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from functools import partial
from itertools import zip_longest
from pathlib import Path
from typing import Any

from qml_encoding.encoders import amplitude_encode, angle_encode, basis_encode
from qml_encoding.mutation_qualification import qualify_mutants
from qml_encoding.mutations import (
    ALL_MUTATION_CATALOG,
    CONTROL_CATALOG,
    EncoderKind,
    build_control,
    build_mutant,
)
from qml_encoding.provenance import environment_manifest
from qml_encoding.suites.common import (
    EncoderExecutionError,
    InvalidOutputError,
    evaluate_case,
    validate_tolerance,
)
from qml_encoding.suites.s1_fixed import S1_CASES
from qml_encoding.suites.s2_generated import GENERATOR_VERSION, generate_s2_cases
from qml_encoding.suites.s3_metamorphic import (
    S3_RELATIONS,
    evaluate_relation,
    transform_relation,
)

SCHEMA_VERSION = "1.0"
PLAN_VERSION = "paired-interleaved-v1"
DEFAULT_GRID = {"basis": (1, 2, 3, 4), "angle": (1, 2, 3, 4), "amplitude": (2, 3, 4, 5, 8, 9, 16)}
_ENCODERS = {
    EncoderKind.BASIS: basis_encode,
    EncoderKind.ANGLE: angle_encode,
    EncoderKind.AMPLITUDE: amplitude_encode,
}


class CampaignInfrastructureError(RuntimeError):
    """A coleta não pode sustentar uma comparação válida."""


class CampaignTimeout(BaseException):
    """Não pode ser confundido com uma exceção levantada pelo encoder."""


@dataclass(frozen=True)
class CampaignConfig:
    phase: str
    seeds: tuple[int, ...]
    budget: int = 12
    samples_per_size: int = 12
    timeout_seconds: float = 10.0
    tolerance: float = 1e-10
    grid: Mapping[str, tuple[int, ...]] | None = None
    pilot_seeds: tuple[int, ...] = ()
    pilot_manifest_sha256: str | None = None

    def __post_init__(self) -> None:
        if self.phase not in ("pilot", "final"):
            raise ValueError("phase must be pilot or final")
        if (
            not self.seeds
            or len(set(self.seeds)) != len(self.seeds)
            or any(
                isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
                for seed in self.seeds
            )
        ):
            raise ValueError("seeds must be distinct nonnegative integers")
        for value in (self.budget, self.samples_per_size):
            if isinstance(value, bool) or not isinstance(value, int) or value < 2:
                raise ValueError("budget and samples_per_size must be integers >= 2")
        if self.samples_per_size < self.budget:
            raise ValueError("S2 must have at least budget candidate inputs per stratum")
        if (
            isinstance(self.timeout_seconds, bool)
            or not math.isfinite(self.timeout_seconds)
            or self.timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be positive and finite")
        validate_tolerance(self.tolerance)
        if self.tolerance == 0:
            raise ValueError("Campaign qualification requires a positive tolerance")
        for encoder, sizes in self.resolved_grid.items():
            if (
                not sizes
                or len(set(sizes)) != len(sizes)
                or any(
                    isinstance(size, bool)
                    or not isinstance(size, int)
                    or size not in DEFAULT_GRID[encoder.value]
                    for size in sizes
                )
            ):
                raise ValueError("grid must be a nonempty subset of the principal grade")
        if not self.resolved_grid:
            raise ValueError("grid must be nonempty")
        if self.phase == "final" and (
            not self.pilot_seeds
            or set(self.pilot_seeds) & set(self.seeds)
            or not self.pilot_manifest_sha256
            or len(self.pilot_manifest_sha256) != 64
            or any(char not in "0123456789abcdef" for char in self.pilot_manifest_sha256)
        ):
            raise ValueError("final requires a pilot manifest and disjoint pilot/final seeds")

    @property
    def resolved_grid(self) -> dict[EncoderKind, tuple[int, ...]]:
        return {
            EncoderKind(key): tuple(values)
            for key, values in (DEFAULT_GRID if self.grid is None else self.grid).items()
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "CampaignConfig":
        value = dict(value)
        value["seeds"] = tuple(value["seeds"])
        value["pilot_seeds"] = tuple(value.get("pilot_seeds", ()))
        return cls(**value)


@dataclass(frozen=True)
class PlannedCase:
    id: str
    encoder: EncoderKind
    values: tuple[float, ...]
    class_label: str
    origin: str
    relation: str | None = None
    parameters: dict[str, Any] | None = None
    follow_up: tuple[float, ...] | None = None
    reason: str = ""

    @property
    def cost(self) -> int:
        return 1 if self.relation is None else (2 if self.follow_up is not None else 0)


@dataclass(frozen=True)
class Variant:
    id: str
    encoder: EncoderKind
    kind: str
    encode: Callable[..., object]


def materialize_plans(
    config: CampaignConfig, seed: int
) -> dict[tuple[EncoderKind, int, str], tuple[PlannedCase, ...]]:
    """S3 alterna origens e relações; usa exatamente os valores materializados de S2."""
    generated = generate_s2_cases(seed=seed, samples_per_size=config.samples_per_size)
    plans = {}
    for encoder, sizes in config.resolved_grid.items():
        relations = [relation for kind, relation in S3_RELATIONS if kind is encoder]
        for size in sizes:
            fixed = [
                PlannedCase(c.id, encoder, c.values, c.class_label, "S1")
                for c in S1_CASES
                if c.encoder is encoder and len(c.values) == size
            ]
            random = [
                PlannedCase(c.id, encoder, c.values, c.class_label, "S2")
                for c in generated
                if c.encoder is encoder and len(c.values) == size
            ]
            if not fixed:
                raise CampaignInfrastructureError("S1 has no cases in a campaign stratum")
            sources = [
                case for pair in zip_longest(fixed, random) for case in pair if case is not None
            ]
            metamorphic = []
            # Uma relação por origem em cada volta; não esgota B na primeira relação.
            for round_index in range(2):
                for index, case in enumerate(sources):
                    relation = relations[(seed % 2 + index // 2 + index % 2 + round_index) % 2]
                    feature = (seed // 2 + index // 2) % size
                    other = (
                        (feature + 1 + (seed // (2 * size) + index // (2 * size)) % (size - 1))
                        % size
                        if size > 1
                        else None
                    )
                    permutation = list(range(size))
                    if other is not None:
                        permutation[feature], permutation[other] = other, feature
                    parameters: dict[str, Any] = {
                        "feature_index": feature,
                        "swap_index": other,
                        "scale_factor": 0.5 if (seed // 2 + index // 4) % 2 else 2.0,
                        "permutation": tuple(permutation),
                    }
                    follow_up, reason = transform_relation(relation, case.values, **parameters)
                    metamorphic.append(
                        PlannedCase(
                            f"{relation}::{case.id}",
                            encoder,
                            case.values,
                            case.class_label,
                            case.origin,
                            relation,
                            parameters,
                            follow_up,
                            reason,
                        )
                    )
            plans[encoder, size, "S1"] = tuple(fixed)
            plans[encoder, size, "S2"] = tuple(random)
            plans[encoder, size, "S3"] = tuple(metamorphic)
    return plans


@contextmanager
def trial_deadline(seconds: float) -> Iterator[None]:
    """Prazo POSIX por tentativa; interrupção Python pode atrasar em código nativo."""
    if threading.current_thread() is not threading.main_thread() or not hasattr(
        signal, "setitimer"
    ):
        raise CampaignInfrastructureError("Trial deadlines require a POSIX main thread")
    if signal.getitimer(signal.ITIMER_REAL)[0] != 0:
        raise CampaignInfrastructureError("An external timer is already active")

    def expire(signum: int, frame: Any) -> None:
        raise CampaignTimeout()

    previous = signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def run_trial(
    plan: Sequence[PlannedCase],
    variant: Variant,
    *,
    suite: str,
    dimension: int,
    seed: int,
    config: CampaignConfig,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Continua após detectar: custo total e primeira detecção são dados diferentes."""
    events: list[dict[str, Any]] = []
    calls = 0
    first_detection = None
    modes: set[str] = set()
    timed_out = False
    budget_stopped = False
    active: dict[str, Any] | None = None
    trial_id = f"{seed}/{variant.encoder.value}/{dimension}/{suite}/{variant.id}"

    def counted_encode(values: tuple[float, ...]) -> object:
        nonlocal calls
        if calls >= config.budget:
            raise CampaignInfrastructureError("Call budget exceeded")
        calls += 1
        assert active is not None
        attempt = {"index": calls, "values": list(values), "status": "started"}
        active["calls"].append(attempt)
        try:
            result = variant.encode(values)
        except CampaignTimeout:
            attempt["status"] = "interrupted"
            raise
        except Exception:
            attempt["status"] = "exception"
            raise
        attempt["status"] = "returned"
        return result

    started = time.perf_counter()
    try:
        with trial_deadline(config.timeout_seconds):
            for case in plan:
                if calls + case.cost > config.budget:
                    budget_stopped = True
                    break
                active = {
                    "trial_id": trial_id,
                    "case_id": case.id,
                    "relation": case.relation,
                    "class_label": case.class_label,
                    "origin": case.origin,
                    "values": list(case.values),
                    "follow_up": case.follow_up,
                    "parameters": case.parameters,
                    "calls": [],
                    "fidelity": None,
                    "norms": [],
                    "status": "started",
                    "reason": case.reason,
                }
                events.append(active)
                if case.cost == 0:
                    active["status"] = "not_applicable"
                    continue
                try:
                    if case.relation is None:
                        result = evaluate_case(
                            case.id,
                            case.encoder,
                            case.values,
                            tolerance=config.tolerance,
                            encode_fn=counted_encode,
                        )
                        active["norms"] = [result.norm]
                    else:
                        relation_result = evaluate_relation(
                            case.id,
                            case.encoder,
                            case.relation,
                            case.values,
                            tolerance=config.tolerance,
                            encode_fn=counted_encode,
                            **(case.parameters or {}),
                        )
                        if relation_result.follow_up_values != case.follow_up:
                            raise CampaignInfrastructureError("Materialized follow-up changed")
                        result = relation_result  # type: ignore[assignment]
                        active["norms"] = [
                            relation_result.source_norm,
                            relation_result.follow_up_norm,
                        ]
                    active["fidelity"] = result.fidelity
                    active["status"] = "passed" if result.passed else "semantic"
                except EncoderExecutionError as error:
                    active.update(
                        status="exception", exception_type=error.original_type, error=str(error)
                    )
                except InvalidOutputError as error:
                    active.update(
                        status="invalid_output",
                        exception_type=error.original_type,
                        error=str(error),
                    )
                if active["status"] in ("semantic", "exception", "invalid_output"):
                    modes.add(active["status"])
                    if first_detection is None:
                        first_detection = calls
    except CampaignTimeout:
        timed_out = True
        if active is not None and active["status"] == "started":
            active["status"] = "timeout"
    except Exception as error:
        raise CampaignInfrastructureError(
            f"Infrastructure failure in {trial_id}: {error}"
        ) from error
    elapsed = time.perf_counter() - started
    attempts = [call for event in events for call in event["calls"]]
    record = {
        "trial_id": trial_id,
        "seed": seed,
        "encoder": variant.encoder.value,
        "dimension": dimension,
        "suite": suite,
        "variant_id": variant.id,
        "kind": variant.kind,
        "detected": bool(modes),
        "detection_modes": sorted(modes),
        "first_detection_call": first_detection,
        "calls_started": calls,
        "calls_returned": sum(call["status"] == "returned" for call in attempts),
        "calls_exception": sum(call["status"] == "exception" for call in attempts),
        "calls_interrupted": sum(call["status"] == "interrupted" for call in attempts),
        "pairs_completed": sum(
            event["relation"] is not None and event["status"] in ("passed", "semantic")
            for event in events
        ),
        "not_applicable": sum(event["status"] == "not_applicable" for event in events),
        "timed_out": timed_out,
        "inconclusive": timed_out and not modes,
        "complete": not timed_out,
        "budget_stopped": budget_stopped,
        "plan_exhausted": not timed_out and not budget_stopped,
        "elapsed_seconds": elapsed,
    }
    return record, events


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def _append_jsonl(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    with path.open("a") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_campaign(
    config: CampaignConfig, output: Path, *, pilot: Path | None = None
) -> dict[str, Any]:
    """Grava o resultado em pasta nova. A fase completa só é marcada após validar tudo."""
    from qml_encoding.campaign_report import summarize_directory

    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be new or empty")
    if config.phase == "final":
        from qml_encoding.campaign_calibration import calibration_decision

        if pilot is None or file_sha256(pilot / "manifest.json") != config.pilot_manifest_sha256:
            raise ValueError("Final collection requires the exact pilot referenced in its config")
        pilot_summary = summarize_directory(pilot)
        pilot_config = CampaignConfig.from_dict(json.loads((pilot / "config.json").read_text()))
        frozen, _ = calibration_decision(pilot_config, pilot_summary, config.pilot_manifest_sha256)
        if asdict(frozen) != asdict(config):
            raise ValueError("Final config does not match the declared calibration rule")
        previous_environment = json.loads((pilot / "manifest.json").read_text())["environment"]
        current_environment = environment_manifest()
        previous_hashes = previous_environment["source_hashes"]
        current_hashes = current_environment["source_hashes"]
        previous_code = {
            key: value for key, value in previous_hashes.items() if key.startswith("qml_encoding/")
        }
        current_code = {
            key: value for key, value in current_hashes.items() if key.startswith("qml_encoding/")
        }
        if previous_code != current_code:
            raise ValueError("Source changed after pilot; run and calibrate a new pilot")
        for field in ("python", "packages", "machine", "platform"):
            if previous_environment.get(field) != current_environment.get(field):
                raise ValueError(f"Environment changed after pilot: {field}")
        for filename in ("pyproject.toml", "uv.lock", ".python-version"):
            if previous_hashes.get(filename) != current_hashes.get(filename):
                raise ValueError(f"Dependency metadata changed after pilot: {filename}")
    output.mkdir(parents=True, exist_ok=True)
    _write_json(output / "config.json", asdict(config))
    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "plan_version": PLAN_VERSION,
        "generator_version": GENERATOR_VERSION,
        "phase": config.phase,
        "status": "running",
        "started_utc": datetime.now(UTC).isoformat(),
        "environment": environment_manifest(),
        "config_sha256": file_sha256(output / "config.json"),
        "timing_scope": "trial: encoders + observation + judgment + in-memory recording; "
        "excludes generation, qualification, disk writes and container startup",
        "timeout_method": "POSIX ITIMER_REAL; delivery may be delayed by native code",
        "s1_repetitions": "fixed efficacy; repetitions measure time only",
    }
    _write_json(output / "manifest.json", manifest)
    try:
        qualified = qualify_mutants(config.resolved_grid, tolerance=config.tolerance)
        _write_json(output / "qualification.json", qualified)
        if any(item["status"] == "invalid" for item in qualified):
            raise CampaignInfrastructureError("Invalid mutation qualification; inspect registry")
        all_plans = {seed: materialize_plans(config, seed) for seed in config.seeds}
        for seed, plans in all_plans.items():
            _append_jsonl(
                output / "plans.jsonl",
                [
                    {
                        "seed": seed,
                        "encoder": encoder.value,
                        "dimension": dimension,
                        "suite": suite,
                        "cases": [asdict(case) for case in cases],
                    }
                    for (encoder, dimension, suite), cases in plans.items()
                ],
            )
        expected_trials = 0
        for kind_group in ("controls", "mutants"):
            for seed_index, seed in enumerate(config.seeds):
                for encoder, dimensions in config.resolved_grid.items():
                    for dimension in dimensions:
                        if kind_group == "controls":
                            variants = [
                                Variant("reference", encoder, "reference", _ENCODERS[encoder])
                            ]
                            variants += [
                                Variant(
                                    control.value,
                                    encoder,
                                    "equivalent_control",
                                    partial(build_control, encoder, control=control),
                                )
                                for control, spec in CONTROL_CATALOG.items()
                                if spec.encoder is encoder
                            ]
                        else:
                            eligible = {
                                item["mutation_id"]
                                for item in qualified
                                if item["encoder"] == encoder.value
                                and item["dimension"] == dimension
                                and item["status"] == "eligible"
                            }
                            variants = [
                                Variant(
                                    mutation.value,
                                    encoder,
                                    "mutant",
                                    partial(build_mutant, encoder, mutation=mutation),
                                )
                                for mutation, spec in ALL_MUTATION_CATALOG.items()
                                if spec.encoder is encoder and mutation.value in eligible
                            ]
                        # Rotação de ordem para reduzir confusão entre suíte e aquecimento.
                        order = ("S1", "S2", "S3")
                        offset = (seed_index + dimension) % 3
                        for variant_index, variant in enumerate(variants):
                            shift = (offset + variant_index) % 3
                            for suite in order[shift:] + order[:shift]:
                                expected_trials += 1
                                record, events = run_trial(
                                    all_plans[seed][encoder, dimension, suite],
                                    variant,
                                    suite=suite,
                                    dimension=dimension,
                                    seed=seed,
                                    config=config,
                                )
                                _append_jsonl(output / "cases.jsonl", events)
                                _append_jsonl(output / "trials.jsonl", [record])
                                if kind_group == "controls" and (
                                    record["detected"] or not record["complete"]
                                ):
                                    raise CampaignInfrastructureError(
                                        "Control gate failed: " + record["trial_id"]
                                    )
                print(f"{kind_group}: seed {seed} completed", flush=True)
        manifest.update(
            status="complete",
            finished_utc=datetime.now(UTC).isoformat(),
            expected_trials=expected_trials,
        )
        manifest["artifact_hashes"] = {
            name: file_sha256(output / name)
            for name in (
                "config.json",
                "plans.jsonl",
                "qualification.json",
                "cases.jsonl",
                "trials.jsonl",
            )
        }
        _write_json(output / "manifest.json", manifest)
        summary = summarize_directory(output)
    except BaseException as error:
        manifest.update(
            status="failed",
            error_type=type(error).__name__,
            error=str(error),
            finished_utc=datetime.now(UTC).isoformat(),
        )
        _write_json(output / "manifest.json", manifest)
        raise
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--summarize", action="store_true")
    parser.add_argument("--pilot", type=Path, help="required for final: original pilot directory")
    args = parser.parse_args()
    if args.summarize:
        from qml_encoding.campaign_report import summarize_directory

        summarize_directory(args.output)
    else:
        if args.config is None:
            parser.error("--config is required for collection")
        run_campaign(
            CampaignConfig.from_dict(json.loads(args.config.read_text())),
            args.output,
            pilot=args.pilot,
        )


if __name__ == "__main__":
    main()
