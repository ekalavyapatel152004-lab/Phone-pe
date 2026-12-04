"""Visual identity: colours, CSS, number formatting, reusable HTML components."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PURPLE = "#5f259f"
PALETTE = ["#5f259f", "#00b8a9", "#f6416c", "#ffb400", "#3b82f6",
           "#8bc34a", "#ff7043", "#a855f7", "#26c6da", "#8d6e63"]
PHONEPE_SCALE = [[0, "#f3e8ff"], [0.25, "#c9a7f0"], [0.5, "#8e4fd6"],
                 [0.75, "#5f259f"], [1, "#2b0b52"]]
COLOR_SCALES = {"PhonePe Purple": PHONEPE_SCALE, "Viridis": "Viridis", "Plasma": "Plasma",
                "Turbo": "Turbo", "Teal": "Teal", "Magma": "Magma", "YlOrRd": "YlOrRd"}
MAP_STYLES = {"Light": "carto-positron", "Dark": "carto-darkmatter",
              "Street": "open-street-map", "Blank": "white-bg"}

pio.templates["phonepe"] = go.layout.Template(layout=dict(
    colorway=PALETTE, font=dict(family="Inter, Segoe UI, sans-serif", color="#1f1235"),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor="#e9e1f5", zerolinecolor="#e9e1f5"),
    yaxis=dict(gridcolor="#e9e1f5", zerolinecolor="#e9e1f5"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    margin=dict(l=10, r=10, t=50, b=10)))
pio.templates.default = "phonepe"


def style(fig, height=400, title=None):
    fig.update_layout(height=height, template="phonepe")
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=16)))
    return fig


# ---------- number formatting (Indian system) ----------
def fmt_num(n):
    n = float(n)
    for div, suf in ((1e7, " Cr"), (1e5, " L"), (1e3, " K")):
        if abs(n) >= div:
            return f"{n / div:,.2f}{suf}"
    return f"{n:,.0f}"


def fmt_inr(n):
    n = float(n)
    if abs(n) >= 1e12:
        return f"₹{n / 1e12:,.2f} L Cr"
    if abs(n) >= 1e7:
        return f"₹{n / 1e7:,.2f} Cr"
    if abs(n) >= 1e5:
        return f"₹{n / 1e5:,.2f} L"
    return f"₹{n:,.0f}"


def fmt_pct(x, signed=True):
    return f"{x:+.1f}%" if signed else f"{x:.1f}%"


CSS = """
<style>
#MainMenu, footer {visibility:hidden;}
.block-container {padding-top:2.2rem; max-width:1400px;}
.hero {background:linear-gradient(120deg,#3b1170 0%,#5f259f 55%,#8e4fd6 100%);
  border-radius:20px; padding:30px 36px; color:#fff; margin-bottom:18px;
  box-shadow:0 10px 30px rgba(95,37,159,.25);}
.hero h1 {color:#fff; margin:0; font-size:2.1rem; font-weight:800; letter-spacing:-.5px;}
.hero p {margin:6px 0 0; opacity:.92; font-size:1.02rem;}
.hero .chip {display:inline-block; background:rgba(255,255,255,.18); border-radius:20px;
  padding:3px 12px; font-size:.78rem; margin:12px 6px 0 0;}
.kpi {background:#fff; border-radius:16px; padding:16px 18px; border:1px solid #e9e1f5;
  box-shadow:0 2px 10px rgba(95,37,159,.07); height:100%;}
.kpi .l {font-size:.78rem; color:#6b5a85; text-transform:uppercase; letter-spacing:.6px; font-weight:600;}
.kpi .v {font-size:1.65rem; font-weight:800; color:#2b0b52; margin-top:2px;}
.kpi .d {font-size:.82rem; margin-top:2px; font-weight:600;}
.kpi .up {color:#0f9d58;} .kpi .down {color:#d93025;} .kpi .flat {color:#6b5a85;}
.insight {background:#fff; border-left:5px solid #5f259f; border-radius:10px;
  padding:12px 16px; margin:8px 0; box-shadow:0 1px 6px rgba(95,37,159,.08);}
.insight b {color:#5f259f;}
.section-title {font-size:1.25rem; font-weight:700; color:#2b0b52; margin:8px 0 2px;}
.note {font-size:.82rem; color:#6b5a85;}
div[data-testid="stSidebar"] {background:#f0e9fb;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle, chips=()):
    chips_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p>{chips_html}</div>',
                unsafe_allow_html=True)


def kpi(col, label, value, delta=None):
    cls, d = "flat", ""
    if delta is not None:
        cls = "up" if delta > 0 else "down" if delta < 0 else "flat"
        d = f'<div class="d {cls}">{"▲" if delta > 0 else "▼" if delta < 0 else "●"} {abs(delta):.1f}% YoY</div>'
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div>{d}</div>',
                 unsafe_allow_html=True)


def insight(text):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


def section(title, note=None):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="note">{note}</div>', unsafe_allow_html=True)
