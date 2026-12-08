"""KPI functions for the Wildcat Capital Insights app.

Plain pandas only (no Streamlit), so pytest can check every number.
Each function takes an already-filtered table from wildcat.data and
returns a number (or a small table). They mirror the Assignment 6 measures
behind the Assignment 7 Power BI report.

Business rules:
- AUM is a balance: take the last month in the selection, never sum across months.
- Flows and fees are summed.
- Rates are recomputed from sums, never averaged.
- Net flows = Deposits - Withdrawals only.
- The first year (2020) has no prior year: prior-year values are NaN, not 0.
"""

import pandas as pd

NAN = float("nan")

# alpha_signal thresholds: +/- 0.5 percentage points of active alpha.
ALPHA_OUTPERFORM = 0.005
ALPHA_UNDERPERFORM = -0.005


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def money(x):
    """Format dollars as $12.73B / $48.7M / $512K, negatives as -$1.2M, missing as n/a."""
    if x is None or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"


def pct(x, decimals=1):
    """Format a ratio as a percent (0.196 -> 19.6%), missing as n/a."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.{decimals}%}"


def bps(x):
    """Format basis points (62.3 -> 62.3 bps), missing as n/a."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.1f} bps"


# ---------------------------------------------------------------------------
# Core KPIs (monthly table)
# ---------------------------------------------------------------------------

def last_month(df):
    """The last month in df that has AUM above 0 (NaT if none)."""
    with_aum = df[df["ending_aum"] > 0]
    return with_aum["month"].max() if not with_aum.empty else pd.NaT


def ending_aum(df):
    """Sum of AUM in the last month of df (a balance, never summed across months); NaN if no data."""
    month = last_month(df)
    if pd.isna(month):
        return NAN
    return df.loc[df["month"] == month, "ending_aum"].sum()


def ending_clients(df):
    """Number of clients in the last month of df (a balance); NaN if no data."""
    month = last_month(df)
    if pd.isna(month):
        return NAN
    return df.loc[df["month"] == month, "clients"].sum()


def total_fees(df):
    """Total fee dollars in df (a flow, summed)."""
    return df["fees"].sum()


def net_flows(df):
    """Deposits minus withdrawals in df (a flow, summed)."""
    return df["net_flows"].sum()


def effective_fee_rate_bps(df):
    """Annualized fee rate in bps = fees x 12 x 10,000 / sum of fee basis; NaN if no basis."""
    basis = df["fee_basis"].sum()
    if basis == 0:
        return NAN
    return df["fees"].sum() * 12 * 10_000 / basis


def fee_yield_bps(df):
    """Fee yield in bps = fees x 12 x 10,000 / sum of monthly AUM; NaN if no AUM."""
    aum = df["ending_aum"].sum()
    if aum == 0:
        return NAN
    return df["fees"].sum() * 12 * 10_000 / aum


def weighted_alpha(df):
    """AUM-weighted active alpha at the last month = sum(alpha_num) / sum(alpha_den); suspect returns excluded."""
    month = last_month(df)
    if pd.isna(month):
        return NAN
    last = df[df["month"] == month]
    den = last["alpha_den"].sum()
    return last["alpha_num"].sum() / den if den else NAN


def alpha_signal(alpha):
    """'Outperforming' if alpha > +0.5%, 'Underperforming' if alpha < -0.5%, else 'In line'; n/a if missing."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha > ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha < ALPHA_UNDERPERFORM:
        return "Underperforming"
    return "In line"


# ---------------------------------------------------------------------------
# Growth split (Assignment 7 page 1)
# ---------------------------------------------------------------------------

def growth_split(df, year):
    """Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change = (End - LY) - Flows, Organic Growth = Flows / LY.

    df must be filtered by tier/region but NOT by year, so the prior year
    is still there. In the first year (no prior year) the LY-based values are NaN.
    """
    current = df[df["year"] == year]
    previous = df[df["year"] == year - 1]

    end = ending_aum(current)
    end_ly = ending_aum(previous)          # NaN when there is no prior year
    flows = net_flows(current)
    has_ly = not pd.isna(end_ly) and end_ly != 0

    return {
        "ending_aum": end,
        "ending_aum_ly": end_ly,
        "aum_change": end - end_ly if has_ly else NAN,
        "aum_yoy_pct": (end - end_ly) / end_ly if has_ly else NAN,
        "net_flows": flows,
        "market_change": (end - end_ly) - flows if has_ly else NAN,
        "organic_growth": flows / end_ly if has_ly else NAN,
    }


def growth_breakdown(df, year, by):
    """growth_split for each value of `by` (e.g. "client_tier" or "region"), with each part's share of the AUM change."""
    rows = []
    for group, part in df.groupby(by):
        split = growth_split(part, year)
        rows.append({by: group, **split})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    # Shares are only meaningful when there is a non-zero AUM change to split.
    valid = out["aum_change"].notna() & (out["aum_change"] != 0)
    out["net_flows_share"] = (out["net_flows"] / out["aum_change"]).where(valid)
    out["market_share"] = (out["market_change"] / out["aum_change"]).where(valid)
    return out


# ---------------------------------------------------------------------------
# Client-level KPIs (client_snapshots table)
# ---------------------------------------------------------------------------

def client_year_end(snaps, year):
    """One row per client: Ending AUM in `year` (last month with AUM > 0), prior-year Ending AUM, YoY % and alpha.

    snaps is the client_snapshots table (filtered however the page needs).
    alpha is NaN when that month's return is flagged suspect, so it is
    left out of weighted averages.
    """
    def year_end(y):
        rows = snaps[(snaps["year"] == y) & (snaps["aum"] > 0)]
        return rows.sort_values("month").groupby("client_id").tail(1)

    cur = year_end(year)
    prev = year_end(year - 1)[["client_id", "aum"]].rename(columns={"aum": "prior_aum"})

    out = cur.merge(prev, on="client_id", how="left").rename(columns={"aum": "ending_aum"})
    out["aum_yoy"] = out["ending_aum"] / out["prior_aum"] - 1
    out["alpha"] = out["active_alpha_ytd"].where(out["is_return_suspect"] == 0)
    return out.reset_index(drop=True)


def client_totals(clients):
    """Total row for a client table, from sums: total AUM, YoY = total AUM / total prior AUM - 1, AUM-weighted alpha (suspect excluded)."""
    aum = clients["ending_aum"].sum()
    with_prior = clients[clients["prior_aum"].notna()]
    prior = with_prior["prior_aum"].sum()
    has_alpha = clients[clients["alpha"].notna()]
    alpha_den = has_alpha["ending_aum"].sum()
    return {
        "ending_aum": aum,
        "aum_yoy": with_prior["ending_aum"].sum() / prior - 1 if prior else NAN,
        "alpha": (has_alpha["alpha"] * has_alpha["ending_aum"]).sum() / alpha_den if alpha_den else NAN,
    }
