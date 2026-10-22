"""Coleta final exige evidência real do piloto e a configuração congelada."""

import json
import shutil
from dataclasses import replace

import pytest

from qml_encoding.campaign import (
    CampaignConfig,
    CampaignInfrastructureError,
    file_sha256,
    run_campaign,
)
from qml_encoding.campaign_calibration import freeze_configuration


@pytest.fixture(scope="module")
def frozen_basis_pilot(tmp_path_factory):
    root = tmp_path_factory.mktemp("freeze-real-pilot")
    pilot = root / "pilot"
    config = CampaignConfig(
        "pilot",
        tuple(range(31001, 31006)),
        budget=12,
        samples_per_size=12,
        grid={"basis": (1,)},
    )
    summary = run_campaign(config, pilot)
    assert summary["controls"]["passed"]
    final_path = root / "final.json"
    decision = freeze_configuration(pilot, final_path)
    final = CampaignConfig.from_dict(json.loads(final_path.read_text()))
    assert len(final.seeds) == 24
    assert decision["selected_seed_count"] == 24
    assert final.pilot_manifest_sha256 == file_sha256(pilot / "manifest.json")
    return pilot, final


def test_real_pilot_freeze_and_final_collection_pass_end_to_end(frozen_basis_pilot, tmp_path):
    pilot, final = frozen_basis_pilot
    result = run_campaign(final, tmp_path / "final", pilot=pilot)
    assert result["phase"] == "final"
    assert result["validation"] == "complete_artifacts_and_accounting_verified"
    assert result["controls"]["passed"]
    assert not result["controls"]["false_positives"]
    assert not result["timing"]["timeouts"]
    assert len(result["scores"]) == 24 * 3
    assert all(row["eligible"] == 1 for row in result["scores"])
    assert {row["seed"] for row in result["scores"]} == set(final.seeds)


def test_final_without_original_pilot_is_blocked(frozen_basis_pilot, tmp_path):
    _, final = frozen_basis_pilot
    output = tmp_path / "missing-pilot"
    with pytest.raises(ValueError, match="exact pilot"):
        run_campaign(final, output)
    assert not output.exists()


def test_modified_pilot_manifest_is_blocked_before_collection(frozen_basis_pilot, tmp_path):
    pilot, final = frozen_basis_pilot
    changed = tmp_path / "changed"
    shutil.copytree(pilot, changed)
    path = changed / "manifest.json"
    path.write_text(path.read_text() + "\n")
    output = tmp_path / "final"
    with pytest.raises(ValueError, match="exact pilot"):
        run_campaign(final, output, pilot=changed)
    assert not output.exists()


def test_source_hash_change_requires_a_new_pilot_even_with_matching_manifest_hash(
    frozen_basis_pilot,
    tmp_path,
):
    pilot, final = frozen_basis_pilot
    changed = tmp_path / "changed-source"
    shutil.copytree(pilot, changed)
    path = changed / "manifest.json"
    manifest = json.loads(path.read_text())
    hashes = manifest["environment"]["source_hashes"]
    source = next(key for key in hashes if key.startswith("qml_encoding/"))
    hashes[source] = "0" * 64
    path.write_text(json.dumps(manifest))
    final = replace(final, pilot_manifest_sha256=file_sha256(path))
    output = tmp_path / "final"
    with pytest.raises(ValueError, match="Source changed"):
        run_campaign(final, output, pilot=changed)
    assert not output.exists()


@pytest.mark.parametrize("parameter", ["budget", "tolerance", "timeout_seconds", "seeds"])
def test_unrecorded_final_configuration_changes_are_blocked(
    frozen_basis_pilot, tmp_path, parameter
):
    pilot, final = frozen_basis_pilot
    changes = {
        "budget": {"budget": final.budget + 4, "samples_per_size": final.samples_per_size + 4},
        "tolerance": {"tolerance": final.tolerance * 2},
        "timeout_seconds": {"timeout_seconds": final.timeout_seconds * 2},
        "seeds": {"seeds": tuple(seed + 100 for seed in final.seeds)},
    }
    changed = replace(final, **changes[parameter])
    output = tmp_path / "final"
    with pytest.raises(ValueError, match="calibration rule"):
        run_campaign(changed, output, pilot=pilot)
    assert not output.exists()


def test_unverified_pilot_raw_records_cannot_support_final_collection(frozen_basis_pilot, tmp_path):
    pilot, final = frozen_basis_pilot
    changed = tmp_path / "changed-records"
    shutil.copytree(pilot, changed)
    path = changed / "trials.jsonl"
    path.write_text(path.read_text() + "\n")
    output = tmp_path / "final"
    with pytest.raises(CampaignInfrastructureError, match="Artifact hash mismatch"):
        run_campaign(final, output, pilot=changed)
    assert not output.exists()


def test_failed_pilot_cannot_support_final_even_with_matching_hash(frozen_basis_pilot, tmp_path):
    pilot, final = frozen_basis_pilot
    changed = tmp_path / "failed-pilot"
    shutil.copytree(pilot, changed)
    path = changed / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["status"] = "failed"
    path.write_text(json.dumps(manifest))
    final = replace(final, pilot_manifest_sha256=file_sha256(path))
    output = tmp_path / "final"
    with pytest.raises(CampaignInfrastructureError, match="Manifest is not complete"):
        run_campaign(final, output, pilot=changed)
    assert not output.exists()


@pytest.mark.parametrize("field", ["python", "packages", "machine", "platform"])
def test_changed_execution_environment_requires_new_calibration(
    frozen_basis_pilot,
    tmp_path,
    monkeypatch,
    field,
):
    from qml_encoding import campaign

    pilot, final = frozen_basis_pilot
    original_manifest = campaign.environment_manifest

    def changed_environment():
        manifest = original_manifest()
        if field == "packages":
            manifest[field]["qiskit"] = "different-runtime-version"
        else:
            manifest[field] = "different-runtime-value"
        return manifest

    monkeypatch.setattr(campaign, "environment_manifest", changed_environment)
    output = tmp_path / "final"
    with pytest.raises(ValueError, match="[Ee]nvironment"):
        run_campaign(final, output, pilot=pilot)
    assert not output.exists()


@pytest.mark.parametrize("file_name", ["pyproject.toml", "uv.lock", ".python-version"])
def test_changed_or_new_dependency_specification_requires_new_calibration(
    frozen_basis_pilot,
    tmp_path,
    monkeypatch,
    file_name,
):
    from qml_encoding import campaign

    pilot, final = frozen_basis_pilot
    original_manifest = campaign.environment_manifest

    def changed_environment():
        manifest = original_manifest()
        manifest["source_hashes"][file_name] = "synthetic-new-dependency-hash"
        return manifest

    monkeypatch.setattr(campaign, "environment_manifest", changed_environment)
    output = tmp_path / "final"
    with pytest.raises(ValueError, match="[Dd]ependen|[Ss]ource|[Ee]nvironment"):
        run_campaign(final, output, pilot=pilot)
    assert not output.exists()
