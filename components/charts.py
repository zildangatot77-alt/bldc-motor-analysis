"""Interactive figures following the visitor's current native light/dark mode."""
import numpy as np
import plotly.graph_objects as go
from components.theme import current_theme

COLORS=["#2f6fed","#0c9188","#d89028","#7861c9","#d35272"]
DARK_COLORS=["#f25460","#35c9b5","#e6ac52","#a38ae8","#70a7ff"]
CONFIG={"displaylogo":False,"toImageButtonOptions":{"format":"png","scale":2,"filename":"prototypeperformance"}}


def series_colors():
    return DARK_COLORS if current_theme()=="dark" else COLORS


def style(fig,y_label,title=None):
    dark=current_theme()=="dark"
    background="#1b1f2a" if dark else "#ffffff"
    ink="#d7e0ef" if dark else "#53647a"
    heading="#f0f4fa" if dark else "#24324b"
    border="#303645" if dark else "#e2e8f2"
    fig.update_layout(template="plotly_dark" if dark else "plotly_white",paper_bgcolor=background,plot_bgcolor=background,font=dict(family="Segoe UI, Arial",color=ink,size=12),margin=dict(l=15,r=15,t=46 if title else 26,b=30),height=320,title=dict(text=title,font=dict(size=15,color=heading)),legend=dict(orientation="h",y=1.16,x=0,font=dict(size=11,color=ink)),hovermode="x unified",hoverlabel=dict(bgcolor=background,bordercolor=border,font=dict(color=heading,size=12)),colorway=series_colors())
    fig.update_xaxes(gridcolor=border,linecolor=border,zeroline=False)
    fig.update_yaxes(title=y_label,gridcolor=border,linecolor=border,zeroline=False)
    return fig


def time_chart(frame,field,label,title=None):
    fig=go.Figure()
    colors=series_colors()
    if field in frame:
        for i,((session,motor),group) in enumerate(frame.groupby(["session_id","motor_id"],sort=False)):
            group=group.sort_values("time_s")
            if "valid_flag" in group:
                group=group.copy()
                group[field]=group[field].where(group.valid_flag.astype(bool))
            fig.add_trace(go.Scatter(x=group.time_s,y=group[field],name=f"{session} · M{motor}",mode="lines",connectgaps=False,line=dict(color=colors[i%len(colors)],width=2.1),fill="tozeroy" if field in {"power_w","energy_wh"} else None,fillcolor="rgba(242,84,96,.08)" if current_theme()=="dark" else "rgba(47,111,237,.06)"))
    fig.update_xaxes(title="Waktu (s)")
    return style(fig,label,title)


def regression_chart(frame,model=None):
    fig=go.Figure()
    colors=series_colors()
    if "valid_flag" in frame: frame=frame[frame.valid_flag.astype(bool)]
    if "throttle_command_pct" in frame:
        for i,(session,group) in enumerate(frame.groupby("session_id",sort=False)):
            fig.add_trace(go.Scatter(x=group.throttle_command_pct,y=group.rpm,mode="markers",marker=dict(size=5,opacity=.68,color=colors[i%len(colors)]),name=f"Aktual · {session}"))
        if model is not None and not frame.empty:
            x=np.linspace(frame.throttle_command_pct.min(),frame.throttle_command_pct.max(),100)
            fig.add_trace(go.Scatter(x=x,y=model.predict(x),mode="lines",name="Regresi Least Squares",line=dict(color=colors[2],width=2)))
    fig.update_xaxes(title="Perintah throttle (%)")
    return style(fig,"RPM")


def residual_chart(frame,model):
    filtered=frame.dropna(subset=["rpm","throttle_command_pct"])
    if "valid_flag" in filtered: filtered=filtered[filtered.valid_flag.astype(bool)]
    residual=filtered.rpm-model.predict(filtered.throttle_command_pct)
    colors=series_colors()
    fig=go.Figure(go.Scatter(x=filtered.throttle_command_pct,y=residual,mode="markers",marker=dict(color=colors[0],size=5),name="Residual"))
    fig.add_hline(y=0,line_dash="dash",line_color=colors[2])
    fig.update_xaxes(title="Perintah throttle (%)")
    return style(fig,"Aktual − prediksi (RPM)")
