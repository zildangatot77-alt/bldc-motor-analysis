import numpy as np
import pandas as pd
import streamlit as st
from components.runtime import empty_guard,current_model,metrics_for,integrate_dataset
from components.charts import residual_chart,CONFIG


def render(frame):
    if empty_guard(frame): return
    reg,integ=st.tabs(["Evaluasi regresi","Verifikasi integrasi"])
    with reg:
        model=current_model(frame)
        if model is None: st.info("Kalibrasikan model untuk satu motor di Perhitungan terlebih dahulu.")
        else:
            metrics,validation=metrics_for(frame,True)
            calibration=st.session_state.calibration
            st.caption(f"Sesi kalibrasi: {', '.join(calibration['sessions'])} · {calibration['sample_count']} sampel. Sesi validasi pada filter ini: {', '.join(validation.session_id.astype(str).unique()) or 'tidak ada'}.")
            if metrics is None:
                st.warning("Tidak ada sesi validasi independen. Tambahkan pengulangan eksperimen; data kalibrasi tidak dilaporkan sebagai validasi.")
            else:
                st.caption(f"Cakupan validasi: {int(validation.is_steady_state.sum())} sampel steady-state dan {int((~validation.is_steady_state).sum())} sampel transien. Pilih Kondisi respons pada sidebar untuk mengevaluasi model statis hanya pada steady-state.")
                cols=st.columns(4)
                cols[0].metric("RMSE",f"{metrics['rmse']:.3f} RPM")
                cols[1].metric("MAE",f"{metrics['mae']:.3f} RPM")
                cols[2].metric("R²",f"{metrics['r_squared']:.6f}" if metrics['r_squared'] is not None else "Tidak terdefinisi")
                cols[3].metric("Sampel validasi",len(validation))
                st.plotly_chart(residual_chart(validation,model),width="stretch",config=CONFIG)
                table=validation[["session_id","motor_id","time_s","throttle_command_pct","rpm"]].copy()
                table["predicted_rpm"]=model.predict(table.throttle_command_pct)
                table["residual_rpm"]=table.rpm-table.predicted_rpm
                table["absolute_error_rpm"]=abs(table.residual_rpm)
                table["relative_error_pct"]=np.where(table.rpm.abs()>0,table.absolute_error_rpm/table.rpm.abs()*100,np.nan)
                st.dataframe(table,hide_index=True,width="stretch")
                st.download_button("Unduh evaluasi regresi",table.to_csv(index=False).encode("utf-8"),"validation_results.csv","text/csv")
                st.caption("Residual = aktual − prediksi. Error relatif tidak didefinisikan pada RPM nol. R² tidak mengukur akurasi sensor.")
    with integ:
        result=integrate_dataset(frame)
        absolute=abs(result.energy_j-result.numpy_energy_j)
        relative=absolute/abs(result.numpy_energy_j)*100 if result.numpy_energy_j else None
        st.dataframe(pd.DataFrame({"Metode":["Trapezoidal manual","NumPy (interval valid yang sama)"],"Energi (J)":[result.energy_j,result.numpy_energy_j],"Energi (Wh)":[result.energy_wh,result.numpy_energy_j/3600]}),hide_index=True,width="stretch")
        a,b=st.columns(2)
        a.metric("Selisih absolut",f"{absolute:.4e} J")
        b.metric("Selisih relatif",f"{relative:.4e}%" if relative is not None else "Tidak terdefinisi")
        for note in result.warnings: st.warning(note)
        st.info("Kesesuaian terhadap NumPy memverifikasi implementasi algoritma pada data yang sama. Validasi akurasi sensor memerlukan alat ukur independen yang terkalibrasi.")
        reference=st.number_input("Energi alat ukur independen (J), opsional",min_value=0.,value=0.,step=1.)
        confirmed=st.checkbox("Referensi mengukur rangkaian, rentang waktu, dan sesi yang sama")
        if reference>0 and confirmed:
            st.metric("Selisih terhadap referensi",f"{abs(result.energy_j-reference):.4f} J",delta=f"{(result.energy_j-reference)/reference*100:+.3f}%",delta_color="off")
            st.session_state.reference_energy_j=reference
        else: st.session_state.reference_energy_j=None
