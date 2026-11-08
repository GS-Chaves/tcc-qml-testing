from dataclasses import replace

import pytest

from qml_encoding.campaign import CampaignConfig, run_campaign
from qml_encoding.campaign_calibration import calibration_decision, select_budget


@pytest.fixture
def config():
    return CampaignConfig("pilot", tuple(range(31001, 31006)))


def measured(sd=0.05):
    return {
        "calibration": {
            "incomplete_trials": 0,
            "max_control_infidelity": 1e-15,
            "max_control_norm_error": 1e-15,
            "max_complete_elapsed_seconds": 0.03,
            "max_score_std": sd,
        }
    }


def test_budget_is_selected_by_input_coverage_not_mutant_kills(config):
    assert select_budget(config) == 16
    final, decision = calibration_decision(config, measured(), "a" * 64)
    assert final.budget == final.samples_per_size == 16
    assert len(final.seeds) == 24
    assert not set(final.seeds) & set(config.seeds)
    assert final.tolerance == config.tolerance
    assert decision["selected_budget"] == 16


def test_seed_count_cap_is_explicit_and_not_a_precision_claim(config):
    final, decision = calibration_decision(config, measured(0.5), "a" * 64)
    assert len(final.seeds) == 80 and decision["seed_cap_reached"]
    assert decision["estimated_seed_count"] == 400


def test_inadequate_numerical_margin_stops_calibration(config):
    data = measured()
    data["calibration"]["max_control_infidelity"] = 2e-11
    with pytest.raises(ValueError, match="margin"):
        calibration_decision(config, data, "a" * 64)


def test_final_cannot_run_with_just_a_claimed_hash(config, tmp_path):
    final = replace(
        config,
        phase="final",
        seeds=(71000,),
        pilot_seeds=config.seeds,
        pilot_manifest_sha256="a" * 64,
    )
    with pytest.raises(ValueError, match="exact pilot"):
        run_campaign(final, tmp_path)


def test_incomplete_pilot_cannot_freeze(config):
    data = measured()
    data["calibration"]["incomplete_trials"] = 1
    with pytest.raises(ValueError, match="incomplete"):
        calibration_decision(config, data, "a" * 64)
