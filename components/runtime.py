"""Session-scoped UI state. No cached visitor datasets or hardware resources."""
import html
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from adapters.simulator import generate_demo
from core.integration import integrate_power
from core.regression import fit_linear
from core.evaluation import regression_metrics
from backend.config import AppConfig
from components.icons import icon_image
from components.layout import render_page_banner, render_metric_cards

MENU=["Ringkasan","Data Uji","Perhitungan","Grafik","Evaluasi","Interpretasi","Laporan"]
DESCRIPTIONS={"Ringkasan":"Lihat hasil utama dan mulai analisis motor Anda.","Data Uji":"Unggah, periksa, dan pilih data pengujian.","Perhitungan":"Hitung hubungan throttle–RPM dan konsumsi energi.","Grafik":"Lihat perubahan RPM, daya, dan energi secara interaktif.","Evaluasi":"Periksa ketepatan model dan hasil perhitungan.","Interpretasi":"Pahami temuan dan batas hasil pengujian.","Laporan":"Susun laporan dan unduh hasil analisis."}
LEGACY_MENU={"Overview":"Ringkasan","Data Management":"Data Uji","Numerical Computation":"Perhitungan","Visualization":"Grafik","Evaluation":"Evaluasi","Engineering Interpretation":"Interpretasi","Report":"Laporan"}
LEGACY_SOURCES={"Demo Simulation":"Data Demo","Offline CSV":"Unggah CSV","Local Real-Time":"Telemetri Lokal"}


def initialize():
    defaults={"screen":"dashboard","dataset":None,"source":"Data Demo","calibration":None,"history":{},"dataset_revision":0,"integration_gap_s":2.0,"page":"Ringkasan"}
    for k,v in defaults.items():
        if k not in st.session_state: st.session_state[k]=v
    if st.session_state.dataset is None: st.session_state.dataset=generate_demo()
    if "page" in st.session_state:
        st.session_state.page=LEGACY_MENU.get(st.session_state.page,st.session_state.page)
        if st.session_state.page not in MENU: st.session_state.page=MENU[0]
    st.session_state.source=LEGACY_SOURCES.get(st.session_state.source,st.session_state.source)


def navigate_to(page):
    if page not in MENU: raise ValueError("Menu tidak dikenal.")
    st.session_state.page=page


def set_dataset(frame,source):
    st.session_state.dataset=frame.copy()
    st.session_state.source=source
    st.session_state.dataset_revision+=1
    st.session_state.calibration=None
    st.session_state.pop("sample_demo",None)
    st.session_state.pop("import_notes",None)


def sidebar():
    navigation=[("Ringkasan","space_dashboard","ringkasan"),("Data Uji","folder_open","data"),("Perhitungan","calculate","compute"),("Grafik","monitoring","charts"),("Evaluasi","fact_check","evaluation"),("Interpretasi","lightbulb","interpretation"),("Laporan","description","report")]
    with st.sidebar:
        st.html(f'<div class="sidebar-brand"><span class="brand-mark">{icon_image("motor")}</span><div class="brand-copy">Prototype<span>Performance</span><div class="brand-sub">BLDC ANALYTICS LAB</div></div></div><div class="sidebar-workspace"><span class="workspace-avatar">PP</span><div><strong>Laboratorium Motor</strong><span>Workspace Metode Numerik</span></div></div>')
        with st.container(key="sidebar_navigation"):
            st.caption("MENU UTAMA")
            for label,icon,key in navigation:
                st.button(label,icon=f":material/{icon}:",key=f"nav_{key}",type="primary" if st.session_state.page==label else "tertiary",on_click=navigate_to,args=(label,),width="stretch")
        st.divider()
        frame=st.session_state.dataset.copy()
        revision=st.session_state.dataset_revision
        st.html(f'<div class="sidebar-source"><span>SUMBER DATA AKTIF</span><strong>{html.escape(st.session_state.source)}</strong><small>{len(frame):,} sampel tersedia</small></div>')
        with st.expander("Filter Pengujian",expanded=False):
            sessions=frame.session_id.astype(str).unique().tolist()
            chosen=st.multiselect("Sesi eksperimen",sessions,default=sessions,key=f"sessions_{revision}")
            frame=frame[frame.session_id.astype(str).isin(chosen)]
            motors=sorted(frame.motor_id.astype(str).unique().tolist())
            motor=st.selectbox("Motor",["Semua motor"]+motors,key=f"motor_{revision}")
            if motor!="Semua motor": frame=frame[frame.motor_id.astype(str)==motor]
            with st.expander("Pengaturan tambahan"):
                if not frame.empty:
                    lo,hi=float(frame.time_s.min()),float(frame.time_s.max())
                    if hi>lo:
                        span=st.slider("Rentang waktu (s)",lo,hi,(lo,hi),key=f"range_{revision}_{'_'.join(chosen)}_{motor}")
                        frame=frame[frame.time_s.between(*span)]
                types=frame.test_type.astype(str).unique().tolist()
                selected_types=st.multiselect("Kondisi / jenis uji",types,default=types,key=f"types_{revision}")
                frame=frame[frame.test_type.astype(str).isin(selected_types)]
                if "test_id" in frame:
                    ids=frame.test_id.astype(str).unique().tolist()
                    selected_ids=st.multiselect("Pengulangan tertentu (opsional)",ids,default=[],key=f"tests_{revision}",help="Kosong berarti semua pengulangan dipakai.")
                    if selected_ids: frame=frame[frame.test_id.astype(str).isin(selected_ids)]
                response=st.selectbox("Kondisi respons",["Semua sampel","Steady-state","Transien"],key=f"response_{revision}")
                if "is_steady_state" in frame and response!="Semua sampel":
                    frame=frame[frame.is_steady_state.eq(response=="Steady-state")]
        config=AppConfig.from_env()
        st.divider()
        st.caption("LINGKUNGAN KERJA")
        st.markdown("Uji Motor Lokal" if config.mode=="local" else "Analisis & Demo")
        st.caption("ArduPilot: belum terhubung" if "bench" not in st.session_state else f"ArduPilot: {st.session_state.bench.snapshot()['state']}")
        if st.button("Halaman pengenalan",icon=":material/info:",width="stretch"):
            st.session_state.screen="welcome"
            st.query_params["view"]="welcome"
            st.rerun()
    return st.session_state.page,frame


