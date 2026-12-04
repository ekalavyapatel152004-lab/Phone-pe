import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data as D, maps as M, theme as T

d, f = D.load(), D.get_filters()
T.hero("Growth & KPIs", "YoY, QoQ and CAGR — who is growing, how fast, and how consistently",
       [f"📍 {f['state']}", f"💳 {f['ttype'] if f['ttype'] != D.ALL else 'All types'}"])

c = st.columns(3)
metric = c[0].selectbox("Growth metric", ["Transaction value (₹)", "Transaction count", "Registered users"])
min_base = c[1].number_input("Ignore states with first-year transactions below", 0, 10_000_000, 10_000, step=10_000,
                             help="Tiny starting bases create misleading CAGR values.")
topn = c[2].slider("States shown in rankings", 5, 20, 12)
col = {"Transaction value (₹)": "amount", "Transaction count": "trans_counts", "Registered users": "users"}[metric]

sp = D.state_period_metrics(f["ttype"])
ps = sp if f["state"] == D.ALL_INDIA else sp[sp.state == f["state"]]
ts = ps.groupby(["year", "quarter", "period", "pidx"], as_index=False)[["trans_counts", "amount", "users"]].sum().sort_values("pidx")

# annual series: flows are summed, users (cumulative) use year-end snapshot
if col == "users":
    ann = ts[ts.quarter == 4].set_index("year")[col]
else:
    ann = ts.groupby("year")[col].sum()
yoy = ann.pct_change() * 100
yrs = len(ann) - 1
cg = D.cagr(ann.iloc[0], ann.iloc[-1], yrs)
ts["qoq"] = ts[col].pct_change() * 100

k = st.columns(4)
T.kpi(k[0], f"CAGR {ann.index[0]}→{ann.index[-1]}", f"{cg:.1f}%")
T.kpi(k[1], f"Latest YoY ({ann.index[-1]})", f"{yoy.iloc[-1]:.1f}%")
T.kpi(k[2], "Avg QoQ growth", f"{ts.qoq.mean():.1f}%")
best = ts.loc[ts.qoq.idxmax()]
T.kpi(k[3], "Best quarter (QoQ)", f"{best.period} · {best.qoq:.1f}%")
st.write("")

l, r = st.columns(2)
with l:
    T.section("Annual totals & YoY growth")
    fig = go.Figure()
    fig.add_bar(x=ann.index.astype(str), y=ann.values, marker_color=T.PURPLE, name=metric,
                text=[T.fmt_num(v) for v in ann.values], textposition="outside")
    fig.add_scatter(x=yoy.index.astype(str), y=yoy.values, yaxis="y2", name="YoY %", mode="lines+markers+text",
                    text=[f"{v:.0f}%" if pd.notna(v) else "" for v in yoy.values], textposition="top center",
                    line=dict(color="#ffb400", width=3))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
    st.plotly_chart(T.style(fig, 420), width="stretch")
with r:
    T.section("Quarter-on-quarter growth (%)")
    fig = px.bar(ts.dropna(subset=["qoq"]), x="period", y="qoq", color="qoq", color_continuous_scale="RdYlGn",
                 color_continuous_midpoint=0)
    fig.update_layout(coloraxis_showscale=False, xaxis=dict(tickangle=-45), xaxis_title=None, yaxis_title="%")
    st.plotly_chart(T.style(fig, 420), width="stretch")

# ---------- state-level growth ----------
T.section("State growth leaderboard")
if col == "users":
    sa = sp[sp.quarter == 4].pivot_table(index="state", columns="year", values=col, aggfunc="sum")
else:
    sa = sp.pivot_table(index="state", columns="year", values=col, aggfunc="sum")
first, last = sa.columns.min(), sa.columns.max()
base_ok = sp[sp.year == first].groupby("state").trans_counts.sum() >= min_base
res = pd.DataFrame({"CAGR %": ((sa[last] / sa[first]) ** (1 / (last - first)) - 1) * 100,
                    f"{last} value": sa[last], "YoY last %": (sa[last] / sa[last - 1] - 1) * 100})
res = res[base_ok.reindex(res.index).fillna(False)].replace([np.inf, -np.inf], np.nan).dropna().reset_index()

a, b = st.columns([1, 1.3])
with a:
    t = res.nlargest(topn, "CAGR %").sort_values("CAGR %")
    fig = px.bar(t, x="CAGR %", y="state", orientation="h", color="CAGR %", color_continuous_scale=T.PHONEPE_SCALE,
                 text=t["CAGR %"].map(lambda v: f"{v:.0f}%"))
    fig.update_layout(coloraxis_showscale=False, yaxis_title=None, xaxis_title=None)
    st.plotly_chart(T.style(fig, 520, f"Fastest-growing states (CAGR {first}–{last})"), width="stretch")
with b:
    st.plotly_chart(M.india_map(res.merge(sp[["state", "state_key"]].drop_duplicates(), on="state"), "state_key",
                                "CAGR %", "state", value_label="CAGR %", fmt=lambda v: f"{v:.0f}%", height=520,
                                scale="Plasma"), width="stretch")

T.section("YoY growth heat-map (state × year)")
h = (sa.pct_change(axis=1) * 100).drop(columns=first)
h = h.loc[h.index.isin(res.state)]
h = h.loc[sa.loc[h.index, last].nlargest(20).index]
fig = px.imshow(h, text_auto=".0f", aspect="auto", color_continuous_scale="RdYlGn", zmin=0,
                zmax=float(np.nanpercentile(h.values, 90)))
fig.update_layout(coloraxis_showscale=False, xaxis_title=None, yaxis_title=None)
st.plotly_chart(T.style(fig, 520, "Top 20 states by size · values are YoY %"), width="stretch")

T.section("Seasonality", "Average share of annual volume falling in each quarter (flow metrics only)")
if col != "users":
    sz = ts.copy(); sz["share"] = sz[col] / sz.groupby("year")[col].transform("sum") * 100
    fig = px.line(sz, x="quarter", y="share", color=sz.year.astype(str), markers=True,
                  color_discrete_sequence=T.PALETTE)
    fig.update_layout(xaxis=dict(dtick=1), yaxis_title="% of year")
    st.plotly_chart(T.style(fig, 360), width="stretch")

top = res.nlargest(1, "CAGR %").iloc[0]
T.insight(f"<b>{top.state}</b> shows the highest {metric.lower()} CAGR at <b>{top['CAGR %']:.0f}%</b> "
          f"({first}→{last}). Nationally, CAGR is <b>{cg:.1f}%</b> for the current selection.")
