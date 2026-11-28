from pathlib import Path
import pandas as pd
import streamlit as st
from adapters.csv_importer import read_csv,infer_mapping,normalize_csv
from adapters.units import convert_units
from core.preprocessing import align_sources
from components.runtime import empty_guard,set_dataset,save_history
from backend.config import AppConfig
from components.demo_pack import render_sample_picker

FIELDS=["time_s","timestamp_utc","throttle_command_pct","rpm","voltage_v","current_a","power_w","motor_id","session_id","test_id","test_type","source","is_simulated","valid_flag","voltage_source","current_source"]


def render(frame):
    upload,inspect,history=st.tabs(["Impor CSV","Data Aktif","Riwayat"])
    with upload:
        render_sample_picker()
        st.caption("Nama kolom yang dikenali akan dipetakan otomatis. Periksa satuannya, lalu ubah mapping hanya jika diperlukan.")
        st.markdown("Unggah CSV terstruktur atau ekspor tabel **ESC, RCOU, BAT** dari log ArduPilot. File `.bin` harus diekspor ke CSV terlebih dahulu.")
        st.caption("Gunakan satu keluarga pesan per CSV atau tabel terstruktur. Index ESC dipertahankan dari file; cocokkan Motor ID RCOU dengan index yang sama saat sinkronisasi. Nomor urutan Motor Test dapat berbeda.")
        files=st.file_uploader("Pilih satu atau beberapa file CSV",type=["csv"],accept_multiple_files=True)
        session_id=st.text_input("Session ID untuk file tanpa kolom sesi","IMPORT-01")
        motor_id=st.text_input("Motor ID untuk file tanpa kolom instance","1")
        synchronize=st.checkbox("Sinkronkan file sebagai sumber sensor pada sesi yang sama",value=len(files)>1)
        st.caption("Sinkronisasi memerlukan clock yang sama atau offset yang diketahui. Waktu tidak di-reset menjadi nol secara terpisah untuk setiap file.")
        tolerance=st.number_input("Toleransi pencocokan timestamp (s)",min_value=.001,max_value=10.,value=.25,step=.05)
        normalized=[]
        ready=True
        for index,file in enumerate(files):
            with st.expander(f"Mapping · {file.name}",expanded=True):
                try:
                    raw=read_csv(file)
                    st.dataframe(raw.head(6),width="stretch",hide_index=True)
                    suggested=infer_mapping(raw)
                    mapping={}
                    columns=["— Tidak tersedia —"]+raw.columns.tolist()
                    left,right=st.columns(2)
                    for i,field in enumerate(FIELDS):
                        with [left,right][i%2]:
                            selected=st.selectbox(field,columns,index=columns.index(suggested[field]) if suggested.get(field) in columns else 0,key=f"map_{file.name}_{file.size}_{index}_{field}")
                            if selected!=columns[0]: mapping[field]=selected
                    c1,c2=st.columns(2)
                    unit=c1.selectbox("Satuan waktu",["Otomatis","s","ms","us"],key=f"unit_{index}")
                    offset=c2.number_input("Offset ke clock referensi (s)",value=0.0,key=f"offset_{index}")
                    u1,u2,u3=st.columns(3)
                    voltage_unit=u1.selectbox("Satuan tegangan sumber",["V","mV"],key=f"v_unit_{index}")
                    current_unit=u2.selectbox("Satuan arus sumber",["A","mA"],key=f"a_unit_{index}")
                    rpm_unit=u3.selectbox("Satuan putaran sumber",["RPM mekanik","rad/s mekanik","eRPM listrik"],key=f"rpm_unit_{index}")
                    pole_pairs=None
                    if rpm_unit=="eRPM listrik":
                        pole_pairs=st.number_input("Jumlah pasangan kutub motor (untuk eRPM → RPM)",min_value=1,max_value=100,value=7,step=1,key=f"poles_{index}")
                        st.warning("Konversi eRPM memerlukan jumlah pasangan kutub yang benar. Jangan mengonversi data yang telah dikoreksi firmware ke RPM mekanik untuk kedua kali.")
                    converted,unit_metadata=convert_units(raw,mapping,voltage_unit,current_unit,rpm_unit,pole_pairs)
                    provenance=st.text_input("Asal sensor arus (opsional)",placeholder="Mis. ESC motor 1 atau BAT seluruh sistem",key=f"sensor_{index}")
                    channel=None;pwm_min=None;pwm_max=None
                    if st.checkbox("Konfigurasi mapping PWM RCOU",key=f"pwm_{index}"):
                        st.warning("Konfirmasi kanal dan endpoint PWM dari konfigurasi hardware. Normalisasi ini tidak mengukur duty cycle ESC.")
                        channel=st.selectbox("Kolom kanal output",raw.columns,key=f"channel_{index}")
                        a,b=st.columns(2)
                        pwm_min=a.number_input("PWM minimum (µs)",min_value=500.,max_value=2500.,value=1000.,key=f"min_{index}")
                        pwm_max=b.number_input("PWM maksimum (µs)",min_value=500.,max_value=2500.,value=2000.,key=f"max_{index}")
                        if not st.checkbox("Mapping output dan endpoint ini telah saya verifikasi",key=f"verify_pwm_{index}"):
                            ready=False
                    data,notes=normalize_csv(converted,mapping,session_id=session_id,motor_id=motor_id,source=f"CSV: {file.name}",time_unit=None if unit=="Otomatis" else unit,timestamp_offset_s=offset,current_source=provenance or None,output_channel=channel,pwm_min=pwm_min,pwm_max=pwm_max)
                    for key,value in unit_metadata.items(): data[key]=value
                    normalized.append(data)
                    for note in notes: st.warning(note)
                    st.caption(f"{len(data):,} sampel setelah pemeriksaan.")
                except (ValueError,KeyError,TypeError) as exc:
                    st.error(str(exc)); ready=False
        if files and ready and normalized:
            if st.button("Proses & gunakan dataset",type="primary"):
                try:
                    if synchronize and len(normalized)>1: data,notes=align_sources(normalized,tolerance_s=tolerance)
                    else:
                        from core.preprocessing import prepare_data
                        data,notes=prepare_data(pd.concat(normalized,ignore_index=True))
                    set_dataset(data,"Unggah CSV")
                    st.session_state.import_notes=notes
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
        for note in st.session_state.get("import_notes",[]): st.warning(note)
        sample=Path(__file__).parent.parent/"sample_data/demo_bldc.csv"
        if sample.exists(): st.download_button("Unduh contoh CSV simulasi",sample.read_bytes(),"demo_sessions.csv","text/csv")
    with inspect:
        if not empty_guard(frame):
            cols=st.columns(4)
            cols[0].metric("Sampel",f"{len(frame):,}")
            cols[1].metric("Kolom",str(len(frame.columns)))
            cols[2].metric("Timestamp awal",f"{frame.time_s.min():.2f} s")
            cols[3].metric("Timestamp akhir",f"{frame.time_s.max():.2f} s")
            st.dataframe(frame,width="stretch",hide_index=True)
            st.caption("Satuan internal: time_s [s], throttle_command_pct [%], rpm [rev/min], voltage_v [V], current_a [A], power_w [W].")
            if "is_steady_state" in frame:
                st.write(f"**Steady-state:** {int(frame.is_steady_state.sum())} sampel · **Transien/kandidat lain:** {int((~frame.is_steady_state).sum())} sampel. Klasifikasi berbasis kestabilan throttle dan perubahan RPM; tinjau sebelum kalibrasi.")
            st.dataframe(frame.groupby(["session_id","motor_id","test_id","throttle_command_pct"],dropna=False).agg(samples=("time_s","size"),rpm_mean=("rpm","mean"),power_mean_w=("power_w","mean")).reset_index(),width="stretch",hide_index=True)
            st.download_button("Unduh CSV yang telah diproses",frame.to_csv(index=False).encode("utf-8"),"processed_data.csv","text/csv")
            if st.button("Simpan ke riwayat eksperimen"):
                key=save_history(frame,{"source":st.session_state.source})
                st.success(f"Sesi tersimpan: {key}")
            st.caption("Cloud: riwayat hanya untuk sesi pengunjung ini dan dapat hilang ketika sesi/server berakhir. Unduh CSV untuk menyimpan hasil.")
    with history:
        records=dict(st.session_state.history)
        if AppConfig.from_env().mode=="local":
            from storage.repository import SessionRepository
            repository=SessionRepository()
            for item in repository.list_sessions():
                key=item.get("session_id",item.get("id"))
                if key not in records: records[key]={"frame":None,"metadata":item}
        if not records: st.info("Belum ada sesi tersimpan. Simpan dataset atau rekaman simulator terlebih dahulu.")
        for key,item in records.items():
            with st.expander(f"Sesi {key}"):
                st.json(item["metadata"])
                if st.button("Gunakan sesi ini",key=f"load_{key}"):
                    data=item["frame"]
                    if data is None: data=repository.load_session(key)
                    source="Data Demo" if data.is_simulated.any() else "Unggah CSV"
                    set_dataset(data,source)
                    st.rerun()
