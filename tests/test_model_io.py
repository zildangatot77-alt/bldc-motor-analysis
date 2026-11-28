import json
import pytest
from core.regression import fit_linear
from components.model_io import calibration_from_json


def payload():
    model=fit_linear([10,20,30],[1000,2200,3400])
    return {"schema_version":1,"model":model.to_dict(),"metadata":{"sessions":["CAL-01"],"motor_id":"1","sample_count":3,"throttle_min":10.,"throttle_max":30.,"is_simulated":True,"created_at":"2026-11-16T09:00:00+00:00"}}


def test_portable_calibration_preserves_provenance():
    result=calibration_from_json(json.dumps(payload()),revision=7)
    assert result["model"].predict([20])[0]==pytest.approx(2200)
    assert result["sessions"]==["CAL-01"]
    assert result["is_simulated"] is True
    assert result["revision"]==7


@pytest.mark.parametrize("key,value",[("sessions",[]),("is_simulated","false"),("sample_count",9),("throttle_max",99),("created_at","2026-11-16"),("motor_id",None)])
def test_model_metadata_inconsistencies_are_rejected(key,value):
    data=payload()
    data["metadata"][key]=value
    with pytest.raises(ValueError): calibration_from_json(json.dumps(data))


def test_model_unknown_schema_and_oversized_payload_are_rejected():
    with pytest.raises(ValueError): calibration_from_json('{"schema_version":2}')
    with pytest.raises(ValueError): calibration_from_json("x"*(1024*1024+1))
