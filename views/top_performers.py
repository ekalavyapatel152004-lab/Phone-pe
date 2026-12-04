import pandas as pd
import plotly.express as px
import streamlit as st

from utils import data as D, theme as T

d, f = D.load(), D.get_filters()
T.hero("Top Performers", "Leading states and districts by transactions and registered users",
       [f"📅 {D.period_label(f)}", f"📍 {f['state']}"])

c = st.columns(3)
what = c[0].selectbox("Rank by", ["Transaction value (₹)", "Transaction count", "Registered users"])
topn = c[1].slider("Top N", 5, 25, 10)
order = c[2].selectbox("Order", ["Highest first", "Lowest first"])
col = {"Transaction value (₹)": "amount", "Transaction count": "trans_counts", "Registered users": "users"}[what]
asc = order.startswith("Lowest")

dm = D.district_metrics(f["year"], f["quarter"], f["state"])
sm = D.state_metrics(f["year"], f["quarter"], f["ttype"])
pick = (lambda x: x.nsmallest(topn, col)) if asc else (lambda x: x.nlargest(topn, col))

l, r = st.columns(2)
with l:
    T.section(f"Top {topn} states")
    t = pick(sm).sort_values(col, ascending=not asc)
    fig = px.bar(t, x=col, y="state", orientation="h", color=col, color_continuous_scale=T.PHONEPE_SCALE)
    fig.update_layout(coloraxis_showscale=False, xaxis_title=None, yaxis_title=None, yaxis=dict(autorange="reversed"))
    st.plotly_chart(T.style(fig, 460), width="stretch")
with r:
    T.section(f"Top {topn} districts" + ("" if f["state"] == D.ALL_INDIA else f" in {f['state']}"))
    t = pick(dm)
    t = t.assign(label=t.district + " (" + t.state + ")")
    fig = px.bar(t, x=col, y="label", orientation="h", color=col, color_continuous_scale=T.PHONEPE_SCALE)
    fig.update_layout(coloraxis_showscale=False, xaxis_title=None, yaxis_title=None, yaxis=dict(autorange="reversed"))
    st.plotly_chart(T.style(fig, 460), width="stretch")

T.section("District leaderboard")
lb = dm.sort_values(col, ascending=asc).head(topn * 2)[["state", "district", "trans_counts", "amount", "users", "avg_ticket"]]
st.dataframe(lb, hide_index=True, width="stretch", column_config={
    "amount": st.column_config.ProgressColumn("Value (₹)", format="%.0f", min_value=0, max_value=float(dm.amount.max())),
    "trans_counts": st.column_config.NumberColumn("Transactions", format="%d"),
    "users": st.column_config.NumberColumn("Registered users", format="%d"),
    "avg_ticket": st.column_config.NumberColumn("Avg ticket (₹)", format="₹%.0f")})

a, b = st.columns(2)
with a:
    T.section("Concentration (Pareto)", "Cumulative share of national value by state rank")
    p = sm.sort_values("amount", ascending=False).reset_index(drop=True)
    p["cum"] = p.amount.cumsum() / p.amount.sum() * 100
    fig = px.bar(p, x="state", y="amount", color_discrete_sequence=["#c9a7f0"])
    fig.add_scatter(x=p.state, y=p.cum, yaxis="y2", name="Cumulative %", line=dict(color=T.PURPLE, width=3))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], showgrid=False),
                      xaxis=dict(tickangle=-60), xaxis_title=None, yaxis_title=None)
    st.plotly_chart(T.style(fig, 420), width="stretch")
with b:
    T.section("Consistency — most frequent PhonePe Top-10 districts", "From the top_transaction / top_user files, all quarters")
    which = st.radio("List", ["Top transactions", "Top users"], horizontal=True, label_visibility="collapsed")
    src = d["top_txn"] if which == "Top transactions" else d["top_user"]
    src = D.filt(src, {**f, "year": D.ALL, "quarter": D.ALL})
    cnt = src.groupby(["state", "district"]).size().rename("quarters_in_top10").reset_index().nlargest(15, "quarters_in_top10")
    cnt["label"] = cnt.district + " (" + cnt.state + ")"
    fig = px.bar(cnt.sort_values("quarters_in_top10"), x="quarters_in_top10", y="label", orientation="h",
                 color_discrete_sequence=[T.PURPLE])
    fig.update_layout(xaxis_title="Quarters in top-10 (of 20)", yaxis_title=None)
    st.plotly_chart(T.style(fig, 420), width="stretch")

T.section("State → district treemap")
fig = px.treemap(dm, path=[px.Constant("India"), "state", "district"], values="amount", color="avg_ticket",
                 color_continuous_scale=T.PHONEPE_SCALE)
st.plotly_chart(T.style(fig, 560).update_layout(coloraxis_colorbar=dict(title="Avg ticket ₹")), width="stretch")
k = (p.cum >= 80).idxmax() + 1
T.insight(f"Just <b>{k}</b> of {len(p)} states generate 80% of national transaction value.")
