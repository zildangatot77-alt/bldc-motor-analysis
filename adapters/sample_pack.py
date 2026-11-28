"""Paket data empiris sintetis untuk mencoba seluruh alur dashboard.

Mengimpor modul tidak membuat atau mengubah berkas. ``root`` pada pembaca
adalah root proyek; ``output_dir`` generator adalah direktori paket tujuan.
Seluruh sinyal berasal dari MotorSimulator, bukan pengukuran perangkat keras.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd

from adapters.csv_importer import normalize_csv, read_csv
from adapters.simulator import MotorSimulator


SOURCE = "DEMO DATA — NOT MEASURED"
PACK_SUBDIR = Path("sample_data") / "paket_simulasi"
SCENARIOS = {
    "complete": {
        "label": "Demo lengkap",
        "filename": "01_simulasi_lengkap.csv",
        "description": "Satu motor, SIM-01 untuk kalibrasi dan SIM-02 untuk validasi terpisah; RPM, tegangan, arus, daya, dan energi tersedia.",
        "calibration_session": "SIM-01", "motor_id": "1", "can_regress": True,
    },
    "comparison": {
        "label": "Perbandingan dua motor",
        "filename": "02_perbandingan_dua_motor.csv",
        "description": "Dua motor sintetis dengan profil sama dan derau independen pada dua sesi untuk mencoba filter dan perbandingan.",
        "calibration_session": "SIM-01", "motor_id": "1", "can_regress": True,
    },
    "quality": {
        "label": "Uji kualitas data",
        "filename": "03_uji_kualitas_data.csv",
        "description": "Data sengaja berisi duplikat, timestamp rusak/tidak urut, gap, sensor kosong, dan sampel invalid untuk memeriksa peringatan.",
        "calibration_session": "SIM-01", "motor_id": "1", "can_regress": True,
    },
    "power_only": {
        "label": "Daya saja",
        "filename": "04_daya_saja.csv",
        "description": "Daya sintetis dalam watt pada dua sesi; dapat diintegrasikan, tetapi tidak menyediakan RPM atau throttle untuk regresi.",
        "calibration_session": None, "motor_id": "1", "can_regress": False,
    },
}

_PROFILES = {
    "SIM-01": (10, 20, 30, 40, 50, 60, 70, 75, 60, 40),
    "SIM-02": (15, 25, 35, 45, 55, 65, 75, 60, 40, 20),
}
_UNITS = {
    "time_s": "s; clock relatif bersama di dalam sesi, mulai ulang setiap sesi",
    "timestamp_utc": "ISO 8601 UTC sintetis, bukan waktu pengukuran nyata",
    "throttle_command_pct": "% perintah simulasi; bukan duty cycle ESC terukur",
    "rpm": "rev/min", "voltage_v": "V", "current_a": "A input ESC sintetis per motor",
    "power_w": "W", "energy_j": "J kumulatif per sesi/motor",
    "energy_wh": "Wh kumulatif per sesi/motor",
}


def _pack_directory(root=None):
    project = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    return project / PACK_SUBDIR


def _timestamp(session_id, time_s):
    # A fixed future date makes synthetic calendar provenance explicit and repeatable.
    day = 1 if session_id == "SIM-01" else 2
    origin = datetime(2030, 1, day, tzinfo=timezone.utc)
    return (origin + timedelta(seconds=float(time_s))).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _motor_sessions(seed, motor_id):
    records = []
    for repetition, (session_id, profile) in enumerate(_PROFILES.items()):
        simulator = MotorSimulator(seed=seed + repetition, session_id=session_id, motor_id=str(motor_id))
        for hold, throttle in enumerate(profile, 1):
            for _ in range(70):
                row = simulator.step(throttle, dt=0.1)
                row.update({
                    "source": SOURCE, "is_simulated": True, "valid_flag": True,
                    "test_id": f"{session_id}-M{motor_id}-T{hold:02d}",
                    "timestamp_utc": _timestamp(session_id, row["time_s"]),
                    "timestamp_basis": "SYNTHETIC UTC — NOT A REAL MEASUREMENT DATE",
                })
                records.append(row)
    return pd.DataFrame.from_records(records)


def _quality_scenario(complete):
    # Keep raw defects: prepare_data is intentionally deferred until CSV import.
    data = complete.loc[complete.session_id == "SIM-01"].copy().reset_index(drop=True)
    data = data.drop(columns=["energy_j", "energy_wh"])
    data["quality_note"] = ""
    data.loc[70:76, "rpm"] = np.nan
    data.loc[70:76, "quality_note"] = "RPM sensor missing (intentional)"
    data.loc[100:106, ["voltage_v", "current_a", "power_w"]] = np.nan
    data.loc[100:106, "quality_note"] = "Electrical sensors missing (intentional)"
    data.loc[[145, 146], "valid_flag"] = False
    data.loc[[145, 146], "quality_note"] = "Explicit invalid samples (intentional)"
    data.loc[300, "rpm"] = -100.0
    data.loc[301, "throttle_command_pct"] = 125.0
    data.loc[302, ["voltage_v", "power_w"]] = [-5.0, np.nan]
    data.loc[303, ["current_a", "power_w"]] = [-1.0, np.nan]
    data.loc[300:303, "quality_note"] = "Values out of range (intentional)"
    data = data.drop(index=range(200, 230))  # 3.1 s between retained neighbors.
    duplicate = data.loc[[350]].copy()
    duplicate["quality_note"] = "Duplicate timestamp; last record kept (intentional)"
    invalid_time = data.loc[[400]].copy()
    invalid_time["time_s"] = "INVALID_TIMESTAMP"
    invalid_time["quality_note"] = "Invalid timestamp removed on import (intentional)"
    data = pd.concat([data, duplicate, invalid_time], ignore_index=True)
    # A deterministic permutation exercises sorting without changing the clock values.
    data.iloc[[20, 21]] = data.iloc[[21, 20]].to_numpy()
    return data


def _metadata(data, filename, description, content):
    return {
        "filename": filename, "description": description,
        "row_count": len(data), "columns": data.columns.tolist(),
        "sessions": sorted(data.session_id.astype(str).unique().tolist()),
        "motors": sorted(data.motor_id.astype(str).unique().tolist()),
        "units": {column: _UNITS[column] for column in data.columns if column in _UNITS},
        "sha256": sha256(content).hexdigest(),
    }


def generate_sample_pack(output_dir=None, seed=42):
    """Write a repeatable pack only when called explicitly; return its manifest.

    ``output_dir`` is the pack directory, not the project root. If omitted, the
    explicit call writes to this project's ``sample_data/paket_simulasi``.
    Existing unrelated files (including the user guide) are left untouched.
    """
    seed = int(seed)
    destination = Path(output_dir) if output_dir is not None else _pack_directory()
    complete = _motor_sessions(seed, "1")
    comparison = pd.concat([complete, _motor_sessions(seed + 100, "2")], ignore_index=True)
    quality = _quality_scenario(complete)
    identity = ["time_s", "timestamp_utc", "timestamp_basis", "motor_id", "session_id", "test_id", "test_type", "source", "is_simulated", "valid_flag"]
    power_only = complete[identity + ["power_w"]].copy()
    throttle_rpm = complete[identity + ["throttle_command_pct", "rpm"]].copy()
    electrical = complete[identity + ["voltage_v", "current_a", "voltage_source", "current_source"]].copy()
    jitter = np.random.default_rng(seed + 200).uniform(-0.03, 0.03, len(electrical))
    electrical["time_s"] = (electrical.time_s + jitter).round(6)
    electrical["timestamp_utc"] = [_timestamp(session, time) for session, time in zip(electrical.session_id, electrical.time_s)]
    files = [
        (SCENARIOS["complete"]["filename"], complete, SCENARIOS["complete"]["description"]),
        (SCENARIOS["comparison"]["filename"], comparison, SCENARIOS["comparison"]["description"]),
        (SCENARIOS["quality"]["filename"], quality, SCENARIOS["quality"]["description"]),
        (SCENARIOS["power_only"]["filename"], power_only, SCENARIOS["power_only"]["description"]),
        ("05_sumber_throttle_rpm.csv", throttle_rpm, "Sumber A untuk latihan sinkronisasi: clock bersama tanpa jitter tambahan; berisi throttle dan RPM."),
        ("06_sumber_tegangan_arus.csv", electrical, "Sumber B untuk latihan sinkronisasi: clock bersama dengan jitter deterministik maksimal 0,03 s; berisi tegangan dan arus per motor."),
        ("07_kalibrasi_SIM-01.csv", complete.loc[complete.session_id == "SIM-01"].copy(), "Sesi kalibrasi saja; pasangan validasinya tersedia pada 08_validasi_SIM-02.csv."),
        ("08_validasi_SIM-02.csv", complete.loc[complete.session_id == "SIM-02"].copy(), "Sesi validasi terpisah; gunakan model dari SIM-01 tanpa melatih ulang pada sesi ini."),
    ]
    destination.mkdir(parents=True, exist_ok=True)
    entries = []
    for filename, data, description in files:
        # Fixed formatting and line endings make seeded output byte-for-byte repeatable.
        content = data.to_csv(index=False, float_format="%.9f", lineterminator="\n").encode("utf-8-sig")
        (destination / filename).write_bytes(content)
        entries.append(_metadata(data, filename, description, content))
    manifest = {
        "schema_version": 1, "title": "Paket simulasi BLDC untuk dashboard",
        "source": SOURCE, "is_simulated": True, "seed": seed,
        "generator": "adapters.sample_pack using adapters.simulator.MotorSimulator",
        "model": "Respons empiris orde satu; derau deterministik; bukan model tervalidasi perangkat keras.",
        "sampling_interval_s": 0.1, "hold_duration_s": 7.0,
        "samples_per_hold": 70, "samples_per_complete_session": 700,
        "calibration_session": "SIM-01", "validation_session": "SIM-02",
        "profiles_pct": {key: list(values) for key, values in _PROFILES.items()},
        "clock": "time_s mulai dari 0,1 s dan naik per sesi/motor; sesi independen tidak disambung. timestamp_utc tanggal 1–2 Januari 2030 sepenuhnya sintetis.",
        "comparison": "Motor 1 dan 2 memakai parameter model empiris sama; seed derau independen. Bukan bukti perbedaan kinerja motor fisik.",
        "split_sources": {"common_clock": True, "maximum_jitter_s": 0.03, "recommended_tolerance_s": 0.1},
        "quality_faults": ["30 sampel dihapus sehingga gap 3,1 s", "1 timestamp duplikat", "1 timestamp tidak numerik", "urutan dua sampel ditukar", "7 RPM kosong", "7 pasangan V/I/daya kosong", "2 valid_flag=False", "RPM/tegangan/arus negatif dan throttle >100%"],
        "files": entries,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (destination / "README.md").write_text(_README, encoding="utf-8")
    return manifest


def load_sample_scenario(key, root=None):
    """Read one packaged CSV through the same importer used for user uploads."""
    if key not in SCENARIOS:
        raise ValueError("Skenario tidak dikenal: " + str(key))
    path = _pack_directory(root) / SCENARIOS[key]["filename"]
    if not path.is_file():
        raise FileNotFoundError(f"Paket simulasi belum tersedia: {path}. Jalankan scripts/generate_sample_pack.py.")
    data, warnings = normalize_csv(read_csv(path))
    return data, list(dict.fromkeys([SOURCE + "; seluruh angka berasal dari simulator empiris, bukan hasil pengukuran nyata."] + warnings))


def sample_pack_zip(root=None):
    """Return an in-memory ZIP of packaged CSV, manifest, and Markdown guides."""
    directory = _pack_directory(root)
    if not directory.is_dir():
        raise FileNotFoundError(f"Paket simulasi belum tersedia: {directory}")
    files = sorted(path for path in directory.rglob("*") if path.is_file() and path.suffix.lower() in {".csv", ".json", ".md"})
    if not files:
        raise FileNotFoundError("Paket simulasi tidak berisi berkas yang dapat diunduh.")
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, arcname=path.relative_to(directory).as_posix())
    return buffer.getvalue()


_README = """# Paket simulasi BLDC

