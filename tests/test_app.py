"""Exercise real Streamlit reruns, widgets and session isolation without hardware."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"
MENU = ["Ringkasan", "Data Uji", "Perhitungan", "Grafik", "Evaluasi", "Interpretasi", "Laporan"]
NAV_KEYS = {"nav_ringkasan", "nav_data", "nav_compute", "nav_charts", "nav_evaluation", "nav_interpretation", "nav_report"}


def _assert_clean(app):
    assert not app.exception, "\n".join(item.message for item in app.exception)


def _button(app, label):
    return next(button for button in app.button if button.label == label)


def _navigation_buttons(app):
    return [button for button in app.sidebar.button if button.key in NAV_KEYS]


def _assert_navigation(app, page):
    assert [button.label for button in _navigation_buttons(app)] == MENU
    assert app.session_state["page"] == page


def _navigate(app, page):
    next(button for button in _navigation_buttons(app) if button.label == page).click().run()
    _assert_clean(app)
    _assert_navigation(app, page)
    return app


def _calibrate(app):
    _navigate(app, "Perhitungan")
    _button(app, "Hitung & Simpan Model").click().run()
    _assert_clean(app)
    assert app.session_state["calibration"] is not None
    return app.session_state["calibration"]


@pytest.fixture
def dashboard(monkeypatch):
    monkeypatch.setenv("BLDC_MODE", "cloud")
    monkeypatch.setenv("BLDC_ENABLE_HARDWARE", "0")
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.session_state["screen"] = "dashboard"
    app.run()
    _assert_clean(app)
    return app


def test_landing_launches_real_dashboard(monkeypatch):
    monkeypatch.setenv("BLDC_MODE", "cloud")
    monkeypatch.setenv("BLDC_ENABLE_HARDWARE", "0")
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.query_params["view"]="welcome"
    app.run()
    _assert_clean(app)
    assert app.session_state["screen"] == "welcome"
    assert any("DEMO DATA" in item.value for item in app.warning)
    _button(app, "Buka Dashboard  ↗").click().run()
    _assert_clean(app)
    assert app.session_state["screen"] == "dashboard"
    _assert_navigation(app, "Ringkasan")
    assert len(app.session_state["dataset"]) > 0


def test_standalone_opens_dashboard_by_default(monkeypatch):
    monkeypatch.setenv("BLDC_MODE","cloud")
    monkeypatch.setenv("BLDC_ENABLE_HARDWARE","0")
    app=AppTest.from_file(APP_PATH,default_timeout=30).run()
    _assert_clean(app)
    assert app.session_state["screen"]=="dashboard"
    _assert_navigation(app, "Ringkasan")
    _button(app,"Halaman pengenalan").click().run()
    _assert_clean(app)
    assert app.session_state["screen"]=="welcome"
    assert app.query_params["view"]==["welcome"] or app.query_params["view"]=="welcome"


def test_all_seven_pages_render_demo_and_hide_physical_controls(dashboard):
    expected = {
        "Ringkasan": "Ringkasan",
        "Data Uji": "Impor CSV",
        "Perhitungan": "Regresi RPM",
        "Evaluasi": "Evaluasi regresi",
    }
    for page in MENU:
        _navigate(dashboard, page)
        assert any("DEMO DATA" in item.value for item in dashboard.caption)
        if page in expected:
            assert expected[page] in [tab.label for tab in dashboard.tabs]
        assert not any(button.label in {"Hubungkan", "Mulai Uji Motor"} for button in dashboard.button)
    assert "bench" not in dashboard.session_state


def test_calibration_uses_steady_state_and_disjoint_validation(dashboard):
    calibration = _calibrate(dashboard)
    frame = dashboard.session_state["dataset"]
    assert calibration["sessions"] == ["DEMO-01"]
    assert calibration["sample_count"] > 2
    training = frame[(frame.session_id == "DEMO-01") & frame.is_steady_state & frame.valid_flag]
    assert calibration["sample_count"] == len(training)
    model = calibration["model"]
    assert model.slope > 0
    assert model.slope == pytest.approx(model.numpy_slope)
    _navigate(dashboard, "Evaluasi")
    metrics = {metric.label: metric.value for metric in dashboard.metric}
    assert "RMSE" in metrics and "MAE" in metrics and "R²" in metrics
    assert int(metrics["Sampel validasi"]) == int((frame.session_id == "DEMO-02").sum())
    assert any("DEMO-02" in caption.value and "Sesi validasi" in caption.value for caption in dashboard.caption)


def test_visualization_can_render_all_eight_calibrated_charts(dashboard):
    _calibrate(dashboard)
    _navigate(dashboard, "Grafik")
    chooser = next(item for item in dashboard.multiselect if item.label == "Grafik yang ditampilkan")
    chooser.set_value(chooser.options).run()
    _assert_clean(dashboard)
    assert len(dashboard.get("plotly_chart")) == 8
    assert len(dashboard.dataframe) >= 1


def test_report_generation_includes_actual_dataset_and_model(dashboard):
    _calibrate(dashboard)
    _navigate(dashboard, "Laporan")
    next(item for item in dashboard.text_input if item.label == "Nama peneliti / operator").set_value("Penguji otomatis")
    _button(dashboard, "Buat Laporan PDF").click().run()
    _assert_clean(dashboard)
    artifact = dashboard.session_state["report_artifact"]
    assert artifact["pdf"].startswith(b"%PDF-")
    assert artifact["revision"] == dashboard.session_state["dataset_revision"]
    assert "DEMO-01" in artifact["signature"]
    assert "DEMO-02" in artifact["signature"]
    assert any("siap diunduh" in item.value for item in dashboard.success)
    sessions = next(item for item in dashboard.multiselect if item.label == "Sesi eksperimen")
    sessions.set_value(["DEMO-01"]).run()
    _assert_clean(dashboard)
    assert any("Susun ulang laporan" in item.value for item in dashboard.info)


def test_empty_session_filters_are_safe_on_all_pages(dashboard):
    sessions = next(item for item in dashboard.multiselect if item.label == "Sesi eksperimen")
    sessions.set_value([]).run()
    _assert_clean(dashboard)
    for page in MENU:
        _navigate(dashboard, page)
        assert any("Belum ada data pada pilihan ini" in item.value for item in dashboard.info)


def test_cloud_history_and_calibration_are_private_to_each_visitor(dashboard):
    _calibrate(dashboard)
    _navigate(dashboard, "Data Uji")
    _button(dashboard, "Simpan ke riwayat eksperimen").click().run()
    _assert_clean(dashboard)
    assert len(dashboard.session_state["history"]) == 1
    another = AppTest.from_file(APP_PATH, default_timeout=30)
    another.session_state["screen"] = "dashboard"
    another.run()
    _assert_clean(another)
    assert another.session_state["history"] == {}
    assert another.session_state["calibration"] is None
    assert "bench" not in another.session_state


def test_integration_gap_persists_between_pages_and_keeps_results_consistent(dashboard):
    _navigate(dashboard,"Perhitungan")
    gap=next(item for item in dashboard.number_input if item.label=="Gap maksimum yang boleh diintegrasikan (s)")
    gap.set_value(0.05).run()
    _assert_clean(dashboard)
    assert dashboard.session_state["integration_gap_s"]==0.05
    _navigate(dashboard,"Ringkasan")
    assert any("Tidak ada interval listrik valid" in item.value for item in dashboard.warning)
    _navigate(dashboard,"Evaluasi")
    assert dashboard.session_state["integration_gap_s"]==0.05
    table=dashboard.dataframe[0].value
    assert table["Energi (J)"].tolist()==[0.0,0.0]
    _navigate(dashboard,"Perhitungan")
    gap=next(item for item in dashboard.number_input if item.label=="Gap maksimum yang boleh diintegrasikan (s)")
    assert gap.value==0.05


def test_report_becomes_stale_when_reference_or_model_changes(dashboard):
    _calibrate(dashboard)
    _navigate(dashboard, "Laporan")
    _button(dashboard, "Buat Laporan PDF").click().run()
    _assert_clean(dashboard)
    original_signature = dashboard.session_state["report_artifact"]["calculation_signature"]
    dashboard.session_state["reference_energy_j"] = 200.0
    dashboard.run()
    _assert_clean(dashboard)
    assert any("Susun ulang laporan" in item.value for item in dashboard.info)
    _button(dashboard, "Buat Laporan PDF").click().run()
    _assert_clean(dashboard)
    updated_signature = dashboard.session_state["report_artifact"]["calculation_signature"]
    assert original_signature != updated_signature
    assert not any("Susun ulang laporan" in item.value for item in dashboard.info)
    _navigate(dashboard, "Perhitungan")
    training = next(item for item in dashboard.multiselect if item.label == "Sesi kalibrasi (steady-state)")
    training.set_value(["DEMO-02"])
    _button(dashboard, "Hitung & Simpan Model").click().run()
    _assert_clean(dashboard)
    assert dashboard.session_state["calibration"]["sessions"] == ["DEMO-02"]
    _navigate(dashboard, "Laporan")
    assert any("Susun ulang laporan" in item.value for item in dashboard.info)


def test_ringkasan_exposes_indonesian_tabs_and_data_source_choices(dashboard):
    _assert_navigation(dashboard, "Ringkasan")
    assert [tab.label for tab in dashboard.tabs] == ["Ringkasan", "Simulasi Motor", "Uji Motor Lokal"]
    source = next(item for item in dashboard.selectbox if item.label == "Sumber data")
    assert source.options == ["Data Demo", "Unggah CSV", "Telemetri Lokal"]
    labels = [button.label for button in dashboard.button]
    assert "Mulai Simulasi" in labels
    assert "Hentikan Simulasi" in labels


def test_quickstart_navigation_preserves_active_data_and_calibration(dashboard):
    import pandas as pd

    _calibrate(dashboard)
    dataset_before = dashboard.session_state["dataset"].copy(deep=True)
    revision_before = dashboard.session_state["dataset_revision"]
    calibration_before = dashboard.session_state["calibration"]
    model_before = calibration_before["model"].to_dict()
    training_sessions = list(calibration_before["sessions"])
    source_before = dashboard.session_state["source"]
    for button_label, target in [
        ("Buka Data Uji", "Data Uji"),
        ("Buka Perhitungan", "Perhitungan"),
        ("Buka Grafik", "Grafik"),
        ("Buka Laporan", "Laporan"),
    ]:
        _navigate(dashboard, "Ringkasan")
        _button(dashboard, button_label).click().run()
        _assert_clean(dashboard)
        _assert_navigation(dashboard, target)
        assert dashboard.session_state["dataset_revision"] == revision_before
        assert dashboard.session_state["source"] == source_before
        pd.testing.assert_frame_equal(dashboard.session_state["dataset"], dataset_before)
        current_calibration = dashboard.session_state["calibration"]
        assert current_calibration["model"].to_dict() == model_before
        assert current_calibration["sessions"] == training_sessions


def test_legacy_session_navigation_migrates_to_indonesian_page(monkeypatch):
    monkeypatch.setenv("BLDC_MODE", "cloud")
    monkeypatch.setenv("BLDC_ENABLE_HARDWARE", "0")
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.session_state["screen"] = "dashboard"
    app.session_state["page"] = "Numerical Computation"
    app.run()
    _assert_clean(app)
    _assert_navigation(app, "Perhitungan")
    _button(app, "Hitung & Simpan Model").click().run()
    _assert_clean(app)
    assert app.session_state["calibration"] is not None
    assert app.session_state["calibration"]["sessions"] == ["DEMO-01"]


def test_header_menu_search_preserves_data_and_calibrated_model(dashboard):
    import pandas as pd

    calibration = _calibrate(dashboard)
    dataset_before = dashboard.session_state["dataset"].copy(deep=True)
    model_before = calibration["model"].to_dict()
    sessions_before = list(calibration["sessions"])
    revision_before = dashboard.session_state["dataset_revision"]
    for destination in ["Grafik", "Laporan", "Perhitungan"]:
        search = next(item for item in dashboard.selectbox if item.label == "Cari menu")
        search.set_value(destination).run()
        _assert_clean(dashboard)
        _assert_navigation(dashboard, destination)
        assert next(item for item in dashboard.selectbox if item.label == "Cari menu").value is None
        pd.testing.assert_frame_equal(dashboard.session_state["dataset"], dataset_before)
        assert dashboard.session_state["dataset_revision"] == revision_before
        assert dashboard.session_state["calibration"]["model"].to_dict() == model_before
        assert dashboard.session_state["calibration"]["sessions"] == sessions_before


def test_navigation_and_filters_never_connect_or_actuate_local_motor(dashboard, monkeypatch):
    from backend.config import AppConfig
    from backend.interface import MavlinkTransport

    calls = []

    def blocked_hardware_call(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Perubahan tampilan tidak boleh menghubungkan atau menyalakan motor.")

    # Enable the local UI gates while intercepting the transport before any
    # connection can be attempted. Navigation must still require explicit
    # operator actions for every hardware operation.
    config = AppConfig(mode="local", hardware_enabled=True, sitl_qualified=True, bind_address="127.0.0.1")
    monkeypatch.setattr(AppConfig, "from_env", classmethod(lambda cls: config))
    monkeypatch.setattr(MavlinkTransport, "connect", blocked_hardware_call)
    monkeypatch.setattr(MavlinkTransport, "motor_test", blocked_hardware_call)
    dashboard.run()
    _assert_clean(dashboard)
    search = next(item for item in dashboard.selectbox if item.label == "Cari menu")
    search.set_value("Grafik").run()
    _assert_clean(dashboard)
    _navigate(dashboard, "Ringkasan")
    response = next(item for item in dashboard.selectbox if item.label == "Kondisi respons")
    response.set_value("Steady-state").run()
    _assert_clean(dashboard)
    assert calls == []
    assert dashboard.session_state["bench"].snapshot()["state"] == "DISCONNECTED"
    assert dashboard.session_state["bench"].data_frame().empty
