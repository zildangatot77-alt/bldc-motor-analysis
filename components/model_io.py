"""Portable model metadata, validated before use in a live or offline session."""
from datetime import datetime
import json
import math
from core.regression import model_from_dict


def calibration_from_json(contents,revision=0):
    if len(contents)>1024*1024:
        raise ValueError("File model melampaui batas 1 MB.")
    try:
        payload=json.loads(contents)
    except (json.JSONDecodeError,UnicodeDecodeError) as exc:
        raise ValueError("File model harus berupa JSON UTF-8 yang valid.") from exc
    if not isinstance(payload,dict) or payload.get("schema_version")!=1:
        raise ValueError("Format model tidak dikenal; gunakan ekspor JSON PrototypePerformance versi 1.")
    model=model_from_dict(payload.get("model"))
    meta=payload.get("metadata")
    if not isinstance(meta,dict): raise ValueError("Metadata kalibrasi wajib tersedia.")
    if not isinstance(meta.get("sessions"),list) or not meta["sessions"] or not all(isinstance(v,str) and v.strip() for v in meta["sessions"]):
        raise ValueError("Identitas sesi kalibrasi harus berupa daftar teks tidak kosong.")
    if not isinstance(meta.get("motor_id"),str) or not meta["motor_id"].strip():
        raise ValueError("Motor ID kalibrasi wajib tersedia.")
    if type(meta.get("is_simulated")) is not bool:
        raise ValueError("Status simulasi model harus dinyatakan secara eksplisit.")
    if type(meta.get("sample_count")) is not int or meta["sample_count"]!=model.sample_count:
        raise ValueError("Jumlah sampel pada metadata dan model tidak sesuai.")
    try:
        for key,expected in [("throttle_min",model.x_min),("throttle_max",model.x_max)]:
            if not math.isclose(float(meta[key]),expected,abs_tol=1e-9):
                raise ValueError("Rentang throttle pada metadata dan model tidak sesuai.")
        date=datetime.fromisoformat(meta["created_at"])
        if date.tzinfo is None: raise ValueError("Timestamp kalibrasi harus memiliki zona waktu.")
    except (TypeError,KeyError) as exc:
        raise ValueError("Rentang throttle dan timestamp kalibrasi harus valid.") from exc
    return {**meta,"model":model,"revision":revision,"imported":True}
