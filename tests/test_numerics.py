import math
import numpy as np
import pandas as pd
import pytest
from core.regression import fit_linear, model_from_dict
from core.interpretation import engineering_interpretation
from core.integration import integrate_power
from core.evaluation import regression_metrics
from core.preprocessing import prepare_data


def test_manual_regression_known_coefficients_and_library():
    x = [0, 10, 25, 40, 75]
    y = [123*v-45 for v in x]
    result = fit_linear(x, y)
    assert result.slope == pytest.approx(123)
    assert result.intercept == pytest.approx(-45)
    assert result.slope == pytest.approx(result.numpy_slope)
    assert result.intercept == pytest.approx(result.numpy_intercept)
    np.testing.assert_allclose(result.predict(x), y)


def test_regression_noisy_data_matches_independent_numpy():
    rng = np.random.default_rng(75)
    x = np.linspace(5, 90, 30)
    y = 110*x-320+rng.normal(0, 35, len(x))
    result = fit_linear(x, y)
    independent = np.polyfit(x, y, 1)
    np.testing.assert_allclose([result.slope, result.intercept], independent, rtol=1e-11)


@pytest.mark.parametrize("x,y", [([], []), ([1],[2]), ([1,1],[2,3]), ([1,2],[2]), ([1,float('nan')],[2,3])])
def test_regression_invalid_data_rejected(x, y):
    with pytest.raises(ValueError):
        fit_linear(x,y)


def test_trapezoid_linear_analytic_nonuniform_and_numpy():
    # P(t)=2t+3, integral 0..4 = 28 J, irregular sampling.
    times = np.array([0.,0.15,0.7,1.1,2.0,4.0])
    result = integrate_power(pd.DataFrame({"time_s":times,"voltage_v":1.,"current_a":2*times+3}), max_gap_s=3)
    assert result.energy_j == pytest.approx(28)
    assert result.energy_wh == pytest.approx(28/3600)
    assert result.numpy_energy_j == pytest.approx(result.energy_j)
    assert result.samples.energy_j.iloc[-1] == pytest.approx(28)


def test_integrator_missing_sensor_and_gap_never_bridged():
    frame = pd.DataFrame({"time_s":[0.,1.,2.,3.,12.,13.],"voltage_v":[10.]*6,"current_a":[1.,1.,np.nan,1.,1.,1.]})
    result = integrate_power(frame, max_gap_s=2)
    assert result.energy_j == pytest.approx(20)
    assert result.intervals.included.tolist() == [True,False,False,False,True]
    assert result.warnings


def test_energy_is_not_integrated_across_session_or_motor_boundaries():
    frame = pd.DataFrame({"time_s":[0,1,0,1],"power_w":[10,10,20,20],"session_id":["A","A","B","B"],"motor_id":["1"]*4})
    result = integrate_power(frame)
    assert result.energy_j == pytest.approx(30)
    assert result.samples.groupby("session_id").energy_j.max().to_dict() == {"A":10,"B":20}


def test_duplicate_unsorted_and_invalid_sensor_cleaning():
    frame = pd.DataFrame({"time_s":[2,0,1,1,"bad"],"rpm":[100,0,50,55,90],"throttle_command_pct":[20,0,10,10,20],"voltage_v":[12,12,12,-3,12],"current_a":[1]*5})
    clean, warnings = prepare_data(frame)
    assert clean.time_s.tolist() == [0,1,2]
    assert clean.rpm.tolist() == [0,55,100]
    assert math.isnan(clean.loc[1,"voltage_v"])
    assert any("duplikat" in warning for warning in warnings)
    assert any("tidak berurutan" in warning for warning in warnings)


def test_constant_response_r_squared_is_undefined():
    metrics = regression_metrics([10,10,10], [10,10,10])
    assert metrics["rmse"] == 0
    assert metrics["mae"] == 0
    assert metrics["r_squared"] is None


def test_evaluation_residual_sign_and_errors():
    result = regression_metrics([2,5,8], [1,6,6])
    assert result["rmse"] == pytest.approx(math.sqrt(2))
    assert result["mae"] == pytest.approx(4/3)
    assert result["residuals"].tolist() == [1,-1,2]


def test_battery_system_power_is_never_summed_once_per_motor():
    frame = pd.DataFrame({"time_s":[0,1,0,1],"voltage_v":[12]*4,"current_a":[1]*4,
                          "session_id":["A"]*4,"motor_id":["M1","M1","M2","M2"],
                          "current_source":["BAT battery monitor (seluruh sistem)"]*4})
    result = integrate_power(frame)
    assert result.energy_j == 0  # attribution is ambiguous; never fabricate 24 J
    assert not result.intervals.included.any()
    assert any("diulang pada beberapa motor" in message for message in result.warnings)
    # One explicitly identified system stream can be integrated normally.
    system = frame.iloc[:2].copy()
    system["motor_id"] = "SYSTEM"
    assert integrate_power(system).energy_j == pytest.approx(12)


