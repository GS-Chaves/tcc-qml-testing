"""Congela parâmetros por regra explícita, sem selecionar a suíte vencedora."""

import argparse
import json
import math
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

from qml_encoding.campaign import CampaignConfig, file_sha256, materialize_plans
from qml_encoding.campaign_report import summarize_directory
from qml_encoding.mutations import EncoderKind
from qml_encoding.suites.s2_generated import CLASS_CYCLE_BY_ENCODER

BUDGET_CANDIDATES = (8, 12, 16, 24, 32)
MIN_FINAL_SEEDS = 24
MAX_FINAL_SEEDS = 80
TARGET_MONTE_CARLO_SE = 0.025
FINAL_SEED_START = 71000


def select_budget(config: CampaignConfig) -> int:
    """Menor teto que visita classes geradas e relações no conjunto de seeds piloto.

    Usa somente os planos e custos de controles corretos. Não lê mortes de mutantes.
    Para Basis n=1, só B1 é aplicável; suas classes não criam novos bits lógicos.
    """
    candidate_config = replace(config, samples_per_size=max(BUDGET_CANDIDATES))
    plans = {seed: materialize_plans(candidate_config, seed) for seed in config.seeds}
    for budget in BUDGET_CANDIDATES:
        adequate = True
        for encoder, sizes in config.resolved_grid.items():
            for size in sizes:
                classes, relations, logical_bits = set(), set(), set()
                for seed in config.seeds:
                    calls = 0
                    for case in plans[seed][encoder, size, "S3"]:
                        if calls + case.cost > budget:
                            break
                        calls += case.cost
                        if not case.cost:
                            continue
                        relations.add(case.relation)
                        if case.origin == "S2":
                            classes.add(case.class_label)
                        logical_bits.add(case.values)
                required_relations = 1 if encoder is EncoderKind.BASIS and size == 1 else 2
                adequate &= len(relations) == required_relations
                if encoder is EncoderKind.BASIS and size == 1:
                    adequate &= logical_bits == {(0.0,), (1.0,)}
                else:
                    adequate &= classes == set(CLASS_CYCLE_BY_ENCODER[encoder])
        if adequate:
            return budget
    raise ValueError("No declared budget visits every required class and applicable relation")


def calibration_decision(
    config: CampaignConfig, summary: dict[str, Any], pilot_manifest_sha256: str
) -> tuple[CampaignConfig, dict[str, Any]]:
    if config.phase != "pilot":
        raise ValueError("Calibration requires pilot data")
    if len(config.seeds) < 2:
        raise ValueError("Calibration requires at least two pilot seeds")
    measurements = summary["calibration"]
    if measurements["incomplete_trials"]:
        raise ValueError("Pilot has incomplete trials; investigate before freezing")
    infidelity = measurements["max_control_infidelity"]
    norm_error = measurements["max_control_norm_error"]
    if infidelity > config.tolerance / 10 or norm_error > 1e-13:
        raise ValueError("Controls lack the declared numerical safety margin; investigate")
    budget = select_budget(config)
    # O mínimo estabiliza o diagnóstico; o teto é logístico, não garantia de precisão.
    estimated = math.ceil((measurements["max_score_std"] / TARGET_MONTE_CARLO_SE) ** 2)
    seed_count = min(MAX_FINAL_SEEDS, max(MIN_FINAL_SEEDS, 4 * math.ceil(estimated / 4)))
    final_seeds = tuple(range(FINAL_SEED_START, FINAL_SEED_START + seed_count))
    timeout = max(config.timeout_seconds, 20 * measurements["max_complete_elapsed_seconds"])
    final = replace(
        config,
        phase="final",
        seeds=final_seeds,
        budget=budget,
        samples_per_size=budget,
        timeout_seconds=timeout,
        pilot_seeds=config.seeds,
        pilot_manifest_sha256=pilot_manifest_sha256,
    )
    decision = {
        "rule_version": "coverage-controls-precision-v1",
        "budget_candidates": BUDGET_CANDIDATES,
        "budget_rule": "smallest candidate visiting all generated classes and applicable "
        "relations in pooled pilot plans; Basis n=1 requires both logical bits and B1",
        "selected_budget": budget,
        "tolerance_rule": "keep fidelity tolerance if controls have 10x margin; norm uses 1e-12",
        "selected_tolerance": final.tolerance,
        "seed_rule": "ceil((s / 0.025)^2), s = max pilot sample score SD (ddof=1); "
        "rounded up to multiple of 4, "
        "minimum 24, maximum 80; descriptive planning, no precision guarantee",
        "estimated_seed_count": estimated,
        "selected_seed_count": seed_count,
        "seed_cap_reached": estimated > MAX_FINAL_SEEDS,
        "timeout_rule": "max(pilot timeout, 20 * largest complete pilot trial)",
        "selected_timeout_seconds": timeout,
        "pilot_measurements": measurements,
        "pilot_manifest_sha256": pilot_manifest_sha256,
        "interpretation": "Seeds measure input-generation variability for this fixed corpus; "
        "they are not independent new faults or new encoder implementations. "
        "The 0.025 planning target concerns a mean score, "
        "not the paired difference or a confidence interval.",
    }
    return final, decision


def freeze_configuration(pilot: Path, output: Path) -> dict[str, Any]:
    decision_path = output.with_suffix(".decision.json")
    if output.exists() or decision_path.exists():
        raise ValueError("Frozen configuration/decision must not already exist")
    summary = summarize_directory(pilot)
    config = CampaignConfig.from_dict(json.loads((pilot / "config.json").read_text()))
    final, decision = calibration_decision(config, summary, file_sha256(pilot / "manifest.json"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(asdict(final), indent=2) + "\n")
    decision_path.write_text(json.dumps(decision, indent=2, ensure_ascii=False) + "\n")
    return decision


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(freeze_configuration(args.pilot, args.output), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
