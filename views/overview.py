import time
import pandas as pd
import streamlit as st
from adapters.simulator import generate_demo
from components.charts import time_chart, regression_chart, CONFIG
from components.runtime import empty_guard,kpis,current_model,set_dataset,save_history,navigate_to
from components.help import render_quick_start
from backend.config import AppConfig
from components.demo_pack import render_complete_demo


def render(frame):
    summary,demo,live=st.tabs(["Ringkasan","Simulasi Motor","Uji Motor Lokal"])
    with summary:
        render_complete_demo()
        if not empty_guard(frame):
            result=kpis(frame)
            for note in result.warnings: st.warning(note)
            with st.container(key="analysis_controls"):
                source_column,load_column,model_column,report_column=st.columns([2,1.3,1.2,1.2],gap="small",vertical_alignment="bottom")
                with source_column:
                    choices=["Data Demo","Unggah CSV","Telemetri Lokal"]
                    source=st.selectbox("Sumber data",choices,index=choices.index(st.session_state.source) if st.session_state.source in choices else 0)
                with load_column:
                    if source=="Data Demo":
                        if st.button("Muat ulang demo",icon=":material/refresh:",width="stretch"):
                            set_dataset(generate_demo(),source)
                            st.rerun()
                    elif source=="Unggah CSV":
                        st.button("Buka impor CSV →",icon=":material/upload_file:",on_click=navigate_to,args=("Data Uji",),width="stretch")
                    else: st.caption("Buka tab Uji Motor Lokal untuk menghubungkan perangkat.")
                with model_column:
                    st.button("Hitung Model",icon=":material/calculate:",on_click=navigate_to,args=("Perhitungan",),width="stretch")
                with report_column:
                    st.button("Buat Laporan",icon=":material/description:",type="primary",on_click=navigate_to,args=("Laporan",),width="stretch")
            left,right=st.columns([1.4,1],gap="medium")
            with left:
                with st.container(border=True):
                    st.markdown("**Respons putaran motor**")
                    st.caption("Perubahan RPM selama pengujian")
                    st.plotly_chart(time_chart(frame,"rpm","RPM"),width="stretch",config=CONFIG,key="overview_rpm")
            with right:
                with st.container(border=True):
                    st.markdown("**Karakteristik throttle–RPM**")
                    st.caption("Data aktual dan model kalibrasi")
                    st.plotly_chart(regression_chart(frame,current_model(frame)),width="stretch",config=CONFIG,key="overview_reg")
            left,right=st.columns(2,gap="medium")
            with left:
                with st.container(border=True):
                    st.markdown("**Profil daya listrik**")
                    st.plotly_chart(time_chart(result.samples,"power_w","Daya (W)"),width="stretch",config=CONFIG,key="overview_power")
            with right:
                with st.container(border=True):
                    st.markdown("**Energi kumulatif per sesi**")
                    st.plotly_chart(time_chart(result.samples,"energy_wh","Energi (Wh)"),width="stretch",config=CONFIG,key="overview_energy")
            render_quick_start()
            with st.expander("Ringkasan sesi & kualitas data"):
                st.dataframe(frame.groupby(["session_id","motor_id"],as_index=False).agg(samples=("time_s","size"),start_s=("time_s","min"),end_s=("time_s","max"),max_rpm=("rpm","max"),max_power_w=("power_w","max")),hide_index=True,width="stretch")
    with demo: render_demo()
    with live: render_local()


