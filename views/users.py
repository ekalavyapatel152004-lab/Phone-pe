import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import data as D, maps as M, theme as T

d, f = D.load(), D.get_filters()
T.hero("Users & Devices", "Registered-user growth, device brands and engagement depth",
       [f"📅 {D.period_label(f)}", f"📍 {f['state']}"])

mu = D.filt(d["map_user"], f)
users = D.users_snapshot(mu)
ts = D.filt(d["map_user"], f, skip=("year", "quarter")).groupby(["period", "pidx"], as_index=False).registered_user_counts.sum().sort_values("pidx")
ts["net_adds"] = ts.registered_user_counts.diff()
c = st.columns(4)
T.kpi(c[0], "Registered users", T.fmt_num(users))
T.kpi(c[1], "Avg quarterly net adds", T.fmt_num(ts.net_adds.mean()))
last_brand = d["agg_user"].period.iloc[d["agg_user"].pidx.argmax()]
T.kpi(c[2], "Brand data available till", last_brand)
au = D.filt(d["agg_user"], f)
lead = au.groupby("brand").user_counts.sum().idxmax() if not au.empty else "–"
T.kpi(c[3], "Leading brand", lead)
st.write("")

l, r = st.columns(2)
with l:
    T.section("Registered users (cumulative) & quarterly net adds")
    fig = go.Figure()
    fig.add_bar(x=ts.period, y=ts.net_adds, name="Net adds", marker_color="#c9a7f0")
    fig.add_scatter(x=ts.period, y=ts.registered_user_counts, name="Registered users", yaxis="y2",
                    line=dict(color=T.PURPLE, width=3))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False), xaxis=dict(tickangle=-45))
    st.plotly_chart(T.style(fig, 420), width="stretch")
with r:
    topn = st.slider("Top N states", 5, 20, 10, key="users_topn")
    T.section(f"Top {topn} states by registered users")
    su = D.users_snapshot(D.filt(d["map_user"], f, skip=("state",)), "state").nlargest(topn).sort_values().reset_index()
    fig = px.bar(su, x="registered_user_counts", y="state", orientation="h", color="registered_user_counts",
                 color_continuous_scale=T.PHONEPE_SCALE)
    fig.update_layout(coloraxis_showscale=False, xaxis_title=None, yaxis_title=None)
    st.plotly_chart(T.style(fig, 400), width="stretch")

T.section("Device brands", "PhonePe publishes brand split only up to " + last_brand + "; later periods are not in the dataset.")
brand_f = {**f}
if au.empty:
    brand_f = {**f, "year": D.ALL, "quarter": D.ALL}
    st.info("No brand data for this period — showing all available periods.")
ab = D.filt(d["agg_user"], brand_f)
b1, b2 = st.columns(2)
with b1:
    tm = ab.groupby("brand", as_index=False).user_counts.sum()
    fig = px.treemap(tm, path=["brand"], values="user_counts", color="user_counts", color_continuous_scale=T.PHONEPE_SCALE)
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(T.style(fig, 420, "Brand share of registered users"), width="stretch")
with b2:
    bt = D.filt(d["agg_user"], f, skip=("year", "quarter")).groupby(["period", "pidx", "brand"], as_index=False).user_counts.sum()
    bt["share"] = bt.user_counts / bt.groupby("period").user_counts.transform("sum") * 100
    top_brands = bt.groupby("brand").user_counts.sum().nlargest(7).index
    fig = px.line(bt[bt.brand.isin(top_brands)].sort_values("pidx"), x="period", y="share", color="brand",
                  color_discrete_sequence=T.PALETTE)
    fig.update_layout(xaxis=dict(tickangle=-45), xaxis_title=None, yaxis_title="% share")
    st.plotly_chart(T.style(fig, 420, "Brand share over time (top 7)"), width="stretch")

T.section("Brand × geography")
brands = sorted(d["agg_user"].brand.unique())
bsel = st.selectbox("Pick a brand", brands, index=brands.index("Xiaomi") if "Xiaomi" in brands else 0)
bs = D.filt(d["agg_user"], {**brand_f, "state": D.ALL_INDIA})
bs = bs[bs.brand == bsel].groupby(["state_key", "state"], as_index=False).percentage.mean()
bs["pct"] = bs.percentage * 100
st.plotly_chart(M.india_map(bs, "state_key", "pct", "state", value_label=f"{bsel} share %",
                            fmt=lambda v: f"{v:.1f}%", height=520), width="stretch")

T.section("Engagement depth", "Registered users vs transactions per user (bubble = value)")
sm = D.state_metrics(f["year"], f["quarter"], f["ttype"]).dropna(subset=["users", "txn_per_user"])
fig = px.scatter(sm, x="users", y="txn_per_user", size="amount", color="txn_per_user", hover_name="state",
                 log_x=True, color_continuous_scale=T.PHONEPE_SCALE, size_max=48)
fig.update_layout(coloraxis_showscale=False, xaxis_title="Registered users (log)", yaxis_title="Transactions per user")
st.plotly_chart(T.style(fig, 460), width="stretch")
hi = sm.nlargest(1, "txn_per_user").iloc[0]
T.insight(f"<b>{hi.state}</b> has the deepest engagement at <b>{hi.txn_per_user:,.1f}</b> transactions per registered user.")
