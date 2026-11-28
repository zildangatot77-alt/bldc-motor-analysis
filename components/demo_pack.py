"""Explicit, session-scoped loading of bundled, clearly labelled simulations."""
from pathlib import Path

import streamlit as st

from adapters.sample_pack import SCENARIOS, load_sample_scenario, sample_pack_zip
from components.runtime import calibrate, set_dataset


def activate_demo(key="complete", calibrate_model=True):
    frame, notes = load_sample_scenario(key)
    if frame.empty or not frame.is_simulated.fillna(False).all():
        raise ValueError("Paket demo harus berisi data simulasi yang diberi label.")
    scenario = SCENARIOS[key]
    set_dataset(frame, "Data Demo")
    if calibrate_model and scenario["can_regress"]:
        calibrate(frame, [scenario["calibration_session"]], scenario["motor_id"])
    st.session_state.sample_demo = {
        "key": key, "revision": st.session_state.dataset_revision,
        "notes": list(notes), "calibrated": st.session_state.calibration is not None,
    }


def render_sample_status():
    active = st.session_state.get("sample_demo")
    if not active or active["revision"] != st.session_state.dataset_revision:
        return
    scenario = SCENARIOS[active["key"]]
    if active["calibrated"]:
        sessions = set(st.session_state.dataset.session_id.astype(str)) - {scenario["calibration_session"]}
        validation = "Validasi terpisah: " + ", ".join(sorted(sessions)) + "." if sessions else "Belum ada sesi validasi terpisah."
        st.info(f"Simulasi aktif: {scenario['label']}. Model memakai sesi {scenario['calibration_session']}, motor {scenario['motor_id']}. {validation}")
    else:
        st.info(f"Simulasi aktif: {scenario['label']}. DEMO DATA — NOT MEASURED.")
    for note in active["notes"]:
        if not note.startswith("DEMO DATA — NOT MEASURED"):
            st.warning(note)


def render_complete_demo():
    with st.container(border=True, key="complete_demo"):
        description, action = st.columns([3, 1.4], vertical_alignment="center")
        with description:
            st.markdown("**Coba seluruh dashboard dengan data simulasi**")
            st.caption("Dua sesi independen: SIM-01 untuk kalibrasi, SIM-02 untuk validasi. Grafik, energi, evaluasi, dan laporan langsung siap.")
        with action:
            if st.button("Coba Demo Lengkap", key="try_complete_demo", icon=":material/play_circle:", type="primary", width="stretch"):
                activate_demo()
                st.rerun()
    render_sample_status()


def render_sample_picker():
    with st.expander("Paket data simulasi siap pakai", expanded=True):
        st.caption("Semua skenario adalah simulasi empiris berlabel DEMO DATA — NOT MEASURED; bukan pengukuran motor fisik.")
        key = st.selectbox("Pilih skenario simulasi", list(SCENARIOS), format_func=lambda item: SCENARIOS[item]["label"], key="sample_scenario")
        scenario = SCENARIOS[key]
        st.write(scenario["description"])
        automatic = st.checkbox("Kalibrasikan model demo otomatis", value=True, disabled=not scenario["can_regress"], key="sample_auto_calibrate")
        if not scenario["can_regress"]:
            st.caption("Skenario daya saja digunakan untuk integrasi energi. Data RPM tidak dibuat-buat.")
        if key == "comparison":
            st.caption("Setelah dimuat, pilih Motor 1 di Filter Pengujian untuk melihat model dan evaluasi motor tersebut.")
        load, csv_download, zip_download = st.columns(3)
        with load:
            if st.button("Muat Skenario", key="load_sample_scenario", icon=":material/folder_open:", width="stretch"):
                activate_demo(key, calibrate_model=automatic and scenario["can_regress"])
                st.rerun()
        pack = Path(__file__).resolve().parents[1] / "sample_data" / "paket_simulasi"
        with csv_download:
            sample = pack / scenario["filename"]
            st.download_button("Unduh CSV Skenario", sample.read_bytes(), sample.name, "text/csv", width="stretch")
        with zip_download:
            st.download_button("Unduh Paket Simulasi (ZIP)", sample_pack_zip(), "PAKET_SIMULASI_BLDC.zip", "application/zip", width="stretch")
        st.caption("ZIP mencakup CSV, petunjuk mencoba, serta keterangan asal data. Gunakan menu impor di bawah untuk berlatih mengunggah sendiri.")
    render_sample_status()
