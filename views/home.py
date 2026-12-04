import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data as D, maps as M, theme as T

d, f = D.load(), D.get_filters()
T.hero("PhonePe Pulse Analytics", "India's digital-payments story — transactions, users and growth, 2018–2022",
       [f"📅 {D.period_label(f)}", f"📍 {f['state']}", f"💳 {f['ttype'] if f['ttype'] != D.ALL else 'All transaction types'}"])

# ---------- KPIs ----------
tx = D.filt(d["agg_txn"], f)
cnt, amt = tx.trans_counts.sum(), tx.amount.sum()
users = D.users_snapshot(D.filt(d["map_user"], f))
yoy_amt = None
if f["year"] != D.ALL and int(f["year"]) > 2018:
    prev = D.filt(d["agg_txn"], {**f, "year": str(int(f["year"]) - 1)}).amount.sum()
    yoy_amt = D.growth(amt, prev)
c = st.columns(5)
T.kpi(c[0], "Total transactions", T.fmt_num(cnt))
T.kpi(c[1], "Transaction value", T.fmt_inr(amt), yoy_amt)
T.kpi(c[2], "Avg ticket size", f"₹{amt / cnt:,.0f}" if cnt else "–")
T.kpi(c[3], "Registered users", T.fmt_num(users))
T.kpi(c[4], "Txns per user", f"{cnt / users:,.1f}" if users else "–")
st.write("")

# ---------- map + trend ----------
left, right = st.columns([1.25, 1])
with left:
    T.section("Geo view — state performance")
    metric = st.selectbox("Map metric", list(D.METRICS), key="home_metric")
    col, fmt = D.METRICS[metric]
    sm = D.state_metrics(f["year"], f["quarter"], f["ttype"])
    view = D.state_view(sm[sm.state == f["state"]].state_key.iloc[0]) if f["state"] != D.ALL_INDIA else (22.5, 80, 3.4)
    st.plotly_chart(M.india_map(sm, "state_key", col, "state", value_label=metric,
                                fmt=lambda v: format(v, fmt), height=520, view=view),
                    width="stretch")
with right:
    T.section("Quarterly trend", "Bars: transactions · Line: value (₹)")
    ts = D.filt(d["agg_txn"], f, skip=("year", "quarter")).groupby(["period", "pidx"], as_index=False)[
        ["trans_counts", "amount"]].sum().sort_values("pidx")
    fig = go.Figure()
    fig.add_bar(x=ts.period, y=ts.trans_counts, name="Transactions", marker_color="#c9a7f0")
    fig.add_scatter(x=ts.period, y=ts.amount, name="Value (₹)", yaxis="y2", line=dict(color=T.PURPLE, width=3))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False), xaxis=dict(tickangle=-45))
    st.plotly_chart(T.style(fig, 520), width="stretch")

# ---------- composition ----------
a, b = st.columns(2)
with a:
    T.section("Payment category mix")
    mix = D.filt(d["agg_txn"], f, skip=("ttype",)).groupby("trans_type", as_index=False).amount.sum()
    fig = px.pie(mix, names="trans_type", values="amount", hole=0.55, color_discrete_sequence=T.PALETTE)
    fig.update_traces(textinfo="percent+label", textposition="outside")
    st.plotly_chart(T.style(fig, 400).update_layout(showlegend=False), width="stretch")
with b:
    T.section("Top 10 states by transaction value")
    top = sm.nlargest(10, "amount").sort_values("amount")
    fig = px.bar(top, x="amount", y="state", orientation="h", color="amount",
                 color_continuous_scale=T.PHONEPE_SCALE, text=top.amount.map(T.fmt_inr))
    fig.update_layout(coloraxis_showscale=False, yaxis_title=None, xaxis_title=None)
    st.plotly_chart(T.style(fig, 400), width="stretch")

share = sm.nlargest(5, "amount").amount.sum() / sm.amount.sum() * 100
lead = sm.nlargest(1, "amount").iloc[0]
T.insight(f"<b>{lead.state}</b> leads on transaction value ({T.fmt_inr(lead.amount)}). The top 5 states account for "
          f"<b>{share:.1f}%</b> of all value in this selection.")
