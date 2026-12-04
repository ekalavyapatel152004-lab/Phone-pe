import plotly.express as px
import streamlit as st

from utils import data as D, maps as M, theme as T

d, f = D.load(), D.get_filters()
T.hero("Geo Explorer", "Interactive state & district maps with layers, themes and time animation",
       [f"📅 {D.period_label(f)}", f"📍 {f['state']}"])

c = st.columns(6)
level = c[0].selectbox("Map level", ["State", "District"])
metric = c[1].selectbox("Metric", list(D.METRICS), index=0)
scale = c[2].selectbox("Colour scale", list(T.COLOR_SCALES))
style = c[3].selectbox("Base map", list(T.MAP_STYLES))
layer = c[4].selectbox("Bubble layer", ["None"] + [m for m in D.METRICS if m != metric])
animate = c[5].toggle("Animate over time", help="Plays every quarter 2018 Q1 → 2022 Q4 (ignores Year/Quarter filter)")
col, fmt = D.METRICS[metric]
fmt_fn = lambda v: format(v, fmt)

view = (22.5, 80.0, 3.4)
if f["state"] != D.ALL_INDIA:
    key = d["agg_txn"][d["agg_txn"].state == f["state"]].state_key.iloc[0]
    view = D.state_view(key)

if level == "State":
    df = D.state_metrics(f["year"], f["quarter"], f["ttype"])
    loc, label = "state_key", "state"
else:
    df = D.district_metrics(f["year"], f["quarter"], f["state"])
    loc, label = "geo_key", "district"
    if f["ttype"] != D.ALL:
        st.info("District data has no transaction-type split, so the type filter is ignored on district maps.")

map_col, side = st.columns([2.3, 1])
with map_col:
    if animate:
        ps = D.state_period_metrics(f["ttype"]) if level == "State" else None
        if ps is None:
            st.warning("Animation is available for the State level only (district boundaries × 20 frames is heavy).")
            st.stop()
        st.plotly_chart(M.animated_map(ps.dropna(subset=[col]), "state_key", col, "state", value_label=metric,
                                       scale=scale, style=style, view=view), width="stretch")
    else:
        bub = D.METRICS[layer][0] if layer != "None" else None
        st.plotly_chart(M.india_map(df, loc, col, label, level, metric, fmt_fn, scale, style, 640, view,
                                    bub, layer), width="stretch")
with side:
    T.section(f"Top 10 {level.lower()}s")
    top = df.nlargest(10, col)[[label, col]]
    st.dataframe(top.rename(columns={label: level, col: metric}), hide_index=True, width="stretch",
                 column_config={metric: st.column_config.ProgressColumn(
                     metric, format="%.0f", min_value=0, max_value=float(top[col].max()))})
    s = df[col].describe()
    T.insight(f"Median {level.lower()}: <b>{fmt_fn(s['50%'])}</b><br>Max / median ratio: "
              f"<b>{s['max'] / s['50%']:.1f}×</b> — usage is highly concentrated.")
    if level == "District":
        st.caption(f"{len(df)} districts mapped. Delhi's 11 districts are merged because the boundary file has a single Delhi polygon.")

T.section("Distribution")
fig = px.histogram(df, x=col, nbins=40, color_discrete_sequence=[T.PURPLE], marginal="box")
st.plotly_chart(T.style(fig, 320), width="stretch")
