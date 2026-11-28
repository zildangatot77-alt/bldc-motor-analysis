"""Trapezoidal manual, tidak menjembatani sensor hilang atau gap besar."""
from dataclasses import dataclass
from math import fsum
import numpy as np
import pandas as pd
from core.preprocessing import parse_bool


@dataclass
class IntegrationResult:
    samples: pd.DataFrame
    intervals: pd.DataFrame
    energy_j: float
    energy_wh: float
    numpy_energy_j: float
    warnings: list[str]


def integrate_power(frame, max_gap_s=2.0):
    if frame.empty:
        raise ValueError("Integrasi memerlukan dataset tidak kosong.")
    if max_gap_s <= 0:
        raise ValueError("Batas gap harus lebih besar dari nol.")
    data = frame.copy()
    for field in ("session_id", "motor_id"):
        if field not in data:
            data[field] = "1"
    if "time_s" not in data:
        raise ValueError("Kolom time_s wajib untuk integrasi.")
    warnings = []
    if "voltage_v" in data and "current_a" in data:
        calculated = pd.to_numeric(data.voltage_v, errors="coerce") * pd.to_numeric(data.current_a, errors="coerce")
        direct = pd.to_numeric(data.power_w, errors="coerce") if "power_w" in data else pd.Series(np.nan, index=data.index)
        data["power_w"] = calculated.where(calculated.notna(), direct)
        if (calculated.isna() & direct.notna()).any():
            warnings.append("Daya terukur langsung dipakai pada sampel tanpa V/I berpasangan; asal dan akurasi sensor daya perlu diverifikasi secara terpisah.")
    if "power_w" not in data:
        data["power_w"] = np.nan
    data["power_w"] = pd.to_numeric(data.power_w, errors="coerce").replace([np.inf, -np.inf], np.nan)
    data.loc[data.power_w < 0, "power_w"] = np.nan
    if "valid_flag" in data:
        data.loc[~parse_bool(data.valid_flag), "power_w"] = np.nan
    if "current_source" in data:
        # A whole-system battery monitor can be repeated on every motor row.
        # It provides no basis for adding one copy of system power per motor.
        battery = data.current_source.astype(str).str.contains(r"(?:^|[^a-z])BAT(?:[^a-z]|$)|battery", case=False, regex=True)
        bat_rows = data.loc[battery]
        for (session, provenance), group in bat_rows.groupby(["session_id", "current_source"], dropna=False):
            if group.motor_id.astype(str).nunique() > 1:
                data.loc[group.index, "power_w"] = np.nan
                warnings.append(f"Energi BAT seluruh sistem pada sesi {session} dikecualikan: sumber '{provenance}' diulang pada beberapa motor. Jangan menjumlahkan daya battery monitor per motor; impor sekali sebagai motor_id=SYSTEM untuk energi sistem.")
    keys = ["session_id", "motor_id"]
    data = data.sort_values(keys+["time_s"], kind="stable").reset_index(drop=True)
    data["energy_j"], data["energy_wh"] = 0.0, 0.0
    records, amounts, library_amounts = [], [], []
    trap = getattr(np, "trapezoid", None)
    if trap is None:
        trap = np.trapz
    for group_key, group in data.groupby(keys, sort=False):
        previous = None
        cumulative = 0.0
        for index, row in group.iterrows():
            if previous is not None:
                start_index, start = previous
                dt = float(row.time_s-start.time_s)
                finite = np.isfinite([start.time_s, row.time_s, start.power_w, row.power_w]).all()
                positive = dt > 0
                included = bool(finite and positive and dt <= max_gap_s)
                amount = (float(start.power_w)+float(row.power_w))*dt/2 if included else 0.0
                cumulative += amount
                if included:
                    amounts.append(amount)
                    library_amounts.append(float(trap([start.power_w, row.power_w], x=[start.time_s, row.time_s])))
                records.append({"session_id": group_key[0], "motor_id": group_key[1],
                    "start_s": start.time_s, "end_s": row.time_s, "dt_s": dt,
                    "power_start_w": start.power_w, "power_end_w": row.power_w,
                    "interval_energy_j": amount, "energy_j": amount, "cumulative_energy_j": cumulative,
                    "included": included,
                    "reason": "valid" if included else ("gap" if dt > max_gap_s else "timestamp/sensor invalid")})
            data.loc[index, ["energy_j", "energy_wh"]] = [cumulative, cumulative/3600]
            previous = (index, row)
    intervals = pd.DataFrame(records, columns=["session_id","motor_id","start_s","end_s","dt_s","power_start_w","power_end_w","interval_energy_j","energy_j","cumulative_energy_j","included","reason"])
    if not intervals.empty and (~intervals.included).any():
        warnings.append(f"{int((~intervals.included).sum())} interval dikecualikan karena gap > {max_gap_s:g} s, timestamp duplikat, atau sensor hilang. Energi merupakan subtotal interval valid.")
    if intervals.empty or not intervals.included.any():
        warnings.append("Tidak ada interval listrik valid; nilai 0 J bukan bukti konsumsi nol.")
    data["cumulative_energy_j"] = data.energy_j
    data["cumulative_energy_wh"] = data.energy_wh
    total = fsum(amounts)
    return IntegrationResult(data, intervals, total, total/3600, fsum(library_amounts), warnings)
