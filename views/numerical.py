from dataclasses import asdict
import json
import numpy as np
import pandas as pd
import streamlit as st
from components.charts import regression_chart,time_chart,CONFIG
from components.runtime import empty_guard,calibrate,current_model,calibration_data,metrics_for
from core.integration import integrate_power


def render(frame):
    if empty_guard(frame): return
    regression,integration=st.tabs(["Regresi RPM","Energi Listrik"])
    with regression: render_regression(frame)
    with integration: render_integration(frame)


def render_regression(frame):
    st.subheader("Model karakteristik throttle–RPM")
    st.caption("Regresi mempelajari hubungan persentase throttle dengan RPM. Perhitungan Least Squares dilakukan manual, lalu diperiksa dengan NumPy.")
    candidates=calibration_data(frame)
    motors=sorted(frame.motor_id.astype(str).unique())
    a,b=st.columns([1,2])
    motor=a.selectbox("Motor untuk model",motors)
    sessions=frame[frame.motor_id.astype(str)==motor].session_id.astype(str).unique().tolist()
    training=b.multiselect("Sesi kalibrasi (steady-state)",sessions,default=sessions[:1])
    selected=candidates[candidates.session_id.astype(str).isin(training)&(candidates.motor_id.astype(str)==motor)]
    st.caption(f"Kandidat kalibrasi: {len(selected)} sampel steady-state. Sesi lain menjadi data validasi; tidak ada pembagian acak antar sampel yang berdekatan.")
    if st.button("Hitung & Simpan Model",type="primary"):
        try:
            calibrate(frame,training,motor)
            st.success("Model tersimpan untuk sesi pengunjung ini.")
        except ValueError as exc: st.error(str(exc))
    with st.expander("Buka model kalibrasi tersimpan (JSON)"):
        st.caption("Metadata motor, sesi, rentang kalibrasi, dan status simulasi ikut diverifikasi. Provenans file tetap merupakan tanggung jawab operator.")
        uploaded=st.file_uploader("File model PrototypePerformance",type=["json"],key="model_upload")
        if uploaded and st.button("Gunakan model dari file"):
            from components.model_io import calibration_from_json
            try:
                st.session_state.calibration=calibration_from_json(uploaded.getvalue(),st.session_state.dataset_revision)
                st.success("Model dimuat. Pilih motor yang sesuai pada sidebar untuk melihat atau menggunakannya.")
            except (ValueError,TypeError) as exc: st.error(str(exc))
    model=current_model(frame)
    if model is None:
        st.info("Pilih satu motor dan sedikitnya satu sesi dengan beberapa level throttle. Klik Hitung & Simpan Model.")
        st.plotly_chart(regression_chart(frame),width="stretch",config=CONFIG)
        return
    meta=st.session_state.calibration
    if meta.get("imported"):
        st.warning("Model berasal dari file kalibrasi eksternal. Pemisahan sesi validasi ditentukan dari Session ID yang tercatat; pastikan ID tidak dipakai ulang untuk eksperimen berbeda.")
    st.latex(r"\widehat{RPM}=a x+b,\qquad a=\frac{n\sum xy-\sum x\sum y}{n\sum x^2-(\sum x)^2},\quad b=\frac{\sum y-a\sum x}{n}")
    st.success(f"RPM prediksi = {model.slope:.6f} × throttle (%) {model.intercept:+.6f}")
    cols=st.columns(4)
    cols[0].metric("Slope a",f"{model.slope:.6f}")
    cols[1].metric("Intercept b",f"{model.intercept:.4f}")
    cols[2].metric("Sampel kalibrasi",meta["sample_count"])
    metrics,validation=metrics_for(frame,True)
    cols[3].metric("Sampel validasi",len(validation))
    st.plotly_chart(regression_chart(frame,model),width="stretch",config=CONFIG,key="numerical_regression")
    with st.expander("Lihat rumus, perhitungan, dan pembanding NumPy",expanded=False):
        st.json(model.sums)
        st.dataframe(pd.DataFrame({"Koefisien":["a","b"],"Manual":[model.slope,model.intercept],"NumPy":[model.numpy_slope,model.numpy_intercept],"Selisih absolut":[abs(model.slope-model.numpy_slope),abs(model.intercept-model.numpy_intercept)]}),hide_index=True,width="stretch")
        st.caption(f"Kalibrasi: {', '.join(meta['sessions'])} · Motor {meta['motor_id']} · Rentang {meta['throttle_min']:.1f}–{meta['throttle_max']:.1f}% · {'Demo / Simulasi' if meta['is_simulated'] else 'CSV / Eksperimen'}")
    a,b=st.columns(2)
    with a: throttle=st.number_input("Throttle untuk prediksi (%)",min_value=0.,max_value=100.,value=40.,step=1.)
    with b: st.metric("Prediksi RPM",f"{float(model.predict([throttle])[0]):,.1f}")
    if not meta["throttle_min"]<=throttle<=meta["throttle_max"]: st.warning("Prediksi berada di luar rentang kalibrasi: ini adalah ekstrapolasi yang belum tervalidasi.")
    if metrics: st.info(f"Pada sesi validasi terpisah: RMSE {metrics['rmse']:.2f} RPM · MAE {metrics['mae']:.2f} RPM. Tinjau Evaluasi untuk residual dan interpretasi.")
    else: st.warning("Tidak ada sesi validasi terpisah pada filter ini. Kesesuaian data kalibrasi belum membuktikan generalisasi model.")
    payload={"schema_version":1,"model":model.to_dict(),"metadata":{k:v for k,v in meta.items() if k!="model"}}
    st.download_button("Unduh model & metadata (JSON)",json.dumps(payload,indent=2,default=str),"calibration_model.json","application/json")


