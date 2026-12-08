"""Advisor Explorer: a scorecard for every advisor, then a drill-down into one.

Extends Assignment 7 Page 2 (segment drill-through): the top-10-clients table
and the AUM trend now show one advisor instead of one tier.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import (BLUE, GREY, filter_caption, segment_clients, segment_monthly,
                        shared_filters, stop_if_empty)

# Flag an advisor whose fee rate is more than this many bps from the firm rate.
GAP_FLAG_BPS = 2.0

year, tiers, regions = shared_filters()
seg = segment_monthly()                       # selected tiers/regions, all years
current = seg[seg["year"] == year]

st.title("Advisor Explorer")
filter_caption()
stop_if_empty(current)

firm_bps = m.effective_fee_rate_bps(current)


# ---------------------------------------------------------------------------
# Scorecard: one row per advisor (same filters as the firm number it's compared to)
# ---------------------------------------------------------------------------
def flag(gap):
    """Text flag for an advisor's fee-rate gap vs. the firm."""
    if pd.isna(gap):
        return "n/a"
    if gap < -GAP_FLAG_BPS:
        return "⚠️ Below firm"
    if gap > GAP_FLAG_BPS:
        return "▲ Above firm"
    return "In line"


rows = []
for (advisor_id, advisor, region), adv in seg.groupby(["advisor_id", "advisor", "region"]):
    adv_now = adv[adv["year"] == year]
    if adv_now.empty:
        continue
    split = m.growth_split(adv, year)
    bps = m.effective_fee_rate_bps(adv_now)
    alpha = m.weighted_alpha(adv_now)
    rows.append({
        "advisor_id": advisor_id,
        "Advisor": advisor,
        "Region": region,
        "Ending AUM": split["ending_aum"],
        "AUM YoY": split["aum_yoy_pct"] * 100,
        "Clients": m.ending_clients(adv_now),
        "Net Flows": split["net_flows"],
        "Fee rate (bps)": bps,
        "Gap vs firm (bps)": bps - firm_bps,
        "Flag": flag(bps - firm_bps),
        "Alpha": alpha * 100,
        "Alpha signal": m.alpha_signal(alpha),
    })
scorecard = pd.DataFrame(rows)
stop_if_empty(scorecard)
scorecard = scorecard.sort_values("Ending AUM", ascending=False).reset_index(drop=True)

below = scorecard[scorecard["Gap vs firm (bps)"] < -GAP_FLAG_BPS]
st.subheader(
    f"{len(below)} of {len(scorecard)} advisors charge more than {GAP_FLAG_BPS:.0f} bps below "
    f"the firm's {firm_bps:.1f} bps fee rate in {year}"
)
st.dataframe(
    scorecard.drop(columns="advisor_id"),
    hide_index=True,
    width="stretch",
    column_config={
        "Ending AUM": st.column_config.NumberColumn("Ending AUM ($)", format="compact"),
        "AUM YoY": st.column_config.NumberColumn("AUM YoY %", format="%.1f%%"),
        "Clients": st.column_config.NumberColumn(format="%d"),
        "Net Flows": st.column_config.NumberColumn("Net Flows ($)", format="compact"),
        "Fee rate (bps)": st.column_config.NumberColumn(format="%.1f"),
        "Gap vs firm (bps)": st.column_config.NumberColumn(
            format="%+.1f", help="Advisor fee rate minus the firm fee rate (same filters)."),
        "Flag": st.column_config.TextColumn(
            help=f"Below / above firm = more than {GAP_FLAG_BPS:.0f} bps from the firm rate."),
        "Alpha": st.column_config.NumberColumn(
            "AUM-weighted alpha", format="%.1f%%",
            help="At the last month of the year; suspect returns excluded."),
        "Alpha signal": st.column_config.TextColumn(
            help="Outperforming > +0.5%, Underperforming < −0.5%, otherwise In line."),
    },
)
st.caption(f"Sorted by Ending AUM. Gap vs firm compares each advisor's fee rate with the firm's "
           f"{firm_bps:.1f} bps under the same filters; ⚠️ flags gaps below −{GAP_FLAG_BPS:.0f} bps.")

# Sorted bar chart of the gap, from zero; the one accent color marks the flagged advisors.
gap = scorecard.sort_values("Gap vs firm (bps)")
gap["color"] = [BLUE if g < -GAP_FLAG_BPS else GREY for g in gap["Gap vs firm (bps)"]]
fig = px.bar(gap, x="Gap vs firm (bps)", y="Advisor", orientation="h",
             color="color", color_discrete_map="identity",
             title="Fee-rate gap vs. firm, by advisor (blue = more than "
                   f"{GAP_FLAG_BPS:.0f} bps below the firm)",
             labels={"Advisor": ""})
