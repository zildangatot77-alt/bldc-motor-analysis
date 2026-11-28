"""Exercise the packaged demo through the dashboard's real import/numeric path."""
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from adapters.csv_importer import normalize_csv, read_csv
from adapters.sample_pack import PACK_SUBDIR, SCENARIOS, SOURCE, generate_sample_pack, load_sample_scenario, sample_pack_zip
from core.evaluation import regression_metrics
from core.integration import integrate_power
from core.preprocessing import align_sources
from core.regression import fit_linear


@pytest.fixture(scope="module")
def generated_project(tmp_path_factory):
    root = tmp_path_factory.mktemp("sample-pack-project")
    generate_sample_pack(root / PACK_SUBDIR, seed=42)
    return root


def test_seeded_pack_is_reproducible_and_every_csv_labels_simulation(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    manifest = generate_sample_pack(first, seed=42)
    generate_sample_pack(second, seed=42)
    assert len(manifest["files"]) == 8
    assert {path.name: path.read_bytes() for path in first.iterdir()} == {path.name: path.read_bytes() for path in second.iterdir()}
    changed = generate_sample_pack(tmp_path / "changed", seed=43)
    assert manifest["files"][0]["sha256"] != changed["files"][0]["sha256"]
    for entry in manifest["files"]:
        frame = read_csv(first / entry["filename"])
        assert len(frame) == entry["row_count"]
        assert frame.source.eq(SOURCE).all()
        assert frame.is_simulated.eq(True).all()
        assert set(frame.session_id).issubset({"SIM-01", "SIM-02"})
    assert manifest["is_simulated"] is True
    assert manifest["hold_duration_s"] >= 5


def test_complete_pack_fits_calibration_and_validates_independent_session(generated_project):
    frame, warnings = load_sample_scenario("complete", root=generated_project)
    assert len(frame) == 1400
    assert frame.is_simulated.all() and frame.valid_flag.all()
    assert set(frame.session_id) == {"SIM-01", "SIM-02"}
    assert all(group.time_s.is_monotonic_increasing for _, group in frame.groupby(["session_id", "motor_id"]))
    for _, group in frame.groupby(["session_id", "test_id"]):
        assert len(group) == 70
        assert group.time_s.max() - group.time_s.min() == pytest.approx(6.9)
    training = frame.loc[(frame.session_id == "SIM-01") & frame.steady_state]
    validation = frame.loc[(frame.session_id == "SIM-02") & frame.steady_state]
    assert len(training) > 400 and len(validation) > 400
    assert set(training.test_id).isdisjoint(validation.test_id)
    assert training.throttle_command_pct.nunique() >= 8
    model = fit_linear(training.throttle_command_pct, training.rpm)
    assert model.slope == pytest.approx(model.numpy_slope, rel=1e-10)
    assert model.intercept == pytest.approx(model.numpy_intercept, abs=1e-8)
    evaluation = regression_metrics(validation.rpm, model.predict(validation.throttle_command_pct))
    assert evaluation["sample_count"] == len(validation)
    assert np.isfinite(evaluation["rmse"]) and evaluation["r_squared"] > 0.98
    assert any(SOURCE in note for note in warnings)
    integral = integrate_power(frame)
    assert integral.energy_j > 0
    assert integral.energy_j == pytest.approx(integral.numpy_energy_j, rel=1e-12)
    assert len(integral.intervals) == 1398
    assert integral.intervals.included.all()
    # Exported simulator cumulative energy and dashboard integration describe
    # the same per-session intervals, never one bridge between sessions.
    raw = read_csv(generated_project / PACK_SUBDIR / SCENARIOS["complete"]["filename"])
    assert raw.groupby("session_id").energy_j.max().sum() == pytest.approx(integral.energy_j, rel=1e-9)


def test_two_motors_keep_independent_energy_and_identity(generated_project):
    frame, _ = load_sample_scenario("comparison", root=generated_project)
    assert len(frame) == 2800
    assert set(frame.motor_id) == {"1", "2"}
    assert len(frame.groupby(["session_id", "motor_id"])) == 4
    integral = integrate_power(frame)
    assert len(integral.intervals) == 2796
    assert integral.intervals.included.all()
    assert integral.energy_j == pytest.approx(integral.numpy_energy_j, rel=1e-12)


def test_split_sources_share_clock_and_align_without_inventing_sensors(generated_project):
    directory = generated_project / PACK_SUBDIR
    rpm_raw = read_csv(directory / "05_sumber_throttle_rpm.csv")
    electrical_raw = read_csv(directory / "06_sumber_tegangan_arus.csv")
    assert "voltage_v" not in rpm_raw and "rpm" not in electrical_raw
    assert np.max(np.abs(rpm_raw.time_s.to_numpy() - electrical_raw.time_s.to_numpy())) <= 0.030001
    rpm_source, _ = normalize_csv(rpm_raw)
    electrical_source, _ = normalize_csv(electrical_raw)
    aligned, notes = align_sources([rpm_source, electrical_source], tolerance_s=0.1)
    assert aligned[["throttle_command_pct", "rpm", "voltage_v", "current_a", "power_w"]].notna().all().all()
    assert aligned.is_simulated.all() and aligned.valid_flag.all()
    assert set(aligned.session_id) == {"SIM-01", "SIM-02"}
    assert aligned.time_s.min() > 0  # The shared clock is preserved, not reset.
    assert any("clock bersama" in note for note in notes)
    assert integrate_power(aligned).energy_j > 0


def test_dirty_data_reports_faults_and_excludes_gaps_and_invalid_sensors(generated_project):
    frame, notes = load_sample_scenario("quality", root=generated_project)
    text = " ".join(notes).lower()
    assert "duplikat" in text and "tidak berurutan" in text
    assert "timestamp invalid" in text and "negatif" in text and "kosong" in text
    assert (~frame.valid_flag).sum() == 2
    integral = integrate_power(frame)
    assert integral.energy_j > 0
    assert (~integral.intervals.included).any()
    assert "gap" in set(integral.intervals.reason)
    assert any("subtotal" in note for note in integral.warnings)


def test_power_only_integrates_but_has_no_rpm_or_command(generated_project):
    raw = read_csv(generated_project / PACK_SUBDIR / SCENARIOS["power_only"]["filename"])
    assert not {"rpm", "throttle_command_pct", "voltage_v", "current_a"} & set(raw.columns)
    frame, _ = load_sample_scenario("power_only", root=generated_project)
    assert frame[["rpm", "throttle_command_pct", "voltage_v", "current_a"]].isna().all().all()
    assert not frame.steady_state.any()
    assert SCENARIOS["power_only"]["can_regress"] is False
    integral = integrate_power(frame)
    assert integral.energy_j > 0
    assert integral.energy_j == pytest.approx(integral.numpy_energy_j, rel=1e-12)


def test_zip_is_scoped_and_complete(generated_project):
    (generated_project / "private.csv").write_text("outside pack", encoding="utf-8")
    with ZipFile(BytesIO(sample_pack_zip(root=generated_project))) as archive:
        names = archive.namelist()
        assert len([name for name in names if name.endswith(".csv")]) == 8
        assert "README.md" in names and "manifest.json" in names
        assert "private.csv" not in names
        assert all(not Path(name).is_absolute() and ".." not in Path(name).parts for name in names)
        assert json.loads(archive.read("manifest.json"))["source"] == SOURCE
    with pytest.raises(ValueError, match="Skenario tidak dikenal"):
        load_sample_scenario("unknown", root=generated_project)
    with pytest.raises(FileNotFoundError, match="belum tersedia"):
        load_sample_scenario("complete", root=generated_project / "missing")