def render_integration(frame):
    st.subheader("Konsumsi energi listrik")
    st.latex(r"P_i=V_i I_i,\qquad E_i=\frac{P_i+P_{i+1}}{2}(t_{i+1}-t_i),\qquad E=\sum E_i,\quad E_{Wh}=E_J/3600")
    if "_integration_gap_s" not in st.session_state:
        st.session_state._integration_gap_s=st.session_state.integration_gap_s
    def save_gap():
        st.session_state.integration_gap_s=st.session_state._integration_gap_s
    max_gap=st.number_input("Gap maksimum yang boleh diintegrasikan (s)",min_value=.01,max_value=3600.,step=.1,key="_integration_gap_s",on_change=save_gap)
    st.caption("Batas gap ini juga digunakan pada Ringkasan, Grafik, Evaluasi, Interpretasi, ekspor CSV, dan PDF.")
    result=integrate_power(frame,max_gap_s=max_gap)
    cols=st.columns(4)
    cols[0].metric("Trapezoidal manual",f"{result.energy_j:,.4f} J")
    cols[1].metric("Energi teramati",f"{result.energy_wh:.6f} Wh")
    cols[2].metric("NumPy",f"{result.numpy_energy_j:,.4f} J")
    cols[3].metric("Selisih absolut",f"{abs(result.energy_j-result.numpy_energy_j):.3e} J")
    for note in result.warnings: st.warning(note)
    available=[c for c in ["session_id","motor_id","voltage_source","current_source"] if c in frame]
    st.dataframe(frame[available].drop_duplicates(),hide_index=True,width="stretch")
    st.caption("Arus battery monitor mencakup beban sistem. Energi input ESC tidak langsung menunjukkan efisiensi mekanik motor. Interval tidak valid tidak diisi dengan interpolasi tersembunyi.")
    a,b=st.columns(2)
    with a: st.plotly_chart(time_chart(result.samples,"power_w","Daya (W)"),width="stretch",config=CONFIG,key="integration_power")
    with b: st.plotly_chart(time_chart(result.samples,"energy_wh","Energi (Wh)"),width="stretch",config=CONFIG,key="integration_energy")
    with st.expander("Lihat kontribusi energi tiap interval"):
        st.dataframe(result.intervals,width="stretch",hide_index=True)
    st.download_button("Unduh tabel integrasi CSV",result.intervals.to_csv(index=False).encode("utf-8"),"trapezoidal_intervals.csv","text/csv")
