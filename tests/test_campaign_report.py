"""Metatests da apuração: denominadores, dados corrompidos e replay dos mesmos registros."""

import hashlib
import json
from pathlib import Path

import pytest

from qml_encoding.campaign import CampaignConfig, CampaignInfrastructureError, run_campaign
from qml_encoding.campaign_report import _sample_score_std, summarize_directory


@pytest.fixture
def collected(tmp_path):
    output = tmp_path / "campaign"
    config = CampaignConfig(
        phase="pilot", seeds=(17, 29), budget=4, samples_per_size=4, grid={"basis": (2,)}
    )
    run_campaign(config, output)
    return output


def _rows(output: Path, name: str):
    return [json.loads(line) for line in (output / name).read_text().splitlines()]


def _replace_rows(output: Path, name: str, rows):
    (output / name).write_text("".join(json.dumps(row) + "\n" for row in rows))
    manifest = json.loads((output / "manifest.json").read_text())
    manifest["artifact_hashes"][name] = hashlib.sha256((output / name).read_bytes()).hexdigest()
    (output / "manifest.json").write_text(json.dumps(manifest))


def test_known_denominators_deduplicate_case_kills_and_separate_controls(collected):
    summary = summarize_directory(collected)
    assert summary["trial_count"] == 30
    assert len(summary["scores"]) == 6
    assert all(row["eligible"] == 3 for row in summary["scores"])
    assert summary["controls"] == {
        "trials": 12,
        "false_positives": 0,
        "incomplete": 0,
        "passed": True,
    }
    for row in summary["scores"]:
        if row["suite"] == "S1":
            assert row["detected"] == 3
            assert row["mutation_score"] == 1
            assert row["survivors"] == []
    # Vários casos revelam o mesmo mutante; a unidade continua sendo o mutante.
    trial = next(
        row
        for row in _rows(collected, "trials.jsonl")
        if row["suite"] == "S1" and row["kind"] == "mutant"
    )
    events = [
        row for row in _rows(collected, "cases.jsonl") if row["trial_id"] == trial["trial_id"]
    ]
    assert sum(row["status"] == "semantic" for row in events) >= 2
    assert len(summary["paired_s2_s3"]) == 2
    assert all(row["eligible"] == 3 for row in summary["paired_s2_s3"])
    assert set(summary["calibration"]) == {
        "max_control_infidelity",
        "max_control_norm_error",
        "max_complete_elapsed_seconds",
        "max_score_std",
        "score_seed_count",
        "incomplete_trials",
    }
    assert summary["calibration"]["max_control_infidelity"] <= 1e-10


def test_replay_writes_identical_aggregates_and_reports(collected):
    first = summarize_directory(collected)
    files = ("summary.json", "detection_matrix.csv", "report.md")
    snapshots = {name: (collected / name).read_bytes() for name in files}
    assert summarize_directory(collected) == first
    assert {name: (collected / name).read_bytes() for name in files} == snapshots


def test_hash_corruption_is_rejected_before_aggregation(collected):
    with (collected / "trials.jsonl").open("a") as stream:
        stream.write("\n")
    with pytest.raises(CampaignInfrastructureError, match="hash mismatch"):
        summarize_directory(collected)


