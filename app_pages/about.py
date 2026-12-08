"""About: KPI definitions, data limitations, and the audited AI-assisted summary.

All text here is static: no live API calls.
"""

import pandas as pd
import streamlit as st

from wildcat.ui import filter_caption

st.title("About this app")
filter_caption(extra="The summary and audit below are fixed to 2024, all tiers and regions")

st.markdown(
    "**Wildcat Capital Insights** answers the managing director's request: *\"Give us one app where "
    "we can see how the firm, each advisor and each client is doing — and trust the numbers.\"* "
    "It rebuilds the Assignment 7 Power BI report (*Where did 2024 growth come from?*) and extends it "
    "with advisor and client drill-downs. Every number comes from one tested module, "
    "`wildcat/metrics.py`."
)

# ---------------------------------------------------------------------------
# Audited AI-assisted summary (Part F)
# ---------------------------------------------------------------------------
st.header("2024 summary for the managing director")
st.caption("🤖 **AI-assisted summary:** drafted with Claude from verified 2024 numbers, then edited "
           "and audited by Jacob Srivastava. Every number is traced in the audit table below.")

SUMMARY = """
Wildcat Capital ended 2024 with $12.7B in assets under management, up 19.6% from a year earlier
($10.6B). Almost all of the $2.1B increase came from Market Change: about 96%, or $2.0B. Net new
money added only $77.5M, an organic growth rate of 0.73%. Retail was the only client tier that grew
mostly from new money; in every region, new money explained just 3–4% of growth. Market Change is a
residual, so it also reflects fees, other cash effects and clients who joined or left, not market
performance alone.

The firm earned $48.7M in fees at an effective rate of 45.5 bps. AUM-weighted alpha was 1.4%, and
62% of clients beat their benchmark. Worth looking into next: how to raise net new money outside
Retail, and the 2 of 25 advisors whose fee rates sit more than 2 bps below the firm's.
"""
with st.container(border=True):
    st.markdown(SUMMARY)

st.subheader("Audit table")
AUDIT = pd.DataFrame([
    ("$12.7B Ending AUM", "ending_aum()", "test_2024_firm_kpis · README reconciliation row 1"),
    ("19.6% AUM growth", "growth_split()['aum_yoy_pct']", "test_2024_growth_split"),
    ("$10.6B a year earlier", "growth_split()['ending_aum_ly']", "test_2024_growth_split (via YoY %)"),
    ("$2.1B increase", "growth_split()['aum_change']", "test_2024_growth_split (flows + market = change)"),
    ("96%, $2.0B Market Change", "growth_split()['market_change']", "test_2024_growth_split · README reconciliation row 3"),
    ("$77.5M net new money", "net_flows()", "test_2024_firm_kpis · README reconciliation row 2"),
    ("0.73% organic growth", "growth_split()['organic_growth']", "test_2024_growth_split"),
    ("Retail the only tier mostly from new money", "growth_breakdown(…, 'client_tier')", "test_segment_uhnw_tier (Retail 51.58%)"),
    ("3–4% new money in every region", "growth_breakdown(…, 'region')", "Matches the Assignment 7 region chart (Growth Overview)"),
    ("$48.7M fees", "total_fees()", "test_2024_firm_kpis"),
    ("45.5 bps fee rate", "effective_fee_rate_bps()", "test_2024_firm_kpis"),
    ("1.4% AUM-weighted alpha", "weighted_alpha()", "test_weighted_alpha_excludes_suspect_returns"),
    ("62% beat their benchmark", "client_year_end()", "test_share_of_clients_beating_benchmark"),
    ("2 of 25 advisors > 2 bps below firm", "effective_fee_rate_bps() per advisor", "test_two_advisors_below_firm_fee_rate"),
], columns=["Number in summary", "Metric function (wildcat/metrics.py)", "Verified by"])
st.dataframe(AUDIT, hide_index=True, width="stretch", height=35 * (len(AUDIT) + 1) + 3,
             column_config={
                 "Number in summary": st.column_config.TextColumn(width="medium"),
                 "Metric function (wildcat/metrics.py)": st.column_config.TextColumn(width="medium"),
                 "Verified by": st.column_config.TextColumn(width="large"),
             })
