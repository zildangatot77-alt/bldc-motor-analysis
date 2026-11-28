"""PrototypePerformance — Streamlit entry point."""
import streamlit as st

st.set_page_config(page_title="PrototypePerformance | BLDC Analytics Lab", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

from components.theme import apply_theme
from components.landing import render_landing
from components.runtime import initialize, sidebar, page_header, MENU, navigate_to
from components.layout import render_topbar
from views import overview, data_management, numerical, visualization, evaluation, interpretation, report

initialize()
apply_theme()
render_topbar(MENU,navigate_to)

requested_view = st.query_params.get("view")
if requested_view in {"dashboard", "welcome"}:
    st.session_state.screen = requested_view

if st.session_state.screen == "welcome":
    render_landing()
else:
    page, frame = sidebar()
    page_header(page, frame)
    routes = {
        "Ringkasan": overview.render,
        "Data Uji": data_management.render,
        "Perhitungan": numerical.render,
        "Grafik": visualization.render,
        "Evaluasi": evaluation.render,
        "Interpretasi": interpretation.render,
        "Laporan": report.render,
    }
    routes[page](frame)
    st.html('<div class="app-footer">PROTOTYPEPERFORMANCE <span>BLDC ANALYTICS LAB · METODE NUMERIK</span></div>')
