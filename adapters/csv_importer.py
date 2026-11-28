"""CSV terstruktur dan ekspor ArduPilot ESC/RCOU/BAT."""
import re
import csv
from io import StringIO
from pathlib import Path
import numpy as np
import pandas as pd
from core.preprocessing import prepare_data

ALIASES = {
    "time_s": ["time_s", "time", "time_sec", "seconds", "TimeUS", "TimeMS", "timestamp", "timestamp_utc", "Time"],
    "throttle_command_pct": ["throttle_command_pct", "throttle_pct", "throttle", "command_pct", "throttle_percent"],
    "rpm": ["rpm", "RPM", "Rpm", "rpm1", "ESC.RPM"],
    "voltage_v": ["voltage_v", "voltage", "Volt", "Voltage", "BAT.Volt", "ESC.Volt"],
    "current_a": ["current_a", "current", "Curr", "Current", "BAT.Curr", "ESC.Curr"],
    "power_w": ["power_w", "power", "watts"],
    "motor_id": ["motor_id", "Instance", "instance", "ESC.Instance", "esc_index"],
    "session_id": ["session_id", "Session", "session"],
    "test_id": ["test_id", "Test", "test"],
    "test_type": ["test_type"], "source": ["source"], "is_simulated": ["is_simulated"],
    "timestamp_utc": ["timestamp_utc"], "valid_flag": ["valid_flag"],
    "voltage_source": ["voltage_source"], "current_source": ["current_source"],
}