st.caption("Tests are in `tests/test_metrics.py` (run `pytest -q`); reconciliation rows are in README.md.")

# ---------------------------------------------------------------------------
# KPI definitions
# ---------------------------------------------------------------------------
st.header("KPI definitions")
KPIS = pd.DataFrame([
    ("Ending AUM", "Balance", "Sum of client AUM in the last month of the selection. Never summed across months."),
    ("Ending AUM LY", "Balance", "Ending AUM for the year before. n/a in 2020, the first year of data."),
    ("AUM YoY %", "Rate", "(Ending AUM − Ending AUM LY) ÷ Ending AUM LY."),
    ("Clients", "Balance", "Number of clients with a snapshot in the last month of the selection."),
    ("Net Flows", "Flow", "Deposits − Withdrawals only (dividends, trades and other transactions excluded), summed."),
    ("Market Change", "Derived", "(Ending AUM − Ending AUM LY) − Net Flows. A residual: see limitations."),
    ("Organic Growth", "Rate", "Net Flows ÷ Ending AUM LY."),
    ("Total Fees", "Flow", "Sum of fee amounts."),
    ("Effective Fee Rate (bps)", "Rate", "Fees × 12 × 10,000 ÷ sum of the AUM the fees were charged on (fee basis). Recomputed from sums, never averaged."),
    ("Fee Yield (bps)", "Rate", "Fees × 12 × 10,000 ÷ sum of monthly AUM."),
    ("AUM-weighted alpha", "Rate", "Σ(AUM × active alpha YTD) ÷ Σ(AUM) at the last month, using only rows with is_return_suspect = 0."),
    ("Alpha signal", "Label", "Outperforming if alpha > +0.5%, Underperforming if < −0.5%, otherwise In line."),
    ("Gap vs firm (bps)", "Derived", "Advisor fee rate − firm fee rate under the same filters. ⚠️ flag below −2 bps."),
], columns=["KPI", "Type", "Definition"])
st.dataframe(KPIS, hide_index=True, width="stretch", height=35 * (len(KPIS) + 1) + 3,
             column_config={"Definition": st.column_config.TextColumn(width="large")})

# ---------------------------------------------------------------------------
# Data limitations
# ---------------------------------------------------------------------------
st.header("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a class dataset (the Wildcat Capital Clean CSVs). The numbers
  show how the analysis works, not a real firm's results.
- **Market Change is a residual, not market return.** It is whatever part of the AUM change net flows do
  not explain: investment performance plus fees, other cash effects, and the balances of clients who joined
  or left. Read it as "everything except new money".
- **Suspect returns.** Some monthly returns are flagged `is_return_suspect = 1` (988 snapshot rows in 2024).
  They are excluded from AUM-weighted alpha everywhere and can be excluded from the Client Explorer list
  (on by default). Their AUM is still counted, because the balance itself is not in question.
- **Month-start snapshots.** AUM is measured at the start of each month, so "Ending AUM" for a year is the
  last snapshot in that year (December 1).
- **First year.** 2020 has no prior year in the data, so YoY %, Market Change and Organic Growth show **n/a**.
- **Fee rates are annualized** from monthly fees (× 12), so a partial selection still reads as a yearly rate.
""")

# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
st.header("What each page answers")
st.markdown("""
| Page | Question | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Where did growth come from: new money or the market? | Rebuilds Page 1 |
| **Advisor Explorer** | Which advisors manage the most AUM, and whose fee rate is below the firm's? | Extends Page 2 (drill-through → per advisor) |
| **Client Explorer** | How is each client doing against their benchmark? | New |
| **About** | How is each number defined, and can I trust it? | New |

The sidebar filters (Year, Client tier, Region) apply to every page.
""")