def page_header(page,frame):
    render_page_banner(page,DESCRIPTIONS[page],frame)


def with_energy(frame):
    if frame.empty: return frame.assign(energy_j=pd.Series(dtype=float),energy_wh=pd.Series(dtype=float))
    return integrate_dataset(frame).samples


def integrate_dataset(frame):
    return integrate_power(frame,max_gap_s=st.session_state.get("integration_gap_s",2.0))


def current_model(frame=None):
    c=st.session_state.calibration
    if c is None: return None
    if frame is not None and set(frame.motor_id.astype(str).unique())!={str(c["motor_id"])}: return None
    return c["model"]


def valid_regression(frame):
    f=frame.dropna(subset=["rpm","throttle_command_pct"])
    if "valid_flag" in f: f=f[f.valid_flag.astype(bool)]
    return f


def calibration_data(frame):
    f=valid_regression(frame)
    if "is_steady_state" in f: f=f[f.is_steady_state.fillna(False).astype(bool)]
    return f


def calibrate(frame,sessions,motor):
    f=calibration_data(frame)
    f=f[f.session_id.astype(str).isin(sessions)&(f.motor_id.astype(str)==str(motor))]
    model=fit_linear(f.throttle_command_pct,f.rpm)
    st.session_state.calibration={"model":model,"sessions":list(sessions),"motor_id":str(motor),"sample_count":len(f),"throttle_min":float(f.throttle_command_pct.min()),"throttle_max":float(f.throttle_command_pct.max()),"is_simulated":bool(f.is_simulated.any()),"revision":st.session_state.dataset_revision,"created_at":datetime.now(timezone.utc).isoformat()}
    return model


def metrics_for(frame,validation_only=False):
    model=current_model(frame)
    f=valid_regression(frame)
    c=st.session_state.calibration
    if model is None: return None,f
    if validation_only: f=f[~f.session_id.astype(str).isin(c["sessions"])]
    if f.empty: return None,f
    return regression_metrics(f.rpm,model.predict(f.throttle_command_pct)),f


def kpis(frame):
    result=integrate_dataset(frame)
    metrics,_=metrics_for(frame,True)
    has_energy=not result.intervals.empty and result.intervals.included.any()
    observed=frame[frame.valid_flag.astype(bool)] if "valid_flag" in frame else frame
    items=[
        {"label":"RPM maksimum","value":f"{observed.rpm.max():,.0f}" if observed.rpm.notna().any() else "—","icon":"speed","footnote":"Putaran tertinggi teramati"},
        {"label":"RPM rata-rata","value":f"{observed.rpm.mean():,.0f}" if observed.rpm.notna().any() else "—","icon":"average","footnote":"Dari sampel pengukuran valid"},
        {"label":"Daya maksimum","value":f"{observed.power_w.max():,.1f} W" if observed.power_w.notna().any() else "—","icon":"power","footnote":"Daya listrik input teramati"},
        {"label":"Energi teramati","value":f"{result.energy_wh:.3f} Wh" if has_energy else "—","icon":"energy","footnote":"Subtotal interval waktu valid"},
        {"label":"Jumlah sampel","value":f"{len(frame):,}","icon":"samples","footnote":f"{frame.session_id.nunique()} sesi · {frame.motor_id.nunique()} motor"},
        {"label":"RMSE validasi","value":f"{metrics['rmse']:,.1f} RPM" if metrics else "—","icon":"target","footnote":"Sesi validasi terpisah" if metrics else "Kalibrasikan model terlebih dahulu"},
    ]
    render_metric_cards(items)
    return result


def empty_guard(frame):
    if frame.empty:
        st.info("Belum ada data pada pilihan ini. Sesuaikan filter atau unggah CSV melalui Data Uji.")
        return True
    return False


def save_history(frame,metadata=None):
    from uuid import uuid4
    from storage.repository import SessionRepository
    meta=metadata or {}
    if AppConfig.from_env().mode=="local":
        key=SessionRepository().save_session(frame,meta)
    else: key=str(uuid4())
    st.session_state.history[key]={"frame":frame.copy(),"metadata":meta,"sample_count":len(frame)}
    return key