def test_incomplete_manifest_cannot_be_summarized(collected):
    manifest = json.loads((collected / "manifest.json").read_text())
    manifest["status"] = "running"
    (collected / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(CampaignInfrastructureError, match="not complete"):
        summarize_directory(collected)


def test_duplicate_trials_are_rejected_even_with_updated_hashes(collected):
    trials = _rows(collected, "trials.jsonl")
    _replace_rows(collected, "trials.jsonl", [*trials, trials[0]])
    with pytest.raises(CampaignInfrastructureError, match="Duplicate trial"):
        summarize_directory(collected)


def test_missing_trial_cannot_be_hidden_by_editing_expected_trial_count(collected):
    trials = _rows(collected, "trials.jsonl")[:-1]
    _replace_rows(collected, "trials.jsonl", trials)
    manifest = json.loads((collected / "manifest.json").read_text())
    manifest["expected_trials"] = len(trials)
    (collected / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(CampaignInfrastructureError, match="Incomplete trial coverage"):
        summarize_directory(collected)


def test_trial_call_counts_must_match_case_events(collected):
    trials = _rows(collected, "trials.jsonl")
    trials[0]["calls_started"] += 1
    _replace_rows(collected, "trials.jsonl", trials)
    with pytest.raises(CampaignInfrastructureError, match="count mismatch"):
        summarize_directory(collected)


def test_duplicate_case_events_are_rejected(collected):
    events = _rows(collected, "cases.jsonl")
    _replace_rows(collected, "cases.jsonl", [*events, events[0]])
    with pytest.raises(CampaignInfrastructureError, match="Too many cases|differs from plan"):
        summarize_directory(collected)


def test_timeout_without_detection_stays_in_the_denominator(collected):
    trials = _rows(collected, "trials.jsonl")
    chosen = next(row for row in trials if row["suite"] == "S2" and row["kind"] == "mutant")
    events = _rows(collected, "cases.jsonl")
    interrupted = next(row for row in events if row["trial_id"] == chosen["trial_id"])
    interrupted.update(status="timeout", fidelity=None, norms=[], calls=[])
    events = [row for row in events if row["trial_id"] != chosen["trial_id"]]
    events.append(interrupted)
    chosen.update(
        detected=False,
        detection_modes=[],
        first_detection_call=None,
        calls_started=0,
        calls_returned=0,
        calls_exception=0,
        calls_interrupted=0,
        pairs_completed=0,
        not_applicable=0,
        timed_out=True,
        inconclusive=True,
        complete=False,
        budget_stopped=False,
        plan_exhausted=False,
    )
    _replace_rows(collected, "cases.jsonl", events)
    _replace_rows(collected, "trials.jsonl", trials)
    summary = summarize_directory(collected)
    row = next(
        row for row in summary["scores"] if row["suite"] == "S2" and row["seed"] == chosen["seed"]
    )
    assert row["eligible"] == 3
    assert row["inconclusive"] == row["timeouts"] == 1
    assert summary["calibration"]["incomplete_trials"] == 1
    assert row["mutation_score"] == row["detected"] / 3
    assert chosen["variant_id"] in row["not_detected"]
    assert chosen["variant_id"] in row["inconclusive_ids"]
    assert chosen["variant_id"] not in row["survivors"]


def test_s1_efficacy_cannot_vary_across_complete_repetitions(collected):
    trials = _rows(collected, "trials.jsonl")
    chosen = next(row for row in trials if row["suite"] == "S1" and row["kind"] == "mutant")
    events = _rows(collected, "cases.jsonl")
    for event in events:
        if event["trial_id"] == chosen["trial_id"] and event["status"] == "semantic":
            event.update(status="passed", fidelity=1.0)
    chosen.update(detected=False, detection_modes=[], first_detection_call=None)
    _replace_rows(collected, "cases.jsonl", events)
    _replace_rows(collected, "trials.jsonl", trials)
    with pytest.raises(CampaignInfrastructureError, match="S1 fixed efficacy changed"):
        summarize_directory(collected)


def test_mathematically_duplicate_mutant_is_excluded_from_denominator(tmp_path):
    output = tmp_path / "one-bit"
    summary = run_campaign(
        CampaignConfig(
            phase="pilot", seeds=(7,), budget=4, samples_per_size=4, grid={"basis": (1,)}
        ),
        output,
    )
    assert summary["qualification"]["counts"] == {"eligible": 1, "equivalent": 1, "duplicate": 1}
    assert all(row["eligible"] == 1 for row in summary["scores"])
    assert summary["trial_count"] == 9
    assert summary["calibration"]["score_seed_count"] == 1
    assert summary["calibration"]["max_score_std"] is None


def test_recorded_manifest_digest_matches_file_bytes(collected):
    summary = summarize_directory(collected)
    assert (
        summary["manifest_sha256"]
        == hashlib.sha256((collected / "manifest.json").read_bytes()).hexdigest()
    )
    for row in summary["paired_s2_s3"]:
        assert row["s2_minus_s3"] == row["s2_score"] - row["s3_score"]
    assert all(row["false_positive_rate"] == 0 for row in summary["control_statistics"])


def test_budget_violation_is_detected_from_calls_not_claimed_totals(collected):
    config = json.loads((collected / "config.json").read_text())
    config["budget"] = 2
    (collected / "config.json").write_text(json.dumps(config))
    manifest = json.loads((collected / "manifest.json").read_text())
    digest = hashlib.sha256((collected / "config.json").read_bytes()).hexdigest()
    manifest["config_sha256"] = digest
    manifest["artifact_hashes"]["config.json"] = digest
    (collected / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(CampaignInfrastructureError, match="Call budget exceeded"):
        summarize_directory(collected)


def test_materialized_plan_cannot_be_changed_even_with_new_hash(collected):
    plans = _rows(collected, "plans.jsonl")
    plans[0]["cases"][0]["values"][0] = 1
    _replace_rows(collected, "plans.jsonl", plans)
    with pytest.raises(CampaignInfrastructureError, match="plans differ"):
        summarize_directory(collected)


@pytest.mark.parametrize("scores,expected", [([0.0, 0.5, 1.0], 0.5), ([0.0, 1.0], 2**-0.5)])
def test_calibration_standard_deviation_uses_sample_denominator(scores, expected):
    # Para [0, .5, 1], soma de quadrados centrados=.5; dividir por n-1 dá variância .25.
    assert _sample_score_std(scores) == pytest.approx(expected)


def test_sample_standard_deviation_cannot_use_one_seed():
    with pytest.raises(ValueError, match="at least two seeds"):
        _sample_score_std([0.5])


def test_calibration_and_descriptive_standard_deviations_are_separate(collected):
    summary = summarize_directory(collected)
    assert summary["calibration"]["score_seed_count"] == 2
    assert summary["calibration"]["incomplete_trials"] == 0
    descriptive = max(
        row["mutation_score"]["std"]
        for row in summary["statistics"]
        if row["suite"] in {"S2", "S3"}
    )
    # Com n=2 a SD amostral é sqrt(2) vezes a SD descritiva da mesma amostra.
    assert summary["calibration"]["max_score_std"] == pytest.approx(descriptive * 2**0.5)
