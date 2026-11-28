from pathlib import Path
import streamlit as st
import streamlit.components.v2 as components


ROOT = Path(__file__).resolve().parents[1]
THEME_MODES = {"light", "dark"}

# Static, trusted project code only. Widget/uploaded text never becomes JavaScript.
_theme_switch = components.component(
    "prototypeperformance.theme_switch",
    html='''<div class="pp-theme-switch" role="group" aria-label="Mode tampilan">
      <button type="button" data-theme-mode="light" aria-label="Mode terang" aria-pressed="false" title="Gunakan mode terang">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></svg><span>Terang</span>
      </button>
      <button type="button" data-theme-mode="dark" aria-label="Mode gelap" aria-pressed="false" title="Gunakan mode gelap">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.3 14.1A8.5 8.5 0 0 1 9.9 3.7a8.5 8.5 0 1 0 10.4 10.4Z"/></svg><span>Gelap</span>
      </button>
      <span class="pp-theme-feedback" role="status" aria-live="polite"></span>
    </div>''',
    css='''
    .pp-theme-switch { display:inline-flex; align-items:center; gap:3px; padding:4px; border:1px solid var(--st-border-color); border-radius:11px; background:var(--st-secondary-background-color); position:relative; font-family:var(--st-font); }
    .pp-theme-switch button { display:inline-flex; align-items:center; gap:6px; border:0; border-radius:7px; padding:7px 10px; min-height:33px; background:transparent; color:var(--st-text-color); font:inherit; font-size:12px; font-weight:600; cursor:pointer; white-space:nowrap; }
    .pp-theme-switch button:hover { background:color-mix(in srgb,var(--st-primary-color) 10%,transparent); }
    .pp-theme-switch button[aria-pressed="true"] { background:var(--st-primary-color); color:white; box-shadow:0 2px 5px #00000012; }
    .pp-theme-switch button:focus-visible { outline:2px solid var(--st-primary-color); outline-offset:3px; }
    .pp-theme-switch button:disabled { cursor:wait; opacity:.7; }
    .pp-theme-switch svg { width:15px; height:15px; fill:none; stroke:currentColor; stroke-width:1.7; stroke-linecap:round; stroke-linejoin:round; }
    .pp-theme-feedback { position:absolute; right:0; top:calc(100% + 5px); width:245px; z-index:100; font-size:11px; line-height:1.45; color:var(--st-text-color); background:var(--st-secondary-background-color); border-radius:6px; }
    .pp-theme-feedback:not(:empty) { padding:8px; border:1px solid var(--st-border-color); }
    ''',
    js=(ROOT / "assets/theme-switch.js").read_text(encoding="utf-8"),
    isolate_styles=False,
)


def apply_theme():
    st.html(f"<style>{(ROOT / 'assets/style.css').read_text(encoding='utf-8')}</style>")


def current_theme():
    """Return this visitor's validated mode; never mutate server-wide theme config."""
    saved=st.session_state.get("_ui_active_mode")
    if isinstance(saved,str) and saved in THEME_MODES:
        return saved
    try:
        native=st.context.theme.type
    except (AttributeError,KeyError,RuntimeError):
        native="light"
    return native if isinstance(native,str) and native in THEME_MODES else "light"


def render_theme_switch(key="header_theme"):
    """Mount a two-button control which selects Streamlit's native appearance.

    Native theme changes update forms/dataframes and keep the running session.
    JavaScript reports the actual appearance back once to refresh Python charts.
    """
    mode=current_theme()
    result=_theme_switch(key=key,data={"mode":mode},default={"mode":mode},on_mode_change=lambda: None,width="content")
    selected=getattr(result,"mode",None)
    if isinstance(selected,str) and selected in THEME_MODES:
        st.session_state["_ui_active_mode"]=selected
    return result


def section_title(eyebrow, title, description=""):
    import html
    st.html(f'<div class="section-heading"><div class="eyebrow">{html.escape(eyebrow)}</div><h2>{html.escape(title)}</h2><p>{html.escape(description)}</p></div>')
