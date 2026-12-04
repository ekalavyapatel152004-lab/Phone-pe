"""Data layer: loading, cleaning, filtering and metric computation (all cached)."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data"
ALL_INDIA, ALL = "All India", "All"
FILES = ["aggregated_transaction", "aggregated_user", "map_transaction",
         "map_user", "top_transaction", "top_user"]
KEYS = {"aggregated_transaction": "agg_txn", "aggregated_user": "agg_user",
        "map_transaction": "map_txn", "map_user": "map_user",
        "top_transaction": "top_txn", "top_user": "top_user"}


def pretty_state(s: str) -> str:
    return s.replace("-&-", " & ").replace("-", " ").title()


@st.cache_data(show_spinner="Loading PhonePe Pulse data…")
def load() -> dict:
    gmap = pd.read_csv(DATA / "district_geo_map.csv")
    out = {}
    for f in FILES:
        df = pd.read_csv(DATA / f"{f}.csv", index_col=0).rename(columns={"states": "state_key"})
        df["state"] = df.state_key.map(pretty_state)
        df["period"] = df.year.astype(str) + " Q" + df.quarter.astype(str)
        df["pidx"] = df.year * 4 + df.quarter
        if "district" in df:
            df["district_clean"] = df.district.str.replace(" district", "", regex=False).str.strip()
            df["district"] = df.district_clean.str.title()
        if f.startswith("map_"):
            df = df.merge(gmap.rename(columns={"states": "state_key"}),
                          on=["state_key", "district_clean"], how="left")
            df["geo_key"] = np.where(df.geo_district.notna(),
                                     df.state_key + "|" + df.geo_district.fillna(""), None)
        out[KEYS[f]] = df
    return out


# ---------------- GeoJSON ----------------
@st.cache_data
def geo_states():
    return json.load(open(DATA / "india_states.geojson"))


@st.cache_data
def geo_districts():
    g = json.load(open(DATA / "india_districts.geojson"))
    for f in g["features"]:
        p = f["properties"]
        p["key"] = f'{p["state"]}|{p["district"]}'
    return g


def _bbox(coords, box):
    if isinstance(coords[0], (int, float)):
        box[0] = min(box[0], coords[0]); box[1] = min(box[1], coords[1])
        box[2] = max(box[2], coords[0]); box[3] = max(box[3], coords[1])
    else:
        for c in coords:
            _bbox(c, box)


@st.cache_data
def centroids(level: str) -> dict:
    """key -> (lat, lon) using bounding-box centres (good enough for bubble overlays)."""
    g = geo_states() if level == "State" else geo_districts()
    out = {}
    for f in g["features"]:
        box = [1e9, 1e9, -1e9, -1e9]
        _bbox(f["geometry"]["coordinates"], box)
        key = f["properties"]["state"] if level == "State" else f["properties"]["key"]
        out[key] = ((box[1] + box[3]) / 2, (box[0] + box[2]) / 2)
    return out


@st.cache_data
def state_view(state_key: str):
    """(lat, lon, zoom) that frames one state."""
    for f in geo_states()["features"]:
        if f["properties"]["state"] == state_key:
            box = [1e9, 1e9, -1e9, -1e9]
            _bbox(f["geometry"]["coordinates"], box)
            span = max(box[2] - box[0], box[3] - box[1])
            return (box[1] + box[3]) / 2, (box[0] + box[2]) / 2, max(3.2, min(8, 8.3 - math.log2(span)))
    return 22.5, 80.0, 3.4


# ---------------- filters ----------------
def get_filters() -> dict:
    s = st.session_state
    return {"year": s.get("g_year", ALL), "quarter": s.get("g_quarter", ALL),
            "state": s.get("g_state", ALL_INDIA), "ttype": s.get("g_ttype", ALL)}


def filt(df: pd.DataFrame, f: dict, skip=()) -> pd.DataFrame:
    m = pd.Series(True, index=df.index)
    if f["year"] != ALL and "year" not in skip:
        m &= df.year == int(f["year"])
    if f["quarter"] != ALL and "quarter" not in skip:
        m &= df.quarter == int(str(f["quarter"]).replace("Q", ""))
    if f["state"] != ALL_INDIA and "state" not in skip:
        m &= df.state == f["state"]
    if f["ttype"] != ALL and "ttype" not in skip and "trans_type" in df:
        m &= df.trans_type == f["ttype"]
    return df[m]


def users_snapshot(df: pd.DataFrame, by=None):
    """Registered users are CUMULATIVE per quarter -> never sum across periods;
    take the most recent period inside the selection."""
    if df.empty:
        return 0 if by is None else pd.Series(dtype=float)
    last = df[df.pidx == df.pidx.max()]
    return last.registered_user_counts.sum() if by is None else last.groupby(by).registered_user_counts.sum()


def period_label(f):
    y = "2018–2022" if f["year"] == ALL else f["year"]
    q = "" if f["quarter"] == ALL else f" · {f['quarter']}"
    return f"{y}{q}"


# ---------------- metrics ----------------
METRICS = {
    "Transaction value (₹)": ("amount", ",.0f"),
    "Transaction count": ("trans_counts", ",.0f"),
    "Registered users": ("users", ",.0f"),
    "Avg ticket size (₹)": ("avg_ticket", ",.0f"),
    "Transactions per user": ("txn_per_user", ",.1f"),
}


@st.cache_data
def state_metrics(year, quarter, ttype, state=ALL_INDIA) -> pd.DataFrame:
    d = load()
    f = {"year": year, "quarter": quarter, "state": ALL_INDIA, "ttype": ttype}
    t = filt(d["agg_txn"], f).groupby(["state_key", "state"], as_index=False)[["trans_counts", "amount"]].sum()
    u = users_snapshot(filt(d["map_user"], f), "state_key").rename("users").reset_index()
    m = t.merge(u, on="state_key", how="left")
    m["avg_ticket"] = m.amount / m.trans_counts.replace(0, np.nan)
    m["txn_per_user"] = m.trans_counts / m.users.replace(0, np.nan)
    return m


@st.cache_data
def state_period_metrics(ttype=ALL) -> pd.DataFrame:
    d = load()
    f = {"year": ALL, "quarter": ALL, "state": ALL_INDIA, "ttype": ttype}
    keys = ["state_key", "state", "year", "quarter", "period", "pidx"]
    t = filt(d["agg_txn"], f).groupby(keys, as_index=False)[["trans_counts", "amount"]].sum()
    u = d["map_user"].groupby(keys, as_index=False).registered_user_counts.sum().rename(
        columns={"registered_user_counts": "users"})
    m = t.merge(u, on=keys, how="left").sort_values("pidx")
    m["avg_ticket"] = m.amount / m.trans_counts.replace(0, np.nan)
    m["txn_per_user"] = m.trans_counts / m.users.replace(0, np.nan)
    return m


@st.cache_data
def district_metrics(year, quarter, state=ALL_INDIA) -> pd.DataFrame:
    d = load()
    f = {"year": year, "quarter": quarter, "state": state, "ttype": ALL}
    t = filt(d["map_txn"], f)
    t = t.dropna(subset=["geo_key"]).groupby(["state_key", "state", "geo_key"], as_index=False)[["trans_counts", "amount"]].sum()
    mu = filt(d["map_user"], f).dropna(subset=["geo_key"])
    u = users_snapshot(mu, "geo_key").rename("users").reset_index()
    m = t.merge(u, on="geo_key", how="left")
    m["district"] = m.geo_key.str.split("|").str[1].str.title()
    m["avg_ticket"] = m.amount / m.trans_counts.replace(0, np.nan)
    m["txn_per_user"] = m.trans_counts / m.users.replace(0, np.nan)
    return m


def growth(cur, prev):
    return None if not prev else (cur / prev - 1) * 100


def cagr(first, last, years):
    if first is None or first <= 0 or years <= 0:
        return np.nan
    return ((last / first) ** (1 / years) - 1) * 100
