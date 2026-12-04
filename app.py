"""PhonePe Pulse Analytics – entry point (navigation + global filters)."""
import streamlit as st

from utils import data as D
from utils import theme as T

st.set_page_config(page_title="PhonePe Pulse Analytics", page_icon="💜", layout="wide",
                   initial_sidebar_state="expanded")
T.inject_css()

d = D.load()
DEFAULTS = {"g_year": D.ALL, "g_quarter": D.ALL, "g_state": D.ALL_INDIA, "g_ttype": D.ALL}


def _reset():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


pages = [
    st.Page("views/home.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("views/geo_explorer.py", title="Geo Explorer", icon=":material/map:"),
    st.Page("views/transactions.py", title="Transactions", icon=":material/payments:"),
    st.Page("views/users.py", title="Users & Devices", icon=":material/smartphone:"),
    st.Page("views/growth.py", title="Growth & KPIs", icon=":material/trending_up:"),
    st.Page("views/top_performers.py", title="Top Performers", icon=":material/emoji_events:"),
    st.Page("views/insights.py", title="Insights & Data", icon=":material/lightbulb:"),
]
pg = st.navigation(pages, position="top")

with st.sidebar:
    st.markdown("### 💜 PhonePe Pulse")
    st.caption("Global filters · apply to every page")
    st.selectbox("Year", [D.ALL] + sorted(d["agg_txn"].year.unique().astype(str)), key="g_year")
    st.selectbox("Quarter", [D.ALL, "Q1", "Q2", "Q3", "Q4"], key="g_quarter")
    st.selectbox("State / UT", [D.ALL_INDIA] + sorted(d["agg_txn"].state.unique()), key="g_state")
    st.selectbox("Transaction type", [D.ALL] + sorted(d["agg_txn"].trans_type.unique()), key="g_ttype")
    st.button("↺ Reset filters", on_click=_reset, width="stretch")
    st.divider()
    st.caption("Data: PhonePe Pulse (2018 Q1 – 2022 Q4). Transactions are per-quarter flows; "
               "registered users are cumulative snapshots.")

pg.run()
