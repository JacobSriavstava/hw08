# Wildcat Capital Insights — App Spec

**Assignment 8, MIS3060.** This app rebuilds my Assignment 7 Power BI report, *"Where did 2024 growth come from?"*, as a multi-page Streamlit app and adds advisor and client drill-downs.

**Managing director's request:** "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director | Where did 2024 AUM growth come from: new money (net flows) or the market? |
| **Advisor Explorer** | Managing director, team leads | Which advisors manage the most AUM, and whose fee rate is below the firm's? |
| **Client Explorer** | Advisors | How is each client doing, and is their return beating their benchmark? |
| **About** | Anyone using the app | How is each number defined, what are the data's limits, and can I trust it? |

---

## 2. Design from Power BI

Screenshots of the Assignment 7 report are in `design/`:
- `design/a7_page1_growth.png`: Page 1, growth analysis
- `design/a7_page2_segment_detail.png`: Page 2, segment drill-through (shown for UHNW, 2024)

### A7 Page 1: Growth analysis → Streamlit **Growth Overview**

| Power BI visual | What it shows | Streamlit element | Same / Added / Changed |
|---|---|---|---|
| KPI card (Ending AUM, AUM YoY %) | $12.73B, +19.6% in 2024 | `st.metric("Ending AUM", money(...), delta=YoY %)` | Same |
| — | — | `st.metric` cards for Net Flows, Market Change, Organic Growth | **Added:** Power BI showed only Ending AUM as a card; the other three are the core of the growth split, so they get cards too |
| Waterfall: *"Markets drove 96% of 2024 AUM growth; new money added only 4%"* | Net flows $78M + Market change $2,007M = Total AUM change $2,085M | `go.Waterfall` (Plotly), measures `relative, relative, total` | Same, with the same insight title, updated automatically for the selected year |
| 100% stacked bar by client tier: *"Only Retail grew mostly from new money in 2024"* | Share of AUM change from Market Change vs. Net Flows for Retail, HNW, UHNW | Plotly horizontal bar, `barmode="stack"`, `barnorm="percent"` | Same; bars sorted by Net Flows share |
| 100% stacked bar by region: *"Every region grew mostly from markets; new money was only 3–4%"* | The same split for Northeast, Mid-Atlantic, Southeast, West, Midwest | Plotly horizontal bar, `barmode="stack"`, `barnorm="percent"` | Same; bars sorted by Net Flows share |
| Year slicer (radio buttons, single select) | Defaults to 2024 | Sidebar `st.selectbox("Year", key="year")` | **Changed:** shared across all pages |
| `risk_profile` slicer (dropdown) | Filters the page by client risk profile | Moved to the **Client Explorer** as a page-only filter | **Changed:** the Growth Overview uses the monthly table (month × tier × advisor), which has no risk profile column. Risk profile is a client attribute, so it lives on the client-level page |
| Text box: "About Market Change…" | Says Market Change is a residual, not pure market return | `st.caption` under the waterfall and a full note on the About page | Same |
| — | — | AUM trend line (monthly firm AUM for the selected year) | **Added:** the assignment requires an AUM trend on this page |
| — | — | `st.caption` listing the active filters | **Added** |

### A7 Page 2: Segment detail (drill-through) → Streamlit **Advisor Explorer** and sidebar tier filter

| Power BI visual | What it shows | Streamlit element | Same / Added / Changed |
|---|---|---|---|
| Drill-through from a tier bar + back button | Opens detail for one segment (e.g. UHNW, 2024) | Sidebar `st.multiselect("Client tier", key="tiers")` + `selectbox` drill-downs | **Changed:** Streamlit has no drill-through. Choosing a tier in the sidebar filters every page to that segment, and the Advisor and Client Explorers use a `selectbox` to drill into one advisor or client. No back button is needed |
| Title card: "Segment detail: UHNW clients, 2024" | Names the segment shown | Page title + `st.caption` with the active filters | Same idea; the caption updates with the filters |
| Table: *Top 10 clients by Ending AUM* (Ending AUM, AUM YoY %, AUM-Weighted Alpha, total row) | e.g. UHNW top 10 total $784,005,019, YoY 22.0%, alpha 1.7% | `st.dataframe` with `st.column_config` formatting, shown in the **Advisor Explorer** drill-down for the selected advisor | Same columns; **changed** scope from one tier to one advisor (and the tier filter still applies) |
| Line chart: *Segment AUM through the year (month-start snapshots)* | UHNW AUM, about $8.1B → $9.7B over 2024 | Plotly line chart: AUM trend for the selected advisor | Same chart type; **changed** to the advisor level |

