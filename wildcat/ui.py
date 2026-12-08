"""Small Streamlit helpers shared by the pages (filters, caption, empty states, colors).

The KPI logic lives in wildcat/metrics.py; this file only reads the shared
sidebar filters and draws things.
"""

import streamlit as st

from wildcat.data import apply_filters

# One accent color (as in ICE 13 / Power BI); everything else grey.
BLUE = "#118DFF"
GREY = "#C8C8C8"
DARK_GREY = "#9AA0A6"
TIER_ORDER = ["Retail", "HNW", "UHNW"]

# Keys of the shared sidebar widgets in st.session_state.
YEAR_KEY = "year"
TIER_KEY = "tiers"
REGION_KEY = "regions"

ABOUT_MARKET_CHANGE = (
    "**About Market Change:** the part of the year's AUM change not explained by "
    "net new money. It includes investment performance plus fees, other cash "
    "effects, and the balances of clients who joined or left. It is not pure "
    "market return."
)


def shared_filters():
    """The sidebar selections: (year, tiers, regions)."""
    s = st.session_state
    return s[YEAR_KEY], s[TIER_KEY], s[REGION_KEY]


def segment_monthly():
    """Monthly table filtered by the sidebar tier and region, all years (so last year is available)."""
    _, tiers, regions = shared_filters()
    return apply_filters(st.session_state["monthly"], tiers=tiers, regions=regions)


def segment_clients():
    """Client snapshots filtered by the sidebar tier and region, all years."""
    _, tiers, regions = shared_filters()
    return apply_filters(st.session_state["clients"], tiers=tiers, regions=regions)


def _describe(selected, all_options):
    """'All', 'None', or the selected names, for the caption."""
    if not selected:
        return "None"
    return "All" if len(selected) == len(all_options) else ", ".join(selected)


def filter_caption(extra=""):
    """Show a caption stating the active sidebar filters (plus any page-specific ones)."""
    year, tiers, regions = shared_filters()
    monthly = st.session_state["monthly"]
    all_tiers = [t for t in TIER_ORDER if t in set(monthly["client_tier"])]
    all_regions = sorted(monthly["region"].unique())
    has_ly = (year - 1) in set(monthly["year"])
    comparison = f"{year} vs {year - 1}" if has_ly else f"{year} (first year, no prior year)"
    text = (f"Showing {comparison} · Client tier: {_describe(tiers, all_tiers)} · "
            f"Region: {_describe(regions, all_regions)}")
    if extra:
        text += f" · {extra}"
    st.caption(text)


def stop_if_empty(df, message="No data for this filter combination. "
                              "Pick at least one client tier and one region, or widen the filters."):
    """Show a warning and stop the page if df has no rows (never an empty chart or traceback)."""
    if df is None or df.empty:
        st.warning(message)
        st.stop()


def millions(x):
    """Format dollars in millions like Power BI: $2,007M or -$24M."""
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x) / 1e6:,.0f}M"
