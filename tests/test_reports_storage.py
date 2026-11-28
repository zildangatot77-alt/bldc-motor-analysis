from types import SimpleNamespace

import pandas as pd
import pytest

from reports.pdf import generate_report
from storage.repository import SessionRepository


@pytest.fixture
def frame():
    return pd.DataFrame({
        "time_s": [0.0, 1.0, 2.0], "throttle_command_pct": [10.0, 20.0, 30.0],
        "rpm": [1000.0, 2000.0, 3000.0], "voltage_v": [12.0, 12.0, 12.0],
        "current_a": [1.0, 2.0, 3.0], "power_w": [12.0, 24.0, 36.0],
        "session_id": ["DEMO-1"] * 3, "motor_id": [1] * 3,
        "source": ["Demo / Simulasi"] * 3, "is_simulated": [True] * 3,
        "current_source": ["simulated_esc"] * 3, "valid_flag": [True] * 3,
    })


def test_repository_roundtrip_preserves_provenance(tmp_path, frame):
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    key = repository.save_session(frame, {"operator": "Penguji", "experiment_name": "Validasi"})
    loaded = repository.load_session(key)
    pd.testing.assert_frame_equal(loaded, frame, check_dtype=False)
    metadata = repository.load_metadata(key)
    assert metadata["operator"] == "Penguji"
    assert metadata["dataset_session_ids"] == ["DEMO-1"]
    assert metadata["is_simulated"] is True
    assert repository.list_sessions()[0]["sample_count"] == 3
    assert SessionRepository(tmp_path / "sessions.sqlite3").load_session(key).shape == frame.shape


def test_repository_rejects_empty_and_unknown(tmp_path):
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    with pytest.raises(ValueError):
        repository.save_session(pd.DataFrame())
    with pytest.raises(KeyError):
        repository.load_session("missing")
    with pytest.raises(KeyError):
        repository.load_metadata("missing")


def test_repository_keeps_independent_snapshots_and_parameterized_ids(tmp_path, frame):
    repository = SessionRepository(tmp_path / "sessions.sqlite3")
    first = repository.save_session(frame, {"operator": "first"})
    second = repository.save_session(frame.iloc[:2], {"operator": "second"})
    assert first != second
    assert len(repository.list_sessions()) == 2
    with pytest.raises(KeyError):
        repository.load_session("' OR 1=1 --")
    assert len(repository.load_session(first)) == 3


def test_report_exports_pdf_with_calculations_and_uploaded_markup(frame):
    samples = frame.assign(energy_j=[0.0, 18.0, 48.0])
    integration = SimpleNamespace(energy_j=48.0, energy_wh=48 / 3600, numpy_energy_j=48.0, samples=samples, warnings=["Contoh catatan"])
    model = SimpleNamespace(slope=100.0, intercept=0.0, numpy_slope=100.0, numpy_intercept=0.0, sums={"n": 3, "sum_x": 60})
    pdf = generate_report(frame, model=model, metrics={"rmse": 0.0, "mae": 0.0, "r_squared": 1.0}, integration=integration,
                          metadata={"operator": "A < B & C", "experiment_name": "<script>test</script>", "interpretation": ["RPM meningkat sesuai throttle."], "calibration_count": 3})
    assert pdf.startswith(b"%PDF-")
    assert pdf.endswith(b"%%EOF\n")
    assert len(pdf) > 3000


def test_report_accepts_dataset_without_model_or_electrical_sensors(frame):
    pdf = generate_report(frame[["time_s", "rpm", "session_id", "motor_id", "is_simulated"]])
    assert pdf.startswith(b"%PDF-")
    with pytest.raises(ValueError):
        generate_report(pd.DataFrame())


def test_report_excludes_invalid_outlier_from_maxima_and_chart_but_counts_rows(frame, monkeypatch):
    import reports.pdf as report_module
    from reportlab.platypus import Paragraph, Table

    outlier = frame.iloc[[-1]].copy()
    outlier["time_s"] = 3.0
    outlier["rpm"] = 9_000_000.0
    outlier["power_w"] = 8_000_000.0
    outlier["valid_flag"] = False
    dataset = pd.concat([frame, outlier], ignore_index=True)
    visible_rows, warnings = {}, []
    original_build = report_module.SimpleDocTemplate.build

    def capture_build(document, story, *args, **kwargs):
        for item in story:
            if isinstance(item, Table):
                for row in item._cellvalues:
                    if len(row) == 2 and all(isinstance(cell, Paragraph) for cell in row):
                        visible_rows[row[0].getPlainText()] = row[1].getPlainText()
            elif isinstance(item, Paragraph):
                warnings.append(item.getPlainText())
        return original_build(document, story, *args, **kwargs)

    monkeypatch.setattr(report_module.SimpleDocTemplate, "build", capture_build)
    pdf = generate_report(dataset)
    assert pdf.startswith(b"%PDF-")
    assert visible_rows["Jumlah sampel"] == "4"
    assert visible_rows["Sampel valid / dikecualikan"] == "3 / 1"
    assert visible_rows["RPM maksimum"] == "3,000.000"
    assert visible_rows["Daya maksimum (W)"] == "36.000"
    assert any("1 sampel" in item and "dikecualikan" in item for item in warnings)
    baseline = report_module._chart(frame, "time_s", "rpm", "RPM")
    with_outlier = report_module._chart(dataset, "time_s", "rpm", "RPM")
    assert baseline.asString("svg") == with_outlier.asString("svg")