def render_local():
    config=AppConfig.from_env()
    st.subheader("Uji Motor Lokal")
    if config.mode!="local" or config.bind_address not in {"127.0.0.1","::1","localhost"}:
        st.info("Kendali motor tersedia hanya pada backend lokal di komputer test bench. Cloud dapat menjalankan analisis CSV dan simulasi tanpa hardware.")
        st.caption(config.block_reason)
        st.markdown("Panduan aktivasi dan pemeriksaan SITL tersedia pada `docs/ARDUPILOT.md`. Port COM/USB laptop tidak dapat diakses oleh hosting cloud.")
        return
    if not config.actuation_allowed:
        st.info(f"Pemantauan lokal read-only tersedia. Kendali motor belum aktif: {config.block_reason}")
    from backend.controller import LocalTestBench
    if "bench" not in st.session_state: st.session_state.bench=LocalTestBench(config)
    bench=st.session_state.bench
    cols=st.columns([2,1,1,1])
    endpoint=cols[0].text_input("Port / endpoint MAVLink","COM3")
    baud=cols[1].selectbox("Baud rate",[115200,57600,921600])
    with cols[2]:
        st.write("")
        if st.button("Hubungkan",width="stretch"):
            try: bench.connect(endpoint,baud)
            except Exception as exc: st.error(str(exc))
    with cols[3]:
        st.write("")
        if st.button("Putuskan",width="stretch"):
            try: bench.disconnect()
            except Exception as exc: st.error(str(exc))
    st.warning("Tanpa propeller. Dudukan kuat. Operator di lokasi dengan pemutus daya fisik. Stop software tidak menjamin motor telah berhenti setelah koneksi terputus.")
    with st.form("operator_motor_test",clear_on_submit=True):
        cols=st.columns(3)
        motor=cols[0].number_input("Nomor motor pada urutan Motor Test",min_value=1,max_value=8,value=1,step=1)
        throttle=cols[1].number_input("Perintah (%)",min_value=0.0,max_value=float(config.max_throttle_pct),value=min(5.0,float(config.max_throttle_pct)),step=.5)
        duration=cols[2].number_input("Durasi (s)",min_value=.5,max_value=float(config.max_duration_s),value=min(3.0,float(config.max_duration_s)),step=.5)
        confirmations={}
        for name,label in [("propeller_removed","Seluruh propeller telah dilepas"),("mount_secure","Motor terpasang pada dudukan yang kuat"),("operator_present","Saya berada di lokasi dan mengawasi pengujian"),("emergency_cutoff","Pemutus daya darurat fisik tersedia dan dapat dijangkau"),("mapping_verified","Nomor motor, index ESC, dan output telah diverifikasi"),("firmware_verified","Firmware ArduCopter dan dukungan Motor Test telah diverifikasi melalui SITL")]:
            confirmations[name]=st.checkbox(label,key=f"confirm_{name}")
        submitted=st.form_submit_button("Mulai Uji Motor",type="primary",disabled=not config.actuation_allowed)
    if submitted:
        try:
            bench.prepare(confirmations,motor_id=int(motor))
            bench.start_test(motor_id=int(motor),throttle_pct=throttle,duration_s=duration,confirmations=confirmations)
        except Exception as exc: st.error(str(exc))
    a,b=st.columns(2)
    with a:
        if st.button("Hentikan Uji",width="stretch"):
            try: bench.request_stop()
            except Exception as exc: st.error(str(exc))
    with b:
        if st.button("Simpan Sesi",width="stretch"):
            data=bench.data_frame()
            if data.empty: st.info("Belum ada sampel yang dapat disimpan.")
            else:
                from core.preprocessing import prepare_data
                data,_=prepare_data(data)
                save_history(data,{"source":"Telemetri Lokal"})
                set_dataset(data,"Telemetri Lokal")
                st.rerun()
    local_monitor(bench)