**DEMO DATA — NOT MEASURED.** Seluruh CSV memuat `is_simulated=True`.
Angka berasal dari simulator empiris orde satu, bukan pengukuran motor nyata
atau bukti spesifikasi perangkat keras. Tanggal UTC Januari 2030 juga sintetis.

Mulai dari **01_simulasi_lengkap.csv** atau tombol **Coba Demo Lengkap**.
Pilih SIM-01 untuk kalibrasi, lalu uji model tersebut pada SIM-02. Sesi ini
independen; jangan gabungkan titik terakhir SIM-01 dan titik pertama SIM-02
sebagai satu interval energi. Setiap sesi berisi 700 sampel, interval 0,1 s,
10 level tahan masing-masing 7 s. Model dilatih pada sampel steady state.

| Berkas | Kegunaan |
| --- | --- |
| 01_simulasi_lengkap.csv | Demo utama: throttle, RPM, V, I, P, dan energi; motor 1, dua sesi. |
| 02_perbandingan_dua_motor.csv | Motor 1 dan 2, dua sesi, 2.800 sampel. Parameter motor sama, derau independen. |
| 03_uji_kualitas_data.csv | Data mentah sengaja rusak untuk memunculkan peringatan; gunakan sesudah demo utama. |
| 04_daya_saja.csv | Integrasi daya watt; RPM/throttle/V/I tidak disediakan. Regresi tidak tersedia. |
| 05_sumber_throttle_rpm.csv | Sumber A: throttle/RPM untuk latihan sinkronisasi dua CSV. |
| 06_sumber_tegangan_arus.csv | Sumber B: V/I, ID dan clock sama dengan A, jitter maksimal 0,03 s. |
| 07_kalibrasi_SIM-01.csv | Latihan impor dan kalibrasi satu sesi. |
| 08_validasi_SIM-02.csv | Validasi model dari SIM-01 tanpa melatih ulang pada SIM-02. |
| manifest.json | Seed, profil, satuan, jumlah baris, checksum, dan kerusakan yang disengaja. |

Untuk dua sumber, impor berkas 05 dan 06 dengan ID sesi/motor yang sudah
tersedia lalu gunakan toleransi sinkronisasi 0,1 s. Jangan menggeser awal
waktu setiap sumber. Kosongnya sensor pada tiap sumber memang disengaja;
pasangan sensor tersedia setelah sinkronisasi. Tidak ada interpolasi RPM.

Energi pada berkas lengkap adalah kumulatif per sesi/motor dari simulator.
Dashboard menghitung ulang energi dengan trapezoida pada interval valid.
Pada skenario kualitas, gap >2 s dan sensor invalid dikecualikan sehingga
hasilnya subtotal interval valid. Gunakan berkas lengkap untuk presentasi
alur normal dan skenario kualitas khusus untuk menjelaskan pemeriksaan data.

Pembuatan ulang (dari root proyek):

```powershell
.\\.venv\\Scripts\\python.exe scripts/generate_sample_pack.py --seed 42
```

Generator hanya berjalan ketika dipanggil. Seed sama menghasilkan CSV dan
manifest yang sama; tidak membutuhkan koneksi jaringan atau perangkat motor.
Panduan penggunaan dashboard tersedia di `PETUNJUK_MENCOBA.md` jika disertakan.
"""
