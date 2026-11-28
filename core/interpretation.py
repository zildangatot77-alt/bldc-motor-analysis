"""Interpretasi aturan yang diturunkan dari data, tanpa klaim AI."""
import numpy as np
from core.preprocessing import parse_bool


def engineering_interpretation(frame, model=None, metrics=None, integration=None):
    findings = []
    if frame.empty:
        return ["Belum ada data untuk diinterpretasikan."]
    if "valid_flag" in frame:
        invalid_count = int((~parse_bool(frame.valid_flag)).sum())
        frame = frame.loc[parse_bool(frame.valid_flag)].copy()
        if invalid_count:
            findings.append(f"{invalid_count} sampel berflag invalid dikecualikan dari interpretasi dan perhitungan pola sensor.")
        if frame.empty:
            return findings + ["Tidak ada sampel valid untuk interpretasi teknik. Periksa kualitas data dan kalibrasi sensor sebelum menarik kesimpulan."]
    valid = frame[["throttle_command_pct", "rpm"]].dropna()
    if len(valid) > 1 and valid.throttle_command_pct.nunique() > 1 and valid.rpm.nunique() > 1:
        correlation = valid.throttle_command_pct.corr(valid.rpm)
        if np.isfinite(correlation):
            findings.append(f"Korelasi throttle–RPM sebesar {correlation:.3f}; " + ("RPM cenderung meningkat seiring throttle." if correlation > 0 else "data tidak menunjukkan kenaikan RPM yang konsisten terhadap throttle."))
    elif len(valid) > 1 and valid.throttle_command_pct.nunique() > 1 and valid.rpm.nunique() == 1:
        findings.append("RPM tetap meskipun throttle berubah; korelasi tidak terdefinisi. Periksa respons motor dan pembacaan sensor RPM.")
    if model is not None:
        findings.append(f"Model RPM = {model.slope:.3f} × throttle + {model.intercept:.3f} hanya dikalibrasi pada {model.x_min:g}–{model.x_max:g}%. Prediksi di luar rentang ini merupakan ekstrapolasi.")
    if metrics:
        value = metrics.get("r_squared", metrics.get("r2"))
        if value is not None:
            findings.append(f"R² {value:.4f}, RMSE {metrics['rmse']:.2f} RPM, dan MAE {metrics['mae']:.2f} RPM " + ("menunjukkan kesesuaian linear yang tinggi pada data yang dievaluasi." if value >= 0.95 else "menunjukkan penyimpangan yang perlu diperiksa melalui residual dan validasi sesi terpisah."))
        mape = metrics.get("mape_pct")
        if mape is not None and mape > 10:
            findings.append(f"MAPE {mape:.2f}% pada RPM nonnol: periksa transien, sensor RPM, dead zone throttle, serta rentang linear sebelum memakai prediksi.")
    electric = frame[["voltage_v", "current_a"]].dropna()
    if len(electric) > 2 and electric.current_a.nunique() > 1 and electric.voltage_v.nunique() > 1:
        corr = electric.voltage_v.corr(electric.current_a)
        if np.isfinite(corr):
            findings.append(f"Tegangan berkisar {electric.voltage_v.min():.2f}–{electric.voltage_v.max():.2f} V; korelasi tegangan–arus {corr:.3f}. " + ("Penurunan tegangan saat arus naik terindikasi; periksa baterai, kabel, dan konektor." if corr < -0.5 else "Tidak terindikasi hubungan penurunan tegangan yang kuat terhadap arus pada rentang ini."))
    elif len(electric) > 2 and electric.voltage_v.nunique() == 1:
        findings.append(f"Tegangan tetap {electric.voltage_v.iloc[0]:.2f} V pada sampel valid; korelasi tegangan–arus tidak terdefinisi karena varians tegangan nol.")
    if integration is not None:
        findings.append(f"Subtotal energi dari interval valid {integration.energy_j:.2f} J ({integration.energy_wh:.5f} Wh). Perbandingan sesi harus mempertimbangkan durasi dan profil throttle yang sama.")
    if "is_simulated" in frame and frame.is_simulated.astype(bool).any():
        findings.append("Dataset mengandung DEMO / SIMULASI; hasil hanya demonstrasi metode, bukan karakteristik motor nyata.")
    findings += ["Pengujian tanpa propeller menggambarkan karakteristik tanpa beban aerodinamik; hasil tidak dapat langsung digunakan untuk memprediksi thrust atau performa terbang.",
                 "Energi listrik input ESC tidak menentukan efisiensi mekanik motor. Efisiensi memerlukan pengukuran torsi dan kecepatan putar untuk memperoleh daya mekanik.",
                 "Kesesuaian dengan NumPy adalah verifikasi implementasi numerik, bukan validasi kalibrasi sensor. Gunakan alat ukur independen untuk validasi pengukuran."]
    return findings