@st.fragment(run_every=1.0)
def local_monitor(bench):
    status=bench.snapshot()
    st.write(f"**Status: {status['state']}** · {status.get('message','')}")
    st.caption(f"Firmware: {status.get('firmware','—')} · Target system/component: {status.get('target_system','—')}/{status.get('target_component','—')} · Mapping ESC: {status.get('esc_motor_map',{})}")
    telemetry_age=status.get('telemetry_age_s')
    st.caption(f"Umur telemetri: {telemetry_age:.2f} s" if telemetry_age is not None else "Telemetri motor belum tersedia.")
    cols=st.columns(4)
    cols[0].metric("Heartbeat age",f"{status.get('heartbeat_age_s',0):.1f} s" if status.get('heartbeat_age_s') is not None else "—")
    cols[1].metric("Energi",f"{status.get('energy_j',0):.2f} J")
    latest=status.get("latest") or {}
    if latest.get('current_source'): st.caption(f"Sensor listrik: {latest['current_source']}")
    cols[2].metric("RPM aktual",f"{latest['rpm']:.0f}" if latest.get("rpm") is not None else "—")
    model=current_model()
    calibration=st.session_state.calibration
    compatible=bool(model and calibration and not calibration['is_simulated'] and str(latest.get('motor_id',''))==calibration['motor_id'])
    predicted=float(model.predict([latest.get("throttle_command_pct",0)])[0]) if compatible and latest else None
    cols[3].metric("RPM prediksi",f"{predicted:.0f}" if predicted is not None else "Belum dikalibrasi")
    data=bench.data_frame()
    if not data.empty:
        from core.preprocessing import prepare_data
        checked,_=prepare_data(data)
        stable=bool(checked.is_steady_state.iloc[-1])
        if predicted is not None and latest.get("rpm") is not None:
            if stable: st.metric("Residual setelah stabil",f"{latest['rpm']-predicted:+.1f} RPM")
            else: st.caption("Motor masih transien; residual steady-state belum ditampilkan.")
        elif calibration and calibration['is_simulated']:
            st.caption("Model aktif berasal dari simulasi. Kalibrasikan dengan pengukuran motor ini untuk prediksi pada hardware.")
        st.plotly_chart(time_chart(data,"rpm","RPM"),width="stretch",config=CONFIG,key="local_rpm")
        st.plotly_chart(time_chart(data,"power_w","Daya (W)"),width="stretch",config=CONFIG,key="local_power")
        st.download_button("Unduh CSV telemetri",data.to_csv(index=False).encode("utf-8"),"telemetry_session.csv","text/csv")


def render_demo():
    st.warning("DEMO DATA — NOT MEASURED · Simulator empiris orde satu, seed tetap. Tidak mengirim perintah MAVLink.")
    from backend.simulation import DemoSession
    if "simulator" not in st.session_state:
        config=AppConfig.from_env()
        st.session_state.simulator=DemoSession(log_directory="data/demo" if config.mode=="local" else None)
    simulator=st.session_state.simulator
    cols=st.columns([2,1,1,1])
    throttle=cols[0].slider("Virtual throttle (%)",0,100,35,key="virtual_throttle")
    duration=cols[1].number_input("Durasi demo (s)",min_value=2,max_value=120,value=20)
    with cols[2]:
        st.write("")
        if st.button("Mulai Simulasi",type="primary",width="stretch"):
            try: simulator.start(throttle=throttle,duration_s=duration)
            except Exception as exc: st.error(str(exc))
    with cols[3]:
        st.write("")
        if st.button("Hentikan Simulasi",width="stretch"): simulator.stop()
    simulator.set_throttle(throttle)
    demo_monitor(simulator)
    if st.button("Gunakan sesi demo untuk analisis",width="stretch"):
        data=simulator.data_frame()
        if data.empty: st.info("Jalankan demo terlebih dahulu.")
        else:
            from core.preprocessing import prepare_data
            data,_=prepare_data(data)
            save_history(data,{"source":"Data Demo","is_simulated":True})
            set_dataset(data,"Data Demo")
            st.rerun()


@st.fragment(run_every=1.0)
def demo_monitor(simulator):
    snapshot=simulator.snapshot()
    st.caption(f"Status: {snapshot.get('state','READY')} · Seed 42 · Data dicatat oleh worker terpisah dari refresh UI")
    data=simulator.data_frame()
    if data.empty: st.info("Atur throttle virtual, lalu klik Mulai Simulasi.")
    else:
        latest=data.iloc[-1]
        cols=st.columns(4)
        for col,label,value in zip(cols,["RPM simulasi","Tegangan","Daya","Energi"],[f"{latest.rpm:,.0f}",f"{latest.voltage_v:.2f} V",f"{latest.power_w:.2f} W",f"{latest.energy_j:.2f} J"]): col.metric(label,value)
        a,b=st.columns(2)
        with a: st.plotly_chart(time_chart(data,"rpm","RPM simulasi"),width="stretch",config=CONFIG,key="sim_rpm")
        with b: st.plotly_chart(time_chart(data,"power_w","Daya simulasi (W)"),width="stretch",config=CONFIG,key="sim_power")
        st.download_button("Unduh CSV simulasi",data.to_csv(index=False).encode("utf-8"),"demo_live.csv","text/csv",key="demo_live_csv")
