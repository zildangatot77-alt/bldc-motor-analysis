"""Normalisasi kualitas, steady state, dan penyelarasan timestamp."""
import numpy as np
import pandas as pd

NUMERIC_COLUMNS = ("time_s", "throttle_command_pct", "rpm", "voltage_v", "current_a", "power_w")
DEFAULTS = {"motor_id": "1", "session_id": "imported", "test_type": "experiment", "source": "CSV",
            "is_simulated": False, "voltage_source": "tidak diketahui", "current_source": "tidak diketahui"}


def parse_bool(values):
    return values.map(lambda v: v if isinstance(v, bool) else str(v).strip().lower() in ("true", "1", "yes", "ya"))


def prepare_data(frame, steady_gap_s=2.0, settling_time_s=1.0):
    data = frame.copy()
    warnings = []
    if data.empty:
        raise ValueError("Dataset kosong; tidak ada sampel untuk diproses.")
    if "time_s" not in data:
        raise ValueError("Kolom waktu time_s wajib tersedia.")
    for field, default in DEFAULTS.items():
        if field not in data:
            data[field] = default
        else:
            data[field] = data[field].where(data[field].notna(), default)
    for field in NUMERIC_COLUMNS:
        if field not in data:
            data[field] = np.nan
        data[field] = pd.to_numeric(data[field], errors="coerce").replace([np.inf, -np.inf], np.nan)
    bad_time = data.time_s.isna()
    if bad_time.any():
        warnings.append(f"{int(bad_time.sum())} sampel dengan timestamp invalid dihapus.")
        data = data.loc[~bad_time].copy()
    if data.empty:
        raise ValueError("Tidak ada timestamp valid setelah pemeriksaan data.")
    for field in ("motor_id", "session_id"):
        data[field] = data[field].astype(str)
    keys = ["session_id", "motor_id"]
    if any(not group.time_s.is_monotonic_increasing for _, group in data.groupby(keys)):
        warnings.append("Timestamp tidak berurutan; data diurutkan per sesi dan motor.")
    duplicates = data.duplicated(keys+["time_s"], keep="last")
    if duplicates.any():
        warnings.append(f"{int(duplicates.sum())} timestamp duplikat pada sesi/motor sama dihapus; sampel terakhir dipertahankan.")
        data = data.loc[~duplicates].copy()
    data = data.sort_values(keys+["time_s"], kind="stable").reset_index(drop=True)
    out_of_range = ((data.throttle_command_pct < 0) | (data.throttle_command_pct > 100))
    for field in ("rpm", "voltage_v", "current_a"):
        bad = data[field] < 0
        if bad.any():
            warnings.append(f"{int(bad.sum())} nilai negatif {field} ditandai invalid.")
            data.loc[bad, field] = np.nan
    data.loc[out_of_range, "throttle_command_pct"] = np.nan
    if out_of_range.any():
        warnings.append("Throttle di luar 0–100% ditandai invalid.")
    calculated_power = data.voltage_v * data.current_a
    direct_power = data.power_w.copy()
    data["power_w"] = calculated_power.where(calculated_power.notna(), direct_power)
    direct_only = calculated_power.isna() & direct_power.notna()
    if direct_only.any():
        warnings.append(f"{int(direct_only.sum())} sampel memakai daya terukur langsung; V × I tidak tersedia untuk memverifikasi daya tersebut. Konfirmasi sumber dan satuan watt.")
    if not data[["voltage_v", "current_a"]].notna().all(axis=1).any():
        warnings.append("Tegangan/arus berpasangan tidak tersedia; energi tidak dapat diverifikasi dari V × I.")
    if data[["throttle_command_pct", "rpm", "voltage_v", "current_a"]].isna().any().any():
        warnings.append("Terdapat sensor/kolom kosong. Perhitungan memakai pasangan valid tanpa interpolasi sensor hilang.")
    existing_valid = parse_bool(data.valid_flag) if "valid_flag" in data else pd.Series(True, index=data.index)
    data["valid_flag"] = existing_valid & data.time_s.notna() & data[["rpm", "power_w", "throttle_command_pct", "voltage_v", "current_a"]].notna().any(axis=1)
    data["is_simulated"] = parse_bool(data.is_simulated)
    data["steady_state"] = False
    for _, group in data.groupby(keys, sort=False):
        transitions = group.throttle_command_pct.diff().abs().fillna(100) > 0.5
        transitions |= group.time_s.diff().fillna(0) > steady_gap_s
        if "test_id" in group:
            transitions |= group.test_id.fillna("").astype(str).ne(group.test_id.shift().fillna("").astype(str))
        transitions |= ~group.valid_flag | ~group.valid_flag.shift(fill_value=True)
        segments = transitions.cumsum()
        elapsed = group.time_s - group.groupby(segments).time_s.transform("min")
        rpm_rate = group.rpm.diff().abs() / group.time_s.diff().replace(0, np.nan)
        relative_rate = rpm_rate / group.rpm.abs().clip(lower=100)
        stable = (elapsed >= settling_time_s) & (relative_rate.fillna(1) <= 0.15) & group.rpm.notna() & group.throttle_command_pct.notna() & group.valid_flag
        data.loc[group.index, "steady_state"] = stable
        if "test_id" not in data:
            data.loc[group.index, "_test_id"] = [f"T{int(v):02d}" for v in segments]
    if "test_id" not in data:
        data["test_id"] = data.pop("_test_id")
    data["is_steady_state"] = data.steady_state
    return data, list(dict.fromkeys(warnings))


