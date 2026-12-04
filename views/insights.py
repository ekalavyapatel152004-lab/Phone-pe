import numpy as np
import pandas as pd
import streamlit as st

from utils import data as D, theme as T

d = D.load()
T.hero("Insights & Data", "Auto-generated findings, data-quality checks, methodology and downloads")

at, sp = d["agg_txn"], D.state_period_metrics()
yr = at.groupby("year")[["trans_counts", "amount"]].sum()
y0, y1 = yr.index.min(), yr.index.max()
n = y1 - y0
cg_amt = D.cagr(yr.amount[y0], yr.amount[y1], n)
cg_cnt = D.cagr(yr.trans_counts[y0], yr.trans_counts[y1], n)
st_amt = at[at.year == y1].groupby("state").amount.sum().sort_values(ascending=False)
top5 = st_amt.head(5).sum() / st_amt.sum() * 100
mix = at.groupby(["year", "trans_type"]).amount.sum().unstack()
mix_sh = mix.div(mix.sum(axis=1), axis=0) * 100
p2p, mer = "Peer-to-peer payments", "Merchant payments"
ticket = at.groupby("year").apply(lambda x: x.amount.sum() / x.trans_counts.sum(), include_groups=False)
users = d["map_user"].groupby("pidx").registered_user_counts.sum()
sa = sp.pivot_table(index="state", columns="year", values="amount", aggfunc="sum")
cg_state = (((sa[y1] / sa[y0]) ** (1 / n) - 1) * 100)[sp[sp.year == y0].groupby("state").trans_counts.sum() >= 10_000]
q4 = at.groupby(["year", "quarter"]).amount.sum().unstack()
q4_share = (q4[4] / q4.sum(axis=1) * 100).mean()
brands = d["agg_user"][d["agg_user"].pidx == d["agg_user"].pidx.max()].groupby("brand").user_counts.sum()

T.section("Key findings (computed live from the data)")
T.insight(f"<b>Explosive scale-up:</b> transaction value grew from {T.fmt_inr(yr.amount[y0])} ({y0}) to "
          f"{T.fmt_inr(yr.amount[y1])} ({y1}) — a CAGR of <b>{cg_amt:.0f}%</b>; volume CAGR was <b>{cg_cnt:.0f}%</b>.")
T.insight(f"<b>Concentration:</b> the top 5 states ({', '.join(st_amt.head(5).index)}) contribute <b>{top5:.1f}%</b> of {y1} value.")
T.insight(f"<b>Mix shift:</b> peer-to-peer share moved from {mix_sh.loc[y0, p2p]:.1f}% to {mix_sh.loc[y1, p2p]:.1f}%, while "
          f"merchant payments moved from {mix_sh.loc[y0, mer]:.1f}% to {mix_sh.loc[y1, mer]:.1f}%.")
T.insight(f"<b>Ticket size:</b> average ticket went from ₹{ticket[y0]:,.0f} to ₹{ticket[y1]:,.0f}.")
T.insight(f"<b>Users:</b> registered users rose from {T.fmt_num(users.iloc[0])} to {T.fmt_num(users.iloc[-1])}; "
          f"transactions per user climbed as the base matured.")
T.insight(f"<b>Fastest-growing state (CAGR, base ≥10k txns):</b> {cg_state.idxmax()} at {cg_state.max():.0f}%.")
T.insight(f"<b>Seasonality:</b> Q4 contributes {q4_share:.1f}% of annual value on average (25% = no seasonality).")
T.insight(f"<b>Devices:</b> in the latest brand period, {brands.idxmax()} leads with {brands.max() / brands.sum() * 100:.1f}% of users.")

T.section("Methodology & caveats")
st.markdown("""
- **Flows vs stocks:** transactions/value are per-quarter flows (summed); registered users are **cumulative** snapshots, so the app
  uses the latest quarter in a selection — never a sum.
- **Avg ticket** = total value ÷ total transactions. **CAGR** = (end/start)^(1/years) − 1 on annual totals.
- **District maps:** district names were reconciled to boundary polygons (spelling variants + renamed districts); Delhi's 11
  districts are merged. Unmatched names are excluded from the map only, not from tables.
- **Brand data** ends before the last quarter in the dataset; the app flags this wherever it matters.
- Data is a static snapshot (2018 Q1–2022 Q4). “Live” here means fully interactive; refresh by replacing the CSVs.
""")

T.section("Data quality report")
rows = []
for name, df in d.items():
    rows.append({"table": name, "rows": len(df), "missing cells": int(df.isna().sum().sum()),
                 "duplicate rows": int(df.duplicated().sum()),
                 "periods": f"{df.period.min()} → {df.period.max()}", "states": df.state.nunique()})
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
m = d["map_txn"]
st.caption(f"District→boundary match rate: {m.geo_key.notna().mean() * 100:.2f}% of map_transaction rows.")

T.section("Download data")
c = st.columns(3)
choice = c[0].selectbox("Dataset", list(d))
df = d[choice].drop(columns=["pidx"], errors="ignore")
st.dataframe(df.head(200), width="stretch")
c[1].download_button("⬇ Download CSV", df.to_csv(index=False).encode(), f"{choice}.csv", "text/csv")
