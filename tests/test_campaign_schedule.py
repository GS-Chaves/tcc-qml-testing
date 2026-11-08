"""A cobertura da agenda deve existir dentro do orçamento, não só no plano completo."""

from collections import defaultdict
from itertools import combinations

import pytest
from qiskit import QuantumCircuit

from qml_encoding.campaign import CampaignConfig, Variant, materialize_plans, run_trial
from qml_encoding.mutations import EncoderKind


@pytest.fixture(scope="module")
def schedule():
    config = CampaignConfig("pilot", tuple(range(24)), budget=16, samples_per_size=16)
    plans = {seed: materialize_plans(config, seed) for seed in config.seeds}
    return config, plans


def _executable_prefix(plan, budget):
    """Prefixo sob saídas válidas: cada par aplicável custa exatamente duas chamadas."""
    spent = 0
    for case in plan:
        if spent + case.cost > budget:
            break
        spent += case.cost
        if case.cost:
            yield case


@pytest.mark.parametrize("encoder", [EncoderKind.BASIS, EncoderKind.ANGLE])
@pytest.mark.parametrize("dimension", [1, 2, 3, 4])
def test_each_single_feature_relation_reaches_all_features_within_budget(
    schedule,
    encoder,
    dimension,
):
    config, plans = schedule
    by_relation = defaultdict(set)
    for seed in config.seeds:
        for case in _executable_prefix(plans[seed][encoder, dimension, "S3"], config.budget):
            by_relation[case.relation].add(case.parameters["feature_index"])
    relations = (
        ["basis_bit_flip"]
        if encoder is EncoderKind.BASIS
        else ["angle_negate", "angle_bounded_shift"]
    )
    for relation in relations:
        assert by_relation[relation] == set(range(dimension)), relation


@pytest.mark.parametrize("dimension", [2, 3, 4])
def test_basis_swap_reaches_internal_and_extreme_pairs_within_budget(schedule, dimension):
    config, plans = schedule
    pairs = set()
    for seed in config.seeds:
        for case in _executable_prefix(
            plans[seed][EncoderKind.BASIS, dimension, "S3"],
            config.budget,
        ):
            if case.relation == "basis_swap_positions":
                pairs.add(
                    tuple(sorted((case.parameters["feature_index"], case.parameters["swap_index"])))
                )
    assert pairs == set(combinations(range(dimension), 2))


def test_one_bit_swap_is_never_counted_as_executed_coverage(schedule):
    config, plans = schedule
    for seed in config.seeds:
        cases = _executable_prefix(plans[seed][EncoderKind.BASIS, 1, "S3"], config.budget)
        assert all(case.relation != "basis_swap_positions" for case in cases)


@pytest.mark.parametrize("dimension", [2, 3, 4, 5, 8, 9, 16])
def test_amplitude_scale_uses_both_factors_within_budget(schedule, dimension):
    config, plans = schedule
    factors = {
        case.parameters["scale_factor"]
        for seed in config.seeds
        for case in _executable_prefix(
            plans[seed][EncoderKind.AMPLITUDE, dimension, "S3"], config.budget
        )
        if case.relation == "amplitude_positive_scale"
    }
    assert factors == {0.5, 2.0}


@pytest.mark.parametrize("dimension", [2, 3, 4, 5, 8, 9, 16])
def test_amplitude_permutation_moves_every_component_across_repetitions(schedule, dimension):
    config, plans = schedule
    moved = set()
    for seed in config.seeds:
        for case in _executable_prefix(
            plans[seed][EncoderKind.AMPLITUDE, dimension, "S3"],
            config.budget,
        ):
            if case.relation == "amplitude_permute_components":
                moved.update(
                    index
                    for index, origin in enumerate(case.parameters["permutation"])
                    if index != origin
                )
    assert moved == set(range(dimension))


def test_both_source_origins_reach_both_relations_within_budget(schedule):
    config, plans = schedule
    coverage = defaultdict(set)
    for seed in config.seeds:
        for (encoder, dimension, suite), plan in plans[seed].items():
            if suite != "S3":
                continue
            for case in _executable_prefix(plan, config.budget):
                coverage[encoder, dimension, case.relation].add(case.origin)
    for key, origins in coverage.items():
        assert origins == {"S1", "S2"}, key


@pytest.mark.parametrize("dimension", [1, 2, 3, 4])
def test_shift_is_scheduled_on_omitted_first_angle_feature_and_reveals_the_fault(
    schedule, dimension
):
    config, plans = schedule

    def omit_first(values):
        circuit = QuantumCircuit(len(values))
        for index, angle in enumerate(values):
            if index != 0:
                circuit.ry(angle, len(values) - 1 - index)
        return circuit

    detections = []
    for seed in config.seeds:
        record, _ = run_trial(
            plans[seed][EncoderKind.ANGLE, dimension, "S3"],
            Variant("synthetic_omit_first_angle", EncoderKind.ANGLE, "mutant", omit_first),
            suite="S3",
            dimension=dimension,
            seed=seed,
            config=config,
        )
        assert record["calls_started"] <= config.budget
        detections.append(record["detected"])
    assert any(detections)
