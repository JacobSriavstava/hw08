"""Growth Overview: rebuilds Assignment 7 Page 1 ("Where did growth come from?")."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import (ABOUT_MARKET_CHANGE, BLUE, DARK_GREY, GREY, filter_caption,
                        millions, segment_monthly, shared_filters, stop_if_empty)

year, tiers, regions = shared_filters()
seg = segment_monthly()                       # selected tiers/regions, all years
current = seg[seg["year"] == year]

st.title("Growth Overview")
filter_caption()
stop_if_empty(current)

split = m.growth_split(seg, year)
# Prior year for the *filtered segment*, not just the firm (Claude Code review, finding 4).
has_ly = not pd.isna(split["ending_aum_ly"])


# ---------------------------------------------------------------------------
# Insight titles, written from the data
# ---------------------------------------------------------------------------
def waterfall_title(s):
    """Headline for the flows-vs-market chart."""
    total, flows, market = s["aum_change"], s["net_flows"], s["market_change"]
    if total > 0 and market >= flows:
        return (f"Markets drove {market / total:.0%} of {year} AUM growth; "
                f"new money added only {flows / total:.0%}")
    if total > 0:
        return (f"New money drove {flows / total:.0%} of {year} AUM growth; "
                f"markets added {market / total:.0%}")
    return f"AUM fell {millions(-total)} in {year}"


def mix_title(breakdown, by, singular):
    """Headline for a growth-by-group chart."""
    names = breakdown[by].tolist()
    lost = breakdown.loc[breakdown["aum_change"] < 0, by].tolist()
    if lost:
        if len(names) == 1:
            return f"{names[0]} lost AUM in {year}"
        return f"{len(lost)} of {len(names)} {singular}s lost AUM in {year}"
    new_money = breakdown.loc[breakdown["net_flows_share"] > 0.5, by].tolist()
    if len(names) == 1:
        return f"{names[0]} grew mostly from {'new money' if new_money else 'markets'} in {year}"
    shares = breakdown["net_flows_share"].dropna()
    if shares.empty:
        return f"Growth by {singular} in {year}"
    if not new_money:
        low = round(shares.min() * 100)
        high = round(shares.max() * 100)
        share = f"{low}%" if low == high else f"{low}–{high}%"
        return f"Every {singular} grew mostly from markets; new money was only {share}"
    if len(new_money) == len(names):
        return f"Every {singular} grew mostly from new money in {year}"
    if len(new_money) == 1:
        return f"Only {new_money[0]} grew mostly from new money in {year}"
    return f"{' and '.join(new_money)} grew mostly from new money in {year}"


def mix_chart(breakdown, by, title):
    """Stacked bars: share of each group's AUM change from Market Change vs. Net Flows.

    100% stacked (like Power BI) when both parts are positive for every group;
    otherwise stacked dollars, because shares of a loss are misleading.
    Groups are sorted by Net Flows share, largest on top.
    """
    breakdown = breakdown.sort_values("net_flows_share", ascending=True)
    as_share = bool((breakdown[["net_flows", "market_change"]] >= 0).all().all())

    long = breakdown.melt(id_vars=by, value_vars=["market_change", "net_flows"],
                          var_name="part", value_name="dollars")
    shares = breakdown.melt(id_vars=by, value_vars=["market_share", "net_flows_share"])
    long["share"] = shares["value"].values
    long["part"] = long["part"].map({"market_change": "Market Change", "net_flows": "Net Flows"})
    long["amount"] = long["dollars"].map(millions)
    if as_share:
        long["x"] = long["share"] * 100
        long["label"] = [f"{s:.1%}" if p == "Net Flows" else "" for p, s in zip(long["part"], long["share"])]
    else:
        long["x"] = long["dollars"] / 1e6
        long["label"] = ""

    fig = px.bar(
        long, x="x", y=by, color="part", orientation="h", text="label", title=title,
        color_discrete_map={"Market Change": GREY, "Net Flows": BLUE},
        category_orders={"part": ["Market Change", "Net Flows"], by: breakdown[by].tolist()[::-1]},
        hover_data={"amount": True, "x": False, "label": False, "part": True},
        labels={"x": "", by: "", "part": "", "amount": "Amount"},
    )
    fig.update_layout(barmode="relative", height=340, legend=dict(orientation="h", y=-0.15),
                      uniformtext_minsize=10, uniformtext_mode="hide", margin=dict(t=60))
    if as_share:
        fig.update_xaxes(ticksuffix="%", range=[0, 100])
    else:
        fig.update_xaxes(tickprefix="$", ticksuffix="M")
    fig.update_traces(textposition="inside")
    return fig, as_share


# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
yoy = split["aum_yoy_pct"]
c1.metric("Ending AUM", m.money(split["ending_aum"]),
          delta=None if pd.isna(yoy) else f"{yoy:+.1%} YoY",
          help="AUM at the last month of the year (a balance, never summed across months).")
c2.metric("Net Flows", m.money(split["net_flows"]),
          help="Deposits minus withdrawals during the year.")
c3.metric("Market Change", m.money(split["market_change"]),
          help="(Ending AUM − Ending AUM last year) − Net Flows. See the note below.")
c4.metric("Organic Growth", m.pct(split["organic_growth"], 2),
          help="Net Flows ÷ Ending AUM last year.")

if not has_ly:
    st.info(f"{year} is the first year of data, so there is no prior year to split growth into "
            "Market Change and Net Flows. Pick a later year to see the growth split.")
else:
    # -----------------------------------------------------------------------
    # Row 1: waterfall | growth by client tier
    # -----------------------------------------------------------------------
    left, right = st.columns(2)
    with left:
        flows, market, total = split["net_flows"], split["market_change"], split["aum_change"]
        fig = go.Figure(go.Bar(
            x=["Net flows", "Market change", "Total AUM change"],
            y=[flows / 1e6, market / 1e6, total / 1e6],
            base=[0, flows / 1e6, 0],          # market change starts where net flows end
            marker_color=[BLUE, GREY, DARK_GREY],
            text=[millions(v) for v in (flows, market, total)],
            textposition="outside", cliponaxis=False,
            hovertemplate="%{x}: %{text}<extra></extra>",
        ))
        fig.update_layout(title=waterfall_title(split), height=380, showlegend=False,
                          margin=dict(t=60))
        fig.update_yaxes(tickprefix="$", ticksuffix="M", zeroline=True)
        st.plotly_chart(fig, width="stretch")
        st.caption(ABOUT_MARKET_CHANGE)

    with right:
        by_tier = m.growth_breakdown(seg, year, "client_tier")
        fig, as_share = mix_chart(by_tier, "client_tier", mix_title(by_tier, "client_tier", "tier"))
        st.plotly_chart(fig, width="stretch")
        if not as_share:
            st.caption("Some parts were negative this year, so bars show dollars, not shares.")

    # -----------------------------------------------------------------------
    # Row 2: growth by region | AUM trend
    # -----------------------------------------------------------------------
    left, right = st.columns(2)
    with left:
        by_region = m.growth_breakdown(seg, year, "region")
        fig, as_share = mix_chart(by_region, "region", mix_title(by_region, "region", "region"))
        st.plotly_chart(fig, width="stretch")
        if not as_share:
            st.caption("Some parts were negative this year, so bars show dollars, not shares.")
    trend_slot = right

if not has_ly:
    trend_slot = st.container()

# ---------------------------------------------------------------------------
# AUM trend: one total per month (summed across tiers/advisors within the month only)
# ---------------------------------------------------------------------------
with trend_slot:
    by_month = seg.groupby("month", as_index=False)["ending_aum"].sum()
    by_month["aum_billions"] = by_month["ending_aum"] / 1e9
    start = by_month["aum_billions"].iloc[0]
    end_this_year = split["ending_aum"] / 1e9
    fig = px.line(by_month, x="month", y="aum_billions", markers=False,
                  title=f"AUM reached ${end_this_year:.2f}B at the end of {year}, "
                        f"up from ${start:.2f}B in {by_month['month'].iloc[0]:%b %Y}",
                  labels={"month": "", "aum_billions": ""})
    fig.update_traces(line_color=BLUE, hovertemplate="%{x|%b %Y}<br>$%{y:.2f}B<extra></extra>")
    fig.add_vrect(x0=pd.Timestamp(year, 1, 1), x1=pd.Timestamp(year, 12, 31),
                  fillcolor=GREY, opacity=0.25, line_width=0,
                  annotation_text=str(year), annotation_position="top left")
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B")
    fig.update_layout(height=340, margin=dict(t=60))
    st.plotly_chart(fig, width="stretch")
    st.caption("Month-start snapshots; the shaded band is the selected year.")
