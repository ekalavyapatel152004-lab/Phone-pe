import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data as D, theme as T

d, f = D.load(), D.get_filters()
T.hero("Transactions Deep-Dive", "Payment categories, state mix and year-on-year shifts",
       [f"📅 {D.period_label(f)}", f"📍 {f['state']}"])

c = st.columns(4)
metric = c[0].selectbox("Measure", ["Transaction value (₹)", "Transaction count"])
mode = c[1].selectbox("Time view", ["Absolute", "Share of total (%)"])
years = sorted(d["agg_txn"].year.unique())
ya = c[2].selectbox("Compare year A", years, index=len(years) - 2)
yb = c[3].selectbox("Compare year B", years, index=len(years) - 1)
col = "amount" if "value" in metric else "trans_counts"

base = D.filt(d["agg_txn"], f, skip=("year", "quarter", "ttype"))
ts = base.groupby(["period", "pidx", "trans_type"], as_index=False)[col].sum().sort_values("pidx")
T.section("Category evolution over time")
fig = px.area(ts, x="period", y=col, color="trans_type", groupnorm="percent" if mode.startswith("Share") else None,
              color_discrete_sequence=T.PALETTE)
fig.update_layout(xaxis=dict(tickangle=-45), yaxis_title=None, xaxis_title=None)
st.plotly_chart(T.style(fig, 420), width="stretch")

l, r = st.columns(2)
with l:
    T.section("Where each category happens", "Treemap: category → state (selected period)")
    cur = D.filt(d["agg_txn"], f, skip=("ttype",)).groupby(["trans_type", "state"], as_index=False)[col].sum()
    fig = px.treemap(cur, path=["trans_type", "state"], values=col, color="trans_type",
                     color_discrete_sequence=T.PALETTE)
    st.plotly_chart(T.style(fig, 460), width="stretch")
with r:
    T.section(f"{ya} vs {yb} by category")
    ab = base[base.year.isin([ya, yb])].groupby(["year", "trans_type"], as_index=False)[col].sum()
    fig = px.bar(ab, x="trans_type", y=col, color=ab.year.astype(str), barmode="group",
                 color_discrete_sequence=["#c9a7f0", T.PURPLE])
    fig.update_layout(xaxis_title=None, yaxis_title=None, legend_title="Year")
    st.plotly_chart(T.style(fig, 460), width="stretch")

pv = ab.pivot(index="trans_type", columns="year", values=col)
pv["Change %"] = (pv[yb] / pv[ya] - 1) * 100
st.dataframe(pv.round(1), width="stretch",
             column_config={"Change %": st.column_config.NumberColumn(format="%.1f%%")})

l, r = st.columns(2)
with l:
    T.section("State × category heatmap (share of each state's value)")
    h = D.filt(d["agg_txn"], f, skip=("state", "ttype")).groupby(["state", "trans_type"], as_index=False).amount.sum()
    top = h.groupby("state").amount.sum().nlargest(15).index
    h = h[h.state.isin(top)]
    h["share"] = h.amount / h.groupby("state").amount.transform("sum") * 100
    fig = px.imshow(h.pivot(index="state", columns="trans_type", values="share"), text_auto=".0f",
                    color_continuous_scale=T.PHONEPE_SCALE, aspect="auto")
    fig.update_layout(coloraxis_showscale=False, xaxis_title=None, yaxis_title=None)
    st.plotly_chart(T.style(fig, 480), width="stretch")
with r:
    T.section("Average ticket size by category (₹)")
    at = base.groupby(["period", "pidx", "trans_type"], as_index=False)[["amount", "trans_counts"]].sum().sort_values("pidx")
    at["ticket"] = at.amount / at.trans_counts
    fig = px.line(at, x="period", y="ticket", color="trans_type", color_discrete_sequence=T.PALETTE)
    fig.update_layout(xaxis=dict(tickangle=-45), xaxis_title=None, yaxis_title=None)
    st.plotly_chart(T.style(fig, 480), width="stretch")

mix = base[base.year == yb].groupby("trans_type").amount.sum()
T.insight(f"In {yb}, <b>{mix.idxmax()}</b> carried {mix.max() / mix.sum() * 100:.1f}% of transaction value in this selection.")
