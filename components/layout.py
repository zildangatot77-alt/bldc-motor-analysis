"""Dashboard shell and numerical summary cards."""
import html
import pandas as pd
import streamlit as st
from components.icons import icon_image
from components.theme import render_theme_switch


def render_topbar(pages,navigate):
    def search_changed():
        destination=st.session_state.get("_nav_search")
        if destination in pages: navigate(destination)
        st.session_state._nav_search=None
    with st.container(key="app_toolbar"):
        brand,search,appearance=st.columns([2.3,2.5,1.8],gap="medium",vertical_alignment="center")
        with brand:
            st.html(f'<div class="toolbar-brand"><span class="brand-mark">{icon_image("motor")}</span><div><div class="toolbar-product">BLDC Analytics Lab</div><div class="toolbar-caption">PrototypePerformance</div></div></div>')
        with search:
            st.selectbox("Cari menu",pages,index=None,placeholder="Cari menu atau fitur…",key="_nav_search",on_change=search_changed,label_visibility="collapsed")
        with appearance:
            render_theme_switch(key="header_theme")


def render_page_banner(page,description,frame):
    simulated=not frame.empty and frame.get("is_simulated",pd.Series(False,index=frame.index)).fillna(False).any()
    badge='<span class="badge demo">DEMO / SIMULASI</span>' if simulated else '<span class="badge">DATA EKSPERIMEN / IMPOR</span>'
    sessions=frame.session_id.nunique() if "session_id" in frame else 0
    motors=frame.motor_id.nunique() if "motor_id" in frame else 0
    st.html(f'<section class="dashboard-banner"><div class="banner-copy"><div class="banner-eyebrow">WORKSPACE / ANALISIS MOTOR</div><h1 class="banner-title">{html.escape(page)}</h1><p class="banner-description">{html.escape(description)}</p></div><div class="banner-meta">{badge}<span class="banner-metadata">{sessions} sesi &nbsp;·&nbsp; {motors} motor &nbsp;·&nbsp; {len(frame):,} sampel</span><span class="banner-metadata">Regresi Least Squares &amp; Integrasi Trapezoidal</span></div></section>')
    if simulated:
        st.caption("DEMO DATA — NOT MEASURED · Data simulasi untuk demonstrasi metode, bukan pengukuran motor nyata.")


def render_metric_cards(items):
    cards=[]
    for item in items:
        label=html.escape(item["label"])
        value=html.escape(str(item["value"]))
        footnote=html.escape(item.get("footnote",""))
        cards.append(f'<article class="metric-card"><span class="metric-icon">{icon_image(item["icon"])}</span><div class="metric-content"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-footnote">{footnote}</div></div></article>')
    st.html('<div class="metric-grid">'+''.join(cards)+'</div>')