### Added beyond Power BI

- **Advisor Explorer scorecard:** one row per advisor with Ending AUM, clients, fee rate, **gap vs. firm** (bps) and a flag for advisors below the firm rate.
- **Client Explorer:** client list with filters (risk profile, AUM range, exclude suspect returns), **CSV download** (`st.download_button`) and a detail view of one client's return vs. their benchmark (`dim_benchmark` is new for this page).
- **About page:** KPI definitions, data limitations and an audited AI-assisted summary.
- **Tests:** `tests/test_metrics.py` (pytest) checks the KPI functions against the Assignment 6 verified values.
- **Shared filters** that persist across every page (Power BI's slicers were per page).

---

## 3. Data plan

| Page | Table(s) | Grain |
|---|---|---|
| Growth Overview | `build_monthly()`: built from `fact_portfolio_snapshot`, `fact_transactions`, `fact_fees`, `dim_client`, `dim_advisor` | month × client tier × advisor (4,500 rows); region comes from the advisor |
| Advisor Explorer | `build_monthly()` for the scorecard and trend; `client_snapshots()` for the top 10 clients | Scorecard: one row per advisor. Top 10: client at the last month |
| Client Explorer | `client_snapshots()`: client-month rows with name, tier, risk profile, advisor, region, benchmark name (`dim_benchmark`) | client × month |
| About | No data table; static text + audit table | — |

**Balances** (take the last month in the selection, never sum across months):
- Ending AUM, Ending AUM LY
- Ending clients
- AUM-weighted alpha (computed at the last month)

**Flows** (sum across the months in the selection):
- Net Flows = Deposits − Withdrawals only
- Fees

**Rates** (recomputed from sums, never averaged):
- Effective fee rate (bps), Fee yield (bps) = fees × 12 × 10,000 ÷ sum of monthly AUM
- AUM YoY % = (Ending AUM − Ending AUM LY) ÷ Ending AUM LY
- Organic Growth = Net Flows ÷ Ending AUM LY
- Weighted alpha = `alpha_num` ÷ `alpha_den` (rows with `is_return_suspect = 1` excluded)

**Derived:**
- Market Change = (Ending AUM − Ending AUM LY) − Net Flows. This is a residual, not pure market return.
- 2020 is the first year, so Ending AUM LY, YoY %, Market Change and Organic Growth are **n/a (NaN)**, not zero.

**Reconciliation targets from the A7 report (2024, no filters), to confirm against Assignment 6:**

| Number | Value |
|---|---|
| Ending AUM | $12,729,572,079 |
| AUM YoY % | 19.6% |
| Net Flows | $78M |
| Market Change | $2,007M |
| Total AUM change | $2,085M |
| UHNW top 10 clients, Ending AUM total | $784,005,019 |

---

## 4. Shared state

**Sidebar filters on every page** are defined once in `streamlit_app.py` and stored in `st.session_state` with `key=`, so they persist when switching pages:

| Filter | Widget | Key | Default |
|---|---|---|---|
| Year | `st.selectbox` | `year` | 2024 |
| Client tier | `st.multiselect` | `tiers` | empty = all tiers |
| Region | `st.multiselect` | `regions` | empty = all regions |

Every page shows a `st.caption` with the active filters. If a filter combination returns no rows, the page shows `st.warning(...)` and calls `st.stop()`.

**Page-only filters:**

| Page | Filter | Widget |
|---|---|---|
| Advisor Explorer | Advisor to drill into | `st.selectbox` |
| Client Explorer | Risk profile | `st.multiselect` (moved from the A7 Page 1 slicer) |
| Client Explorer | AUM range | `st.slider` |
| Client Explorer | Exclude suspect returns | `st.checkbox` (default on) |
| Client Explorer | Client to drill into | `st.selectbox` |
