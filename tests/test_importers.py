from io import StringIO
import numpy as np
import pandas as pd
import pytest
from adapters.csv_importer import read_csv, normalize_csv, infer_mapping
from adapters.ardupilot import import_ardupilot_csv
from adapters.simulator import generate_demo, MotorSimulator
from core.preprocessing import align_sources
from core.integration import integrate_power


def test_normal_csv_units_and_provenance():
    raw = read_csv(StringIO("time_s,throttle_command_pct,rpm,voltage_v,current_a\n0,10,1000,12,1\n1,20,2000,12,2\n"))
    data, warnings = normalize_csv(raw)
    assert data.power_w.tolist() == [12,24]
    assert not data.is_simulated.any()
    assert data.current_source.str.contains("CSV eksternal").all()


def test_ardupilot_esc_units_and_index_preservation():
    frame = pd.DataFrame({"TimeUS":[1000000,1500000],"Instance":[0,0],"RPM":[1200,1300],"Volt":[16,16],"Curr":[2,2]})
    data, warnings = import_ardupilot_csv(frame, message_type="ESC")
    assert data.time_s.tolist() == [1.,1.5]
    assert data.motor_id.tolist() == ["0","0"]
    assert data.current_source.str.contains("ESC").all()


def test_rcou_requires_operator_mapping_and_pwm_endpoints():
    frame = pd.DataFrame({"TimeUS":[0,1000000],"C1":[1100,1500]})
    data, warnings = import_ardupilot_csv(frame, message_type="RCOU")
    assert data.throttle_command_pct.isna().all()
    assert any("RCOU" in message for message in warnings)
    mapped, _ = import_ardupilot_csv(frame, message_type="RCOU",output_channel="C1",pwm_min=1000,pwm_max=2000)
    assert mapped.throttle_command_pct.tolist() == [10.,50.]


def test_battery_current_explicitly_not_per_motor():
    data, warnings = import_ardupilot_csv(pd.DataFrame({"TimeMS":[1000,2000],"Volt":[12,12],"Curr":[3,4]}), message_type="BAT")
    assert data.time_s.tolist() == [1,2]
    assert data.current_source.str.contains("seluruh sistem").all()
    assert any("bukan arus khusus" in warning for warning in warnings)


def test_alignment_preserves_physical_offset_and_tolerance():
    rpm = pd.DataFrame({"time_s":[10.,11.,12.],"rpm":[1000,2000,3000]})
    electric = pd.DataFrame({"time_s":[10.05,11.05,15.],"voltage_v":[12.,12.,12.],"current_a":[1.,2.,3.]})
    data, warnings = align_sources([rpm,electric], tolerance_s=0.1)
    assert data.time_s.min() == 10
    at_ten = data.loc[data.time_s == 10].iloc[0]
    assert at_ten.current_a == 1
    assert np.isnan(data.loc[data.time_s == 12,"current_a"].iloc[0])
    assert np.isnan(data.loc[data.time_s == 15,"rpm"].iloc[0])


def test_calendar_timestamps_do_not_reset_source_origin():
    first, _ = normalize_csv(pd.DataFrame({"timestamp":["2026-01-01T00:00:10Z","2026-01-01T00:00:11Z"],"rpm":[100,200]}))
    second, _ = normalize_csv(pd.DataFrame({"timestamp":["2026-01-01T00:00:11Z","2026-01-01T00:00:12Z"],"voltage_v":[12,12],"current_a":[1,2]}))
    assert second.time_s.iloc[0]-first.time_s.iloc[0] == 1
    aligned, _ = align_sources([first,second], tolerance_s=0.1)
    assert len(aligned) == 3
    assert np.isnan(aligned.current_a.iloc[0])


def test_simulation_reproducible_and_independent_sessions():
    first, second = generate_demo(42), generate_demo(42)
    pd.testing.assert_frame_equal(first,second)
    assert len(first) == 800
    assert first.session_id.nunique() == 2
    assert first.is_simulated.all()
    assert first.steady_state.any()
    assert first.current_source.str.contains("simulator").all()
    result = integrate_power(first)
    assert result.energy_j > 0


def test_simulator_energy_matches_batch_manual_integration():
    simulator = MotorSimulator(seed=5)
    data = pd.DataFrame([simulator.step(25,dt=0.1) for _ in range(100)])
    result = integrate_power(data)
    assert result.energy_j == pytest.approx(simulator.energy_j)


def test_empty_csv_rejected():
    with pytest.raises(ValueError):
        read_csv(StringIO("time_s,rpm\n"))


def test_alignment_never_revives_explicitly_invalid_rpm():
    rpm = pd.DataFrame({"time_s":[0,1],"rpm":[1000,2000],"throttle_command_pct":[10,20],"valid_flag":[False,True]})
    electric = pd.DataFrame({"time_s":[0,1],"voltage_v":[12,12],"current_a":[1,1],"valid_flag":[True,True]})
    data, _ = align_sources([rpm,electric], tolerance_s=0)
    assert not data.loc[0,"valid_flag"]
    assert np.isnan(data.loc[0,"rpm"])
    assert data.loc[1,"valid_flag"]
    assert data.loc[1,"rpm"] == 2000
    assert integrate_power(data).energy_j == 0


def test_csv_with_duplicate_headers_rejected_before_pandas_mangles_them():
    with pytest.raises(ValueError, match="duplikat"):
        read_csv(StringIO("time_s,rpm,rpm\n0,1000,2000\n1,1100,2200\n"))
    with pytest.raises(ValueError, match="duplikat"):
        read_csv(StringIO("time_s;rpm; rpm \n0;1000;2000\n1;1100;2200\n"))


def test_power_only_csv_retains_direct_measured_power():
    frame = read_csv(StringIO("time_s,power_w\n0,12\n1,12\n"))
    data, notes = normalize_csv(frame)
    assert data.power_w.tolist() == [12,12]
    assert integrate_power(data).energy_j == pytest.approx(12)
    assert any("langsung" in message for message in notes)
