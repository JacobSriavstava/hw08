"""Client Explorer: filter the client list, download it, and see one client's return vs. benchmark.

New beyond the Assignment 7 report. Uses client_snapshots() (client x month)
and dim_benchmark for the benchmark name. The risk-profile slicer from
Assignment 7 Page 1 lives here, because risk profile is a client attribute.
"""

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import BLUE, DARK_GREY, filter_caption, segment_clients, shared_filters, stop_if_empty

year, tiers, regions = shared_filters()
snaps = segment_clients()                     # selected tiers/regions, all years

st.title("Client Explorer")
filter_caption()
stop_if_empty(snaps[snaps["year"] == year])

# ---------------------------------------------------------------------------
# Page-only filters
# ---------------------------------------------------------------------------
all_clients = st.session_state["clients"]
risk_options = sorted(all_clients["risk_profile"].unique())
aum_max = math.ceil(all_clients["aum"].max() / 1e6)      # fixed bounds, so the slider never breaks

f1, f2, f3 = st.columns([1.4, 1.4, 1])
risk = f1.multiselect("Risk profile", risk_options, default=risk_options, key="cx_risk")
aum_range = f2.slider("Ending AUM range ($M)", 0.0, float(aum_max), (0.0, float(aum_max)),
                      step=0.5, key="cx_aum")
exclude_suspect = f3.checkbox("Exclude suspect returns", value=True, key="cx_exclude_suspect",
                              help="Drop clients whose year-end return is flagged is_return_suspect = 1.")

# ---------------------------------------------------------------------------
# Client list: one row per client at year end (last month with AUM > 0)
# ---------------------------------------------------------------------------
clients = m.client_year_end(snaps, year)
clients = clients[clients["risk_profile"].isin(risk)]
clients = clients[clients["ending_aum"].between(aum_range[0] * 1e6, aum_range[1] * 1e6)]
n_suspect = int((clients["is_return_suspect"] == 1).sum())
if exclude_suspect:
    clients = clients[clients["is_return_suspect"] == 0]

page_filters = (f"Risk: {'All' if len(risk) == len(risk_options) else ', '.join(risk) or 'None'} · "
                f"AUM ${aum_range[0]:g}M–${aum_range[1]:g}M · "
                f"Suspect returns {'excluded' if exclude_suspect else 'included'}")
stop_if_empty(clients, "No clients match these filters. Widen the risk profile or AUM range.")

clients = clients.sort_values("ending_aum", ascending=False).reset_index(drop=True)
clients["beat"] = clients["return_ytd"] > clients["benchmark_return_ytd"]
beat_share = clients.loc[clients["is_return_suspect"] == 0, "beat"].mean()

noun = "client" if len(clients) == 1 else "clients"
st.subheader(f"{len(clients):,} {noun} · {m.pct(beat_share, 0)} beat their benchmark in {year}")
st.caption(page_filters + (f" · {n_suspect} suspect returns removed" if exclude_suspect and n_suspect else ""))

table = pd.DataFrame({
    "Client": clients["client"],
    "Tier": clients["client_tier"],
    "Risk profile": clients["risk_profile"],
    "Advisor": clients["advisor"],
    "Region": clients["region"],
    "Benchmark": clients["benchmark"],
    "Ending AUM": clients["ending_aum"],
    "AUM YoY %": clients["aum_yoy"] * 100,
    "Return YTD %": clients["return_ytd"] * 100,
    "Benchmark YTD %": clients["benchmark_return_ytd"] * 100,
    "Alpha %": clients["alpha"] * 100,
    "Suspect return": clients["is_return_suspect"] == 1,
})
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    height=380,
    column_config={
        "Ending AUM": st.column_config.NumberColumn("Ending AUM ($)", format="compact"),
        "AUM YoY %": st.column_config.NumberColumn(format="%.1f%%"),
        "Return YTD %": st.column_config.NumberColumn(format="%.1f%%"),
        "Benchmark YTD %": st.column_config.NumberColumn(format="%.1f%%"),
        "Alpha %": st.column_config.NumberColumn(format="%.1f%%",
                                                 help="Blank when the return is suspect."),
        "Suspect return": st.column_config.CheckboxColumn(),
    },
)
st.download_button(
    "⬇️ Download client list (CSV)",
    data=table.to_csv(index=False),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
)

# ---------------------------------------------------------------------------
# Detail: one client's return vs. benchmark through the year
# ---------------------------------------------------------------------------
st.divider()
client = st.selectbox("Client detail", clients["client"].tolist(), key="cx_client",
                      help="Type to search. Listed by Ending AUM, largest first.")
row = clients[clients["client"] == client].iloc[0]
history = snaps[(snaps["client_id"] == row["client_id"]) & (snaps["year"] == year)].sort_values("month")

gap = row["return_ytd"] - row["benchmark_return_ytd"]
verdict = "beat" if gap > 0 else "trailed"
st.subheader(f"{client} {verdict} the {row['benchmark']} by {abs(gap) * 100:.1f} points in {year}")
filter_caption(extra=f"Client: {client}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", m.money(row["ending_aum"]),
          delta=None if pd.isna(row["aum_yoy"]) else f"{row['aum_yoy']:+.1%} YoY")
c2.metric("Return YTD", m.pct(row["return_ytd"]))
c3.metric(f"Benchmark YTD ({row['benchmark']})", m.pct(row["benchmark_return_ytd"]))
c4.metric("Active alpha", m.pct(row["alpha"]),
          delta=m.alpha_signal(row["alpha"]), delta_color="off")
st.caption(f"{row['client_tier']} · {row['risk_profile']} · Advisor: {row['advisor']} ({row['region']})")

fig = go.Figure()
fig.add_trace(go.Scatter(x=history["month"], y=history["benchmark_return_ytd"] * 100,
                         name=row["benchmark"], mode="lines",
                         line=dict(color=DARK_GREY, dash="dash"),
                         hovertemplate="%{x|%b %Y}<br>Benchmark: %{y:.1f}%<extra></extra>"))
fig.add_trace(go.Scatter(x=history["month"], y=history["return_ytd"] * 100,
                         name="Client", mode="lines+markers", line=dict(color=BLUE),
                         hovertemplate="%{x|%b %Y}<br>Client: %{y:.1f}%<extra></extra>"))
suspect = history[history["is_return_suspect"] == 1]
if not suspect.empty:
    fig.add_trace(go.Scatter(x=suspect["month"], y=suspect["return_ytd"] * 100,
                             name="Suspect return", mode="markers",
                             marker=dict(symbol="x", size=11, color="#D62728"),
                             hovertemplate="%{x|%b %Y}<br>Suspect: %{y:.1f}%<extra></extra>"))
fig.add_hline(y=0, line_width=1, line_color="#888")
fig.update_layout(
    height=380, margin=dict(t=60), legend=dict(orientation="h", y=-0.15),
    title=dict(text="Year-to-date return vs. benchmark",
               subtitle=dict(text="Month-start snapshots; a gap above the dashed line is positive alpha")),
)
fig.update_yaxes(ticksuffix="%")
st.plotly_chart(fig, width="stretch")
if not suspect.empty:
    st.caption(f"✖ {len(suspect)} month(s) this year have a suspect return; they are left out of "
               "AUM-weighted alpha everywhere in the app.")