def align_sources(frames, tolerance_s=0.1):
    """Nearest-time join on a shared physical clock; never reset each source's time origin."""
    if not frames:
        raise ValueError("Tidak ada sumber data untuk diselaraskan.")
    if tolerance_s < 0:
        raise ValueError("Toleransi penyelarasan tidak boleh negatif.")
    normalized, warnings = [], []
    for frame in frames:
        data, notes = prepare_data(frame)
        normalized.append(data)
        warnings += notes
    if len(normalized) == 1:
        return normalized[0], warnings
    keys = ["session_id", "motor_id"]
    combined = []
    identities = pd.concat([d[keys] for d in normalized]).drop_duplicates()
    for _, identity in identities.iterrows():
        groups = [d.loc[(d.session_id == identity.session_id) & (d.motor_id == identity.motor_id)] for d in normalized]
        groups = [g for g in groups if not g.empty]
        clock = pd.DataFrame({"time_s": sorted(set(v for g in groups for v in g.time_s))})
        result = clock.copy()
        for group in groups:
            candidate = pd.merge_asof(clock, group.sort_values("time_s"), on="time_s", direction="nearest", tolerance=tolerance_s)
            # An explicit invalid source sample must not become a usable reading
            # merely because a second source has valid electrical measurements.
            invalid = candidate.valid_flag.notna() & ~parse_bool(candidate.valid_flag)
            for numeric_field in NUMERIC_COLUMNS:
                if numeric_field != "time_s" and numeric_field in candidate:
                    candidate.loc[invalid, numeric_field] = np.nan
            for field in candidate:
                if field == "time_s":
                    continue
                if field not in result:
                    result[field] = candidate[field]
                elif field == "is_simulated":
                    result[field] = parse_bool(result[field]) | parse_bool(candidate[field])
                elif field == "valid_flag":
                    first_valid = parse_bool(result[field]) | result[field].isna()
                    next_valid = parse_bool(candidate[field]) | candidate[field].isna()
                    result[field] = first_valid & next_valid
                elif field in ("voltage_v", "current_a", "power_w", "rpm", "throttle_command_pct"):
                    overlaps = result[field].notna() & candidate[field].notna()
                    if overlaps.any() and not np.allclose(result.loc[overlaps, field], candidate.loc[overlaps, field], equal_nan=True):
                        warnings.append(f"Konflik {field}: sumber pertama dipertahankan; jangan mencampur sensor BAT dan ESC.")
                    filled = result[field].isna() & candidate[field].notna()
                    result[field] = result[field].combine_first(candidate[field])
                    provenance = {"voltage_v": "voltage_source", "current_a": "current_source"}.get(field)
                    if provenance and provenance in candidate:
                        if provenance not in result:
                            result[provenance] = candidate[provenance]
                        else:
                            result.loc[filled, provenance] = candidate.loc[filled, provenance]
                else:
                    result[field] = result[field].combine_first(candidate[field])
        result["session_id"] = identity.session_id
        result["motor_id"] = identity.motor_id
        if "voltage_source" in result and "current_source" in result:
            mixed = (result.voltage_source.astype(str).str.contains("ESC", case=False) & result.current_source.astype(str).str.contains("BAT", case=False)) | (result.current_source.astype(str).str.contains("ESC", case=False) & result.voltage_source.astype(str).str.contains("BAT", case=False))
            if mixed.any():
                warnings.append("Tegangan dan arus berasal dari sensor berbeda (ESC/BAT). Daya gabungan tidak boleh langsung diatribusikan pada satu motor; periksa asal pengukuran.")
        combined.append(result)
    data, notes = prepare_data(pd.concat(combined, ignore_index=True))
    warnings += notes + [f"Sinkronisasi nearest timestamp pada clock bersama, toleransi {tolerance_s:g} s; tidak menggeser awal tiap sumber. Pastikan clock/sesi memang sama."]
    return data, list(dict.fromkeys(warnings))
