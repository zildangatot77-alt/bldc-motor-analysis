import streamlit as st
from components.charts import time_chart,regression_chart,residual_chart,CONFIG
from components.runtime import empty_guard,current_model,integrate_dataset


def render(frame):
    if empty_guard(frame): return
    model=current_model(frame)
    integration=integrate_dataset(frame)
    data=integration.samples
    for note in integration.warnings: st.warning(note)
    st.caption("Gunakan filter pada sidebar. Klik legenda untuk menampilkan atau menyembunyikan kurva; zoom dengan drag dan unduh PNG melalui ikon kamera pada grafik.")
    selected=st.multiselect("Grafik yang ditampilkan",["Throttle vs RPM","RPM vs waktu","Tegangan vs waktu","Arus vs waktu","Daya vs waktu","Energi kumulatif","Residual regresi","Perbandingan sesi"],default=["Throttle vs RPM","RPM vs waktu","Daya vs waktu","Energi kumulatif"])
    for start in range(0,len(selected),2):
        cols=st.columns(2)
        for col,chart in zip(cols,selected[start:start+2]):
            with col:
                st.subheader(chart)
                fields={"RPM vs waktu":("rpm","RPM"),"Tegangan vs waktu":("voltage_v","Tegangan (V)"),"Arus vs waktu":("current_a","Arus (A)"),"Daya vs waktu":("power_w","Daya (W)"),"Energi kumulatif":("energy_wh","Energi (Wh)"),"Perbandingan sesi":("rpm","RPM per sesi")}
                if chart=="Throttle vs RPM": fig=regression_chart(data,model)
                elif chart=="Residual regresi":
                    if model is None:
                        st.info("Kalibrasikan model pada Perhitungan untuk menampilkan residual.")
                        continue
                    fig=residual_chart(data,model)
                else: fig=time_chart(data,*fields[chart])
                st.plotly_chart(fig,width="stretch",config=CONFIG,key=f"vis_{chart}")
    if len(data.session_id.unique())>1:
        st.subheader("Ringkasan perbandingan sesi")
        valid=data[data.valid_flag.astype(bool)] if "valid_flag" in data else data
        st.dataframe(valid.groupby(["session_id","motor_id"],as_index=False).agg(samples=("time_s","size"),max_rpm=("rpm","max"),mean_rpm=("rpm","mean"),max_power_w=("power_w","max"),observed_energy_wh=("energy_wh","max")),hide_index=True,width="stretch")
        st.caption("Bandingkan sesi dengan durasi, rentang throttle, sumber sensor, dan kondisi beban yang setara.")
