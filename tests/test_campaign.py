"""Meta-testes do executor: resultados conhecidos, sem depender do score da campanha."""

import time
from dataclasses import replace

import pytest
from qiskit import QuantumCircuit

from qml_encoding import campaign
from qml_encoding.campaign import (
    CampaignConfig,
    CampaignInfrastructureError,
    PlannedCase,
    Variant,
    materialize_plans,
    run_trial,
)
from qml_encoding.encoders import basis_encode
from qml_encoding.mutations import EncoderKind

BASIS = EncoderKind.BASIS


@pytest.fixture
def config():
    return CampaignConfig("pilot", (13,), budget=4, samples_per_size=4, grid={"basis": (1, 2, 3)})


def fixed(values, index=0):
    return PlannedCase(str(index), BASIS, tuple(values), "unit", "S1")


def trial(plan, encode, config, suite="S1"):
    return run_trial(
        plan,
        Variant("synthetic", BASIS, "mutant", encode),
        suite=suite,
        dimension=len(plan[0].values),
        seed=13,
        config=config,
    )


def test_counts_attempts_continues_after_kill_and_keeps_first_detection(config):
    plan = [fixed((1,), index) for index in range(6)]
    result, events = trial(plan, lambda _: QuantumCircuit(1), config)
    assert result["detected"] and result["first_detection_call"] == 1
    assert result["calls_started"] == result["calls_returned"] == 4
    assert result["budget_stopped"] and len(events) == 4
    assert result["detection_modes"] == ["semantic"]


def test_exception_is_attributed_to_encoder_and_each_attempt_counts(config):
    def reject(_):
        raise ValueError("synthetic rejection")

    result, events = trial([fixed((1,)), fixed((0,))], reject, config)
    assert result["calls_started"] == result["calls_exception"] == 2
    assert result["detection_modes"] == ["exception"]
    assert all(event["exception_type"] == "ValueError" for event in events)


def test_wrong_dimension_is_detected_before_fidelity(config):
    result, events = trial([fixed((0,))], lambda _: QuantumCircuit(2), config)
    assert result["detection_modes"] == ["invalid_output"]
    assert events[0]["fidelity"] is None


def test_no_reuse_in_metamorphic_pairs_and_no_half_pair(config):
    config = replace(config, budget=3)
    plan = materialize_plans(config, 13)[BASIS, 2, "S3"]
    result, events = trial(plan, basis_encode, config, suite="S3")
    assert not result["detected"]
    assert result["calls_started"] == 2
    assert result["pairs_completed"] == 1
    assert result["budget_stopped"]
    applicable = [event for event in events if event["status"] != "not_applicable"]
    assert applicable[0]["calls"][0]["values"] == applicable[0]["values"]
    assert applicable[0]["calls"][1]["values"] == list(applicable[0]["follow_up"])


def test_non_applicability_does_not_consume_calls_or_count_as_pass(config):
    case = PlannedCase(
        "swap",
        BASIS,
        (0,),
        "zero",
        "S1",
        "basis_swap_positions",
        {"feature_index": 0},
        None,
        "one qubit",
    )
    result, events = trial([case], basis_encode, config, suite="S3")
    assert result["not_applicable"] == 1
    assert result["calls_started"] == 0 and not result["detected"]
    assert events[0]["status"] == "not_applicable"


def test_timeout_is_inconclusive_and_not_a_detection(config):
    def slow(values):
        time.sleep(1)
        return basis_encode(values)

    result, events = trial([fixed((1,))], slow, replace(config, timeout_seconds=0.05))
    assert result["timed_out"] and result["inconclusive"] and not result["detected"]
    assert result["calls_interrupted"] == 1 and not result["complete"]
    assert events[0]["status"] == "timeout"


def test_detection_before_timeout_is_preserved_but_cost_is_incomplete(config):
    calls = 0

    def slow_after_first(values):
        nonlocal calls
        calls += 1
        if calls == 2:
            time.sleep(1)
        return QuantumCircuit(len(values))

    result, _ = trial(
        [fixed((1,), 0), fixed((1,), 1)], slow_after_first, replace(config, timeout_seconds=0.1)
    )
    assert result["timed_out"] and result["detected"] and not result["inconclusive"]
    assert result["first_detection_call"] == 1 and not result["complete"]


def test_infrastructure_error_never_becomes_mutant_detection(config, monkeypatch):
    def broken_judge(*args, **kwargs):
        raise RuntimeError("oracle unavailable")

    monkeypatch.setattr(campaign, "evaluate_case", broken_judge)
    with pytest.raises(CampaignInfrastructureError, match="oracle unavailable"):
        trial([fixed((1,))], basis_encode, config)


def test_materialized_followup_mismatch_aborts(config):
    plans = materialize_plans(config, 13)
    good = next(case for case in plans[BASIS, 2, "S3"] if case.cost == 2)
    bad = replace(good, follow_up=(0.3, 0.3))
    with pytest.raises(CampaignInfrastructureError, match="follow-up changed"):
        trial([bad], basis_encode, config, suite="S3")


def test_pairing_is_by_actual_values_and_preserves_sample_prefix(config):
    small = materialize_plans(config, 13)
    large = materialize_plans(replace(config, samples_per_size=8), 13)
    for dimension in (1, 2, 3):
        s2 = {case.id: case.values for case in small[BASIS, dimension, "S2"]}
        assert small[BASIS, dimension, "S2"] == large[BASIS, dimension, "S2"][:4]
        shared = [case for case in small[BASIS, dimension, "S3"] if case.origin == "S2"]
        assert all(case.values == s2[case.id.split("::", 1)[1]] for case in shared)
        assert {case.relation for case in shared} == {"basis_bit_flip", "basis_swap_positions"}


def test_schedule_varies_feature_and_swap_pairs_without_outcome_feedback(config):
    features, pairs = set(), set()
    for seed in range(12):
        for case in materialize_plans(config, seed)[BASIS, 3, "S3"][:6]:
            features.add(case.parameters["feature_index"])
            pairs.add(
                tuple(sorted((case.parameters["feature_index"], case.parameters["swap_index"])))
            )
    assert features == {0, 1, 2}
    assert pairs == {(0, 1), (0, 2), (1, 2)}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"seeds": ()},
        {"seeds": (1, 1)},
        {"seeds": (-1,)},
        {"budget": 1},
        {"samples_per_size": 2},
        {"timeout_seconds": 0},
        {"tolerance": float("nan")},
        {"grid": {}},
        {"grid": {"basis": (5,)}},
        {"phase": "final"},
        {"phase": "final", "pilot_seeds": (13,), "pilot_manifest_sha256": "abc"},
    ],
)
def test_invalid_configuration_is_rejected(config, kwargs):
    with pytest.raises(ValueError):
        replace(config, **kwargs)


def test_final_requires_separate_seeds_and_pilot_reference(config):
    final = replace(config, phase="final", pilot_seeds=(1,), pilot_manifest_sha256="0" * 64)
    assert final.phase == "final"


def test_output_cannot_overwrite_previous_collection(config, tmp_path):
    (tmp_path / "important.json").write_text("preserve")
    with pytest.raises(ValueError, match="new or empty"):
        campaign.run_campaign(config, tmp_path)
    assert (tmp_path / "important.json").read_text() == "preserve"