def test_steady_state_resets_at_gap_and_test_id_change():
    times = [0,0.5,1,1.5,10,10.5,11,11.5,12,12.5,13]
    frame = pd.DataFrame({"time_s":times,"rpm":[1000]*len(times),"throttle_command_pct":[25]*len(times),
                          "test_id":["T1"]*8+["T2"]*3})
    data, _ = prepare_data(frame)
    assert data.loc[data.time_s.eq(1),"steady_state"].iloc[0]
    assert not data.loc[data.time_s.eq(10),"steady_state"].iloc[0]
    assert not data.loc[data.time_s.eq(10.5),"steady_state"].iloc[0]
    assert data.loc[data.time_s.eq(11),"steady_state"].iloc[0]
    assert not data.loc[data.time_s.eq(12),"steady_state"].iloc[0]
    assert not data.loc[data.time_s.eq(12.5),"steady_state"].iloc[0]
    assert data.loc[data.time_s.eq(13),"steady_state"].iloc[0]


def test_direct_power_sensor_survives_normalization_with_missing_voltage_current():
    data, notes = prepare_data(pd.DataFrame({"time_s":[0,1],"power_w":[12,12]}))
    result = integrate_power(data)
    assert result.energy_j == pytest.approx(12)
    assert any("langsung" in message for message in notes + result.warnings)


def test_model_json_round_trip_preserves_predictions_and_statistics():
    import json
    model = fit_linear([10,20,40,70], [900,2050,4350,7850])
    payload = json.loads(json.dumps(model.to_dict(), allow_nan=False))
    restored = model_from_dict(payload)
    assert restored.to_dict() == model.to_dict()
    np.testing.assert_allclose(restored.predict([15,35]), model.predict([15,35]))


@pytest.mark.parametrize("field,value", [
    ("slope",float("nan")), ("intercept",float("inf")), ("numpy_slope",float("-inf")),
    ("sample_count",True), ("sample_count",1), ("sample_count",2.5), ("sample_count","4"),
    ("x_min",-1), ("x_min",100), ("x_max",101), ("x_max",5), ("slope","110"),
    ("sums",[]), ("sums",{"n":4}),
])
def test_model_json_rejects_invalid_schema_and_ranges(field, value):
    payload = fit_linear([10,20,40,70], [900,2050,4350,7850]).to_dict()
    payload[field] = value
    with pytest.raises(ValueError):
        model_from_dict(payload)


@pytest.mark.parametrize("field,value", [
    ("n",5), ("sum_x",999), ("sum_y",float("nan")), ("sxx",0),
    ("sxy",float("inf")), ("mean_x",90), ("sum_xy",1),
])
def test_model_json_rejects_inconsistent_or_nonfinite_statistics(field, value):
    payload = fit_linear([10,20,40,70], [900,2050,4350,7850]).to_dict()
    payload["sums"][field] = value
    with pytest.raises(ValueError):
        model_from_dict(payload)


def test_model_loader_rejects_envelope_and_requires_inner_model():
    model = fit_linear([10,20,30], [1000,2000,3000])
    with pytest.raises(ValueError):
        model_from_dict({"model":model.to_dict(), "metadata":{}})
    with pytest.raises(ValueError):
        model_from_dict(None)


def test_interpretation_does_not_use_invalid_outlier_sensor_values():
    frame = pd.DataFrame({"time_s":[0,1,2,3],"throttle_command_pct":[10,20,30,100],
                          "rpm":[1000,2000,3000,-100000],"voltage_v":[12,12,12,-1000],
                          "current_a":[1,2,3,100000],"valid_flag":[True,True,True,False]})
    findings = engineering_interpretation(frame)
    assert any("1 sampel" in finding and "invalid" in finding for finding in findings)
    assert any("Korelasi throttle–RPM sebesar 1.000" in finding for finding in findings)
    assert not any("-1000.00" in finding or "-100000" in finding for finding in findings)


def test_interpretation_stops_when_no_valid_samples_remain():
    frame = pd.DataFrame({"valid_flag":[False],"rpm":[1000],"throttle_command_pct":[10]})
    findings = engineering_interpretation(frame)
    assert any("Tidak ada sampel valid" in finding for finding in findings)
    assert not any("Korelasi" in finding for finding in findings)
