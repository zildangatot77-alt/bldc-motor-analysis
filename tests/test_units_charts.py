import math
import pandas as pd
import pytest
from adapters.csv_importer import normalize_csv
from adapters.units import convert_units
from components.charts import time_chart,regression_chart
from core.integration import integrate_power


def test_millivolts_milliamps_and_electrical_rpm_have_explicit_conversion():
    raw=pd.DataFrame({"t":[0,1],"v":[12000,12000],"i":[2000,2000],"speed":[7000,7000]})
    mapping={"time_s":"t","voltage_v":"v","current_a":"i","rpm":"speed"}
    converted,metadata=convert_units(raw,mapping,"mV","mA","eRPM listrik",7)
    frame,_=normalize_csv(converted,mapping)
    assert frame.rpm.tolist()==[1000,1000]
    assert integrate_power(frame).energy_j==pytest.approx(24)
    assert metadata["rpm_pole_pairs"]==7
    assert raw.v.iloc[0]==12000


def test_angular_velocity_is_converted_to_mechanical_rpm():
    converted,_=convert_units(pd.DataFrame({"speed":[2*math.pi]}),{"rpm":"speed"},rpm_unit="rad/s mekanik")
    assert converted.speed.iloc[0]==pytest.approx(60)


@pytest.mark.parametrize("poles",[None,0,-1,True,7.5])
def test_electrical_rpm_cannot_be_converted_with_unknown_motor_poles(poles):
    with pytest.raises(ValueError): convert_units(pd.DataFrame({"rpm":[7000]}),{"rpm":"rpm"},rpm_unit="eRPM listrik",pole_pairs=poles)


def test_invalid_sensor_samples_do_not_become_chart_measurements():
    frame=pd.DataFrame({"time_s":[0,1,2],"session_id":["S"]*3,"motor_id":["1"]*3,"rpm":[100,99999,300],"throttle_command_pct":[10,20,30],"valid_flag":[True,False,True]})
    time=time_chart(frame,"rpm","RPM")
    assert pd.isna(time.data[0].y[1])
    scatter=regression_chart(frame)
    assert list(scatter.data[0].y)==[100,300]
