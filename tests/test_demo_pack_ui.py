"""A visitor can try complete, explicitly simulated analysis without uploads."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
NAVIGATION = {
    "Ringkasan": "nav_ringkasan",
    "Data Uji": "nav_data",
    "Perhitungan": "nav_compute",
    "Grafik": "nav_charts",
    "Evaluasi": "nav_evaluation",
    "Interpretasi": "nav_interpretation",
    "Laporan": "nav_report",
}


def _clean(app):
    assert not app.exception, "\n".join(item.message for item in app.exception)


def _navigate(app, page):
    app.sidebar.button(key=NAVIGATION[page]).click().run()
    _clean(app)
    assert app.session_state["page"] == page


def _label_button(app, label):
    return next(button for button in app.button if button.label == label)


@pytest.fixture
def dashboard(monkeypatch):
    monkeypatch.setenv("BLDC_MODE", "cloud")
    monkeypatch.setenv("BLDC_ENABLE_HARDWARE", "0")
    app = AppTest.from_file(APP_PATH, default_timeout=40)
    app.session_state["screen"] = "dashboard"
    app.run()
    _clean(app)
    return app


def test_complete_sample_is_ready_for_independent_validation_and_pdf(dashboard):
    previous_revision = dashboard.session_state["dataset_revision"]
    dashboard.button(key="try_complete_demo").click().run()
    _clean(dashboard)
    frame = dashboard.session_state["dataset"]
    calibration = dashboard.session_state["calibration"]
    assert dashboard.session_state["dataset_revision"] > previous_revision
    assert frame.is_simulated.all()
    assert set(frame.session_id) == {"SIM-01", "SIM-02"}
    assert len(frame) >= 1000
    assert calibration["is_simulated"]
    assert calibration["sessions"] == ["SIM-01"]
    training = frame[(frame.session_id == "SIM-01") & frame.valid_flag & frame.is_steady_state]
    assert calibration["sample_count"] == len(training)
    assert calibration["model"].slope > 0
    assert "bench" not in dashboard.session_state

    for page in NAVIGATION:
        _navigate(dashboard, page)
        assert any("DEMO DATA" in item.value for item in dashboard.caption)
        assert not any(button.label in {"Hubungkan", "Mulai Uji Motor"} for button in dashboard.button)
        if page == "Evaluasi":
            metric = next(item for item in dashboard.metric if item.label == "Sampel validasi")
            assert int(metric.value) == int((frame.session_id == "SIM-02").sum())
            assert any("SIM-02" in item.value and "Sesi validasi" in item.value for item in dashboard.caption)
        if page == "Laporan":
            _label_button(dashboard, "Buat Laporan PDF").click().run()
            _clean(dashboard)
            artifact = dashboard.session_state["report_artifact"]
            assert artifact["pdf"].startswith(b"%PDF-")
            assert artifact["revision"] == dashboard.session_state["dataset_revision"]
            assert "SIM-01" in artifact["signature"] and "SIM-02" in artifact["signature"]


def test_power_only_scenario_removes_old_model_without_inventing_rpm(dashboard):
    dashboard.button(key="try_complete_demo").click().run()
    _clean(dashboard)
    assert dashboard.session_state["calibration"] is not None
    _navigate(dashboard, "Data Uji")
    dashboard.selectbox(key="sample_scenario").set_value("power_only").run()
    _clean(dashboard)
    dashboard.button(key="load_sample_scenario").click().run()
    _clean(dashboard)
    frame = dashboard.session_state["dataset"]
    assert frame.is_simulated.all()
    assert frame.rpm.isna().all()
    assert frame.power_w.notna().any()
    assert dashboard.session_state["calibration"] is None
    _navigate(dashboard, "Evaluasi")
    assert any("Kalibrasikan model" in item.value for item in dashboard.info)
    integration = next(table.value for table in dashboard.dataframe if "Energi (J)" in table.value.columns)
    manual, numpy_value = integration["Energi (J)"].tolist()
    assert manual > 0
    assert manual == pytest.approx(numpy_value)


def test_quality_sample_exposes_warnings_and_keeps_simulation_label(dashboard):
    _navigate(dashboard, "Data Uji")
    dashboard.selectbox(key="sample_scenario").set_value("quality").run()
    _clean(dashboard)
    dashboard.button(key="load_sample_scenario").click().run()
    _clean(dashboard)
    frame = dashboard.session_state["dataset"]
    assert frame.is_simulated.all()
    assert (~frame.valid_flag).any()
    assert not frame.duplicated(["session_id", "motor_id", "time_s"]).any()
    assert dashboard.warning
    warning_text = " ".join(item.value.lower() for item in dashboard.warning)
    assert any(word in warning_text for word in ["duplikat", "invalid", "gap", "tidak valid", "negatif"])
    _navigate(dashboard, "Ringkasan")
    assert any("DEMO DATA" in item.value for item in dashboard.caption)
    assert dashboard.warning