fig.update_yaxes(categoryorder="array", categoryarray=gap["Advisor"].tolist()[::-1])
fig.update_xaxes(ticksuffix=" bps", zeroline=True)
fig.update_traces(hovertemplate="%{y}: %{x:+.1f} bps<extra></extra>")
fig.update_layout(showlegend=False, height=max(320, 22 * len(gap) + 120), margin=dict(t=60))
with st.expander("Show fee-rate gap chart"):
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------------------
# Drill-down: one advisor
# ---------------------------------------------------------------------------
st.divider()
names = scorecard["Advisor"].tolist()
advisor = st.selectbox("Drill into an advisor", names, key="advisor_pick")
row = scorecard[scorecard["Advisor"] == advisor].iloc[0]
adv_all = seg[seg["advisor_id"] == row["advisor_id"]]
adv_now = adv_all[adv_all["year"] == year]
split = m.growth_split(adv_all, year)

st.subheader(f"{advisor} ({row['Region']}): {m.money(split['ending_aum'])} AUM, "
             f"{row['Clients']:.0f} clients, {row['Flag'].lower()} on fees")
filter_caption(extra=f"Advisor: {advisor}")

c1, c2, c3, c4 = st.columns(4)
yoy = split["aum_yoy_pct"]
c1.metric("Ending AUM", m.money(split["ending_aum"]),
          delta=None if pd.isna(yoy) else f"{yoy:+.1%} YoY")
c2.metric("Clients", f"{row['Clients']:.0f}")
c3.metric("Fee rate", m.bps(row["Fee rate (bps)"]),
          delta=f"{row['Gap vs firm (bps)']:+.1f} bps vs firm")
c4.metric("AUM-weighted alpha", m.pct(row["Alpha"] / 100), delta=row["Alpha signal"],
          delta_color="off")

left, right = st.columns([1, 1.2])

# Top 10 clients by Ending AUM (Assignment 7 Page 2 table, now per advisor).
with left:
    snaps = segment_clients()
    snaps = snaps[snaps["advisor_id"] == row["advisor_id"]]
    clients = m.client_year_end(snaps, year)
    if clients.empty:
        st.info("No clients for this advisor with the current filters.")
    else:
        top = clients.nlargest(10, "ending_aum")
        totals = m.client_totals(top)
        st.markdown("**Top 10 clients by Ending AUM**")
        st.dataframe(
            pd.DataFrame({
                "Client": top["client"],
                "Tier": top["client_tier"],
                "Ending AUM": top["ending_aum"],
                "AUM YoY": top["aum_yoy"] * 100,
                "Alpha": top["alpha"] * 100,
            }),
            hide_index=True,
            width="stretch",
            column_config={
                "Ending AUM": st.column_config.NumberColumn("Ending AUM ($)", format="compact"),
                "AUM YoY": st.column_config.NumberColumn("AUM YoY %", format="%.1f%%"),
                "Alpha": st.column_config.NumberColumn("Alpha", format="%.1f%%",
                                                       help="Blank = suspect return, excluded."),
            },
        )
        st.caption(f"**Top 10 total:** {m.money(totals['ending_aum'])} · AUM YoY "
                   f"{m.pct(totals['aum_yoy'])} · AUM-weighted alpha {m.pct(totals['alpha'])}")

# AUM through the year (month-start snapshots).
with right:
    by_month = adv_now.groupby("month", as_index=False)["ending_aum"].sum()
    by_month["aum_millions"] = by_month["ending_aum"] / 1e6
    if pd.isna(yoy):
        title = f"{advisor}'s AUM ended {year} at {m.money(split['ending_aum'])}"
    else:
        verb = "grew" if yoy >= 0 else "fell"
        title = f"{advisor}'s AUM {verb} {abs(yoy):.1%} in {year}, to {m.money(split['ending_aum'])}"
    fig = px.line(by_month, x="month", y="aum_millions", markers=True,
                  labels={"month": "", "aum_millions": ""})
    fig.update_layout(height=400, margin=dict(t=70),
                      title=dict(text=title, subtitle=dict(text="AUM through the year (month-start snapshots)")))
    fig.update_traces(line_color=BLUE, hovertemplate="%{x|%b %Y}<br>$%{y:,.1f}M<extra></extra>")
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="M")
    st.plotly_chart(fig, width="stretch")
