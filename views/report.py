import json
import streamlit as st
from reports.pdf import generate_report
from core.interpretation import engineering_interpretation
from components.runtime import empty_guard,current_model,metrics_for,with_energy,integrate_dataset


def calculation_signature(frame):
    calibration=st.session_state.calibration
    model=current_model(frame)
    payload={"model":model.to_dict() if model else None,"metadata":{k:v for k,v in (calibration or {}).items() if k!="model"},"reference_energy_j":st.session_state.get("reference_energy_j"),"integration_max_gap_s":st.session_state.integration_gap_s}
    return json.dumps(payload,sort_keys=True,default=str)


def render(frame):
    if empty_guard(frame): return
    st.subheader("Laporan eksperimen")
    st.caption("Lengkapi identitas, lalu susun laporan dari dataset dan model yang aktif. Filter sidebar menentukan data yang disertakan.")
    with st.form("report_identity"):
        experiment=st.text_input("Nama eksperimen","Evaluasi karakteristik motor BLDC")
        a,b=st.columns(2)
        operator=a.text_input("Nama peneliti / operator",placeholder="Nama dan NIM")
        motor=b.text_input("Konfigurasi motor",placeholder="Model, KV, nomor motor")
        a,b=st.columns(2)
        esc=a.text_input("Konfigurasi ESC",placeholder="Model, protokol, rating")
        condition=b.text_input("Kondisi eksperimen","Tanpa propeller / sesuaikan dengan kondisi aktual")
        submitted=st.form_submit_button("Buat Laporan PDF",type="primary")
    if submitted:
        model=current_model(frame)
        metrics,validation=metrics_for(frame,True)
        integration=integrate_dataset(frame)
        interpretation=engineering_interpretation(frame,model=model,metrics=metrics,integration=integration)
        meta={"experiment_name":experiment,"operator":operator,"motor":motor,"esc":esc,"condition":condition,"source":st.session_state.source,"calibration_count":st.session_state.calibration['sample_count'] if model else 0,"validation_count":len(validation) if metrics else 0,"calibration_sessions":st.session_state.calibration['sessions'] if model else [],"validation_sessions":validation.session_id.astype(str).unique().tolist() if metrics else [],"reference_energy_j":st.session_state.get("reference_energy_j"),"interpretation":interpretation,"integration_max_gap_s":st.session_state.integration_gap_s}
        try:
            pdf=generate_report(frame,model=model,metrics=metrics,integration=integration,metadata=meta)
            st.session_state.report_artifact={"pdf":pdf,"revision":st.session_state.dataset_revision,"signature":frame.to_csv(index=False),"calculation_signature":calculation_signature(frame)}
            st.success("Laporan siap diunduh. Grafik dalam PDF dibuat dari dataset aktif.")
        except (ValueError,TypeError) as exc: st.error(f"Laporan tidak dapat disusun: {exc}")
    artifact=st.session_state.get("report_artifact")
    if artifact:
        if artifact["revision"]==st.session_state.dataset_revision and artifact["signature"]==frame.to_csv(index=False) and artifact.get("calculation_signature")==calculation_signature(frame):
            st.download_button("Unduh Laporan PDF",artifact["pdf"],"PrototypePerformance_Laporan.pdf","application/pdf",type="primary")
        else: st.info("Dataset atau filter berubah. Susun ulang laporan agar sesuai dengan data aktif.")
    st.divider()
    st.subheader("Ekspor data")
    a,b=st.columns(2)
    with a: st.download_button("CSV hasil pengolahan + energi",with_energy(frame).to_csv(index=False).encode("utf-8"),"processed_results.csv","text/csv",width="stretch")
    with b: st.download_button("CSV data sesi lengkap",st.session_state.dataset.to_csv(index=False).encode("utf-8"),"full_session.csv","text/csv",width="stretch")
    st.caption("Grafik PNG dapat diunduh melalui ikon kamera pada menu Grafik. Semua data simulasi tetap diberi label pada laporan dan ekspor.")
