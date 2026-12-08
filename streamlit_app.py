"""Wildcat Capital Insights: entry point.

Sets up the page, loads the data once (cached), draws the shared sidebar
filters, and hands off to the selected page with st.navigation.

Run locally from the hw08/ folder:  streamlit run streamlit_app.py
"""

import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables
from wildcat.ui import REGION_KEY, TIER_KEY, TIER_ORDER, YEAR_KEY

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="📈", layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def get_data():
    """Read the CSVs and build both tables once; every page reuses the cached result."""
    tables = load_tables()
    return build_monthly(tables), client_snapshots(tables)


monthly, clients = get_data()

# Pages read the cached tables from session state, so they never re-read the raw files.
st.session_state["monthly"] = monthly
st.session_state["clients"] = clients

# ---------------------------------------------------------------------------
# Shared sidebar filters: stored with key= so they persist across pages.
# ---------------------------------------------------------------------------
all_years = sorted(monthly["year"].unique().tolist())
all_tiers = [t for t in TIER_ORDER if t in set(monthly["client_tier"])]
all_regions = sorted(monthly["region"].unique().tolist())

with st.sidebar:
    st.header("Filters")
    st.caption("These apply to every page.")
    st.selectbox(
        "Year", all_years,
        index=all_years.index(2024) if 2024 in all_years else len(all_years) - 1,
        key=YEAR_KEY,
    )
    st.multiselect("Client tier", all_tiers, default=all_tiers, key=TIER_KEY)
    st.multiselect("Region", all_regions, default=all_regions, key=REGION_KEY)

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon="📊", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon="👥"),
    st.Page("app_pages/about.py", title="About", icon="ℹ️"),
]
st.navigation(pages).run()