def _key(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def read_csv(source):
    try:
        if isinstance(source, (str, Path)):
            content = Path(source).read_text(encoding="utf-8-sig")
        elif isinstance(source, bytes):
            content = source.decode("utf-8-sig")
        else:
            position = source.tell() if hasattr(source, "tell") else None
            content = source.read()
            if position is not None and hasattr(source, "seek"):
                source.seek(position)
            if isinstance(content, bytes):
                content = content.decode("utf-8-sig")
        content = content.lstrip("\ufeff")
        if not content.strip():
            raise ValueError("CSV kosong.")
        try:
            dialect = csv.Sniffer().sniff(content[:8192], delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            first = content.splitlines()[0]
            delimiter = max(",;\t|", key=lambda value: first.count(value))
        raw_header = next(csv.reader(StringIO(content), delimiter=delimiter))
        normalized_header = [field.strip() for field in raw_header]
        if len(normalized_header) != len(set(normalized_header)):
            raise ValueError("Nama kolom CSV harus unik; header duplikat terdeteksi sebelum parsing.")
        data = pd.read_csv(StringIO(content), sep=delimiter, engine="python", on_bad_lines="error")
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"CSV tidak dapat dibaca: {exc}") from exc
    data.columns = [str(c).strip() for c in data.columns]
    if data.empty:
        raise ValueError("CSV tidak berisi baris data.")
    if data.columns.duplicated().any():
        raise ValueError("Nama kolom CSV harus unik.")
    return data


def infer_mapping(frame):
    columns = {_key(c): c for c in frame.columns}
    mapping = {}
    for target, names in ALIASES.items():
        for name in names:
            if _key(name) in columns:
                mapping[target] = columns[_key(name)]
                break
    # Wide exports such as ESC[0].RPM / ESC_0_RPM.
    for target, suffix in (("rpm", "rpm"), ("voltage_v", "volt"), ("current_a", "curr")):
        if target not in mapping:
            found = [c for c in frame if re.search(r"esc.*"+suffix+r"(?:age|ent)?$", _key(c))]
            if len(found) == 1:
                mapping[target] = found[0]
    return mapping


def normalize_csv(frame, mapping=None, session_id="imported", motor_id="1", source="CSV",
                  pwm_min=None, pwm_max=None, output_channel=None, current_source=None,
                  time_unit=None, timestamp_offset_s=0.0, **kwargs):
    """Mapping canonical->CSV. PWM conversion requires explicit endpoint configuration.

    ESC Instance is preserved as supplied: zero-based ESC index is not silently
    equated with the one-based ArduCopter motor-test sequence number.
    """
    if frame.empty:
        raise ValueError("CSV kosong.")
    mapping = infer_mapping(frame) if mapping is None else {k: v for k, v in mapping.items() if v and v in frame}
    warnings = []
    result = pd.DataFrame(index=frame.index)
    for canonical, original in mapping.items():
        if original in frame:
            result[canonical] = frame[original]
    if "time_s" not in result:
        raise ValueError("Kolom waktu belum dipetakan. Pilih timestamp, time_s, TimeUS, atau TimeMS.")
    time_name = mapping.get("time_s", "time_s")
    numeric = pd.to_numeric(result.time_s, errors="coerce")
    if numeric.notna().sum() == 0:
        timestamps = pd.to_datetime(result.time_s, errors="coerce", utc=True)
        result["timestamp_utc"] = timestamps.astype(str)
        result["time_s"] = timestamps.map(lambda value: value.timestamp() if pd.notna(value) else np.nan)
        warnings.append("Timestamp kalender dipertahankan pada clock UTC absolut (detik Unix); tidak di-reset per sumber.")
    else:
        unit = time_unit or ("us" if "timeus" in _key(time_name) else "ms" if "timems" in _key(time_name) else "s")
        if unit not in ("s", "ms", "us"):
            raise ValueError("Satuan waktu harus s, ms, atau us.")
        result["time_s"] = numeric / {"s": 1, "ms": 1e3, "us": 1e6}[unit]
    result["time_s"] += float(timestamp_offset_s)
    if "session_id" not in result:
        result["session_id"] = session_id
    if "motor_id" not in result:
        result["motor_id"] = str(motor_id)
    if "source" not in result:
        result["source"] = source
    if "is_simulated" not in result:
        result["is_simulated"] = False
    if "test_type" not in result:
        result["test_type"] = "experiment"
    # Operator must explicitly select a physical output and PWM endpoints.
    channel = str(output_channel) if output_channel else None
    if channel and channel not in frame:
        candidates = [c for c in frame if _key(c) in (_key(channel), "rcou"+_key(channel))]
        channel = candidates[0] if len(candidates) == 1 else None
    if channel and pwm_min is not None and pwm_max is not None:
        if not np.isfinite([pwm_min, pwm_max]).all() or pwm_max <= pwm_min:
            raise ValueError("Mapping PWM memerlukan nilai minimum dan maksimum yang valid serta berbeda.")
        result["throttle_command_pct"] = (pd.to_numeric(frame[channel], errors="coerce")-pwm_min)/(pwm_max-pwm_min)*100
        result["throttle_source"] = f"RCOU {channel}; PWM {pwm_min:g}–{pwm_max:g} µs; konfigurasi operator"
        warnings.append("Persentase RCOU merupakan normalisasi endpoint PWM yang dikonfirmasi operator, bukan pengukuran duty cycle ESC atau throttle internal firmware.")
    elif any(re.search(r"(?:rcou.*c\d+|^c\d+)$", _key(c)) for c in frame):
        warnings.append("RCOU terdeteksi. Pilih output_channel serta pwm_min/pwm_max sesuai konfigurasi; RCOU tidak dikonversi menjadi throttle secara otomatis.")
    # If throttle was mapped to a PWM-looking column, reject silent interpretation.
    throttle_field = mapping.get("throttle_command_pct", "")
    if throttle_field and re.search(r"(?:rcou.*c\d+|^c\d+)$", _key(throttle_field)) and not (channel and pwm_min is not None and pwm_max is not None):
        result["throttle_command_pct"] = np.nan
        warnings.append("Mapping throttle menunjuk PWM RCOU; normalisasi ditunda sampai endpoint PWM dikonfigurasi.")
    type_field = next((c for c in frame if _key(c) in ("type", "messagetype", "mavpackettype", "message")), None)
    types = set(frame[type_field].astype(str).str.upper()) if type_field else set()
    for target, provenance in (("voltage_v", "voltage_source"), ("current_a", "current_source")):
        if provenance in result:
            continue
        original = mapping.get(target, "")
        kind = "ESC" if "esc" in _key(original) or types == {"ESC"} else "BAT battery monitor (seluruh sistem)" if "bat" in _key(original) or types == {"BAT"} else "CSV eksternal; konfirmasi sensor"
        result[provenance] = current_source if target == "current_a" and current_source else f"{kind}: {original or 'tidak tersedia'}"
    if any("bat" in str(v).lower() for v in result.current_source):
        warnings.append("Arus BAT adalah arus battery monitor sistem, bukan arus khusus motor/ESC. Beban lain dapat termasuk di dalamnya.")
    if "Instance" in frame or any("instance" in _key(c) for c in frame):
        warnings.append("ESC Instance dipertahankan sesuai CSV; verifikasi mapping index ESC terhadap nomor motor dan kanal output sebelum perbandingan.")
    prepared, notes = prepare_data(result)
    return prepared, list(dict.fromkeys(warnings+notes))
