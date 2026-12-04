"""Plotly mapbox-style (MapLibre) choropleth builders for states and districts."""
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from . import data as D
from . import theme as T


def _geo(level):
    return (D.geo_states(), "properties.state") if level == "State" else (D.geo_districts(), "properties.key")


def india_map(df, loc_col, val_col, label_col, level="State", value_label="", fmt=lambda v: f"{v:,.0f}",
              scale="PhonePe Purple", style="Light", height=620, view=(22.5, 80.0, 3.4), bubble_col=None,
              bubble_label=""):
    gj, key = _geo(level)
    df = df.dropna(subset=[val_col])
    hover = [f"<b>{n}</b><br>{value_label}: {fmt(v)}" for n, v in zip(df[label_col], df[val_col])]
    fig = go.Figure(go.Choroplethmap(
        geojson=gj, locations=df[loc_col], z=df[val_col], featureidkey=key,
        colorscale=T.COLOR_SCALES[scale], marker_opacity=0.85, marker_line_width=0.5,
        marker_line_color="white", customdata=hover, hovertemplate="%{customdata}<extra></extra>",
        colorbar=dict(title=value_label, thickness=12, len=0.7)))
    if bubble_col is not None and bubble_col in df:
        cen = D.centroids(level)
        b = df[df[loc_col].isin(cen)].dropna(subset=[bubble_col])
        v = b[bubble_col].astype(float)
        size = 6 + 34 * np.sqrt(v / v.max()) if v.max() > 0 else 8
        fig.add_trace(go.Scattermap(
            lat=[cen[k][0] for k in b[loc_col]], lon=[cen[k][1] for k in b[loc_col]], mode="markers",
            marker=dict(size=size, color="#ffb400", opacity=0.75),
            text=[f"<b>{n}</b><br>{bubble_label}: {x:,.0f}" for n, x in zip(b[label_col], v)],
            hovertemplate="%{text}<extra></extra>", name=bubble_label))
    fig.update_layout(map=dict(style=T.MAP_STYLES[style], center=dict(lat=view[0], lon=view[1]), zoom=view[2]),
                      height=height, margin=dict(l=0, r=0, t=0, b=0), legend=dict(x=0.01, y=0.99))
    return fig


def animated_map(df, loc_col, val_col, label_col, frame_col="period", level="State", value_label="",
                 scale="PhonePe Purple", style="Light", height=620, view=(22.5, 80.0, 3.4)):
    gj, key = _geo(level)
    df = df.sort_values(frame_col)
    cs = T.COLOR_SCALES[scale]
    fig = px.choropleth_map(df, geojson=gj, locations=loc_col, color=val_col, featureidkey=key,
                            hover_name=label_col, animation_frame=frame_col,
                            range_color=(float(df[val_col].min()), float(df[val_col].max())),
                            color_continuous_scale=cs, map_style=T.MAP_STYLES[style],
                            center=dict(lat=view[0], lon=view[1]), zoom=view[2], opacity=0.85,
                            labels={val_col: value_label}, hover_data={loc_col: False})
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0))
    return fig
