"""Tests for wildcat/metrics.py against the Assignment 6 verified values.

Run from the hw08/ folder:  pytest -q
The tests call the metrics module directly (not the Streamlit app).
"""

import math

import pytest

from wildcat import metrics as m
from wildcat.data import apply_filters, build_monthly, client_snapshots, load_tables

TABLES = load_tables()
MONTHLY = build_monthly(TABLES)
Y2024 = apply_filters(MONTHLY, year=2024)


def test_monthly_table_shape():
    """The monthly table is month x client tier x advisor: 60 x 3 x 25 = 4,500 rows."""
    assert len(MONTHLY) == 4500


def test_2024_firm_kpis():
    """2024 firm-level KPIs match the Assignment 6 / ICE 13 Checkpoint 2b values."""
    assert m.ending_aum(Y2024) == pytest.approx(12_729_572_079, abs=1)
    assert m.total_fees(Y2024) == pytest.approx(48_714_006, abs=1)
    assert m.net_flows(Y2024) == pytest.approx(77_513_055, abs=1)
    assert m.effective_fee_rate_bps(Y2024) == pytest.approx(45.5, abs=0.05)


def test_2024_growth_split():
    """2024 growth split matches the Power BI report: YoY 19.6%, Market Change $2,007M, Organic Growth 0.73%."""
    g = m.growth_split(MONTHLY, 2024)
    assert g["aum_yoy_pct"] == pytest.approx(0.196, abs=0.0005)
    assert g["market_change"] == pytest.approx(2_007_087_287, abs=1)
    assert g["organic_growth"] == pytest.approx(0.00728, abs=0.00001)
    # The parts add up: Net Flows + Market Change = AUM change.
    assert g["net_flows"] + g["market_change"] == pytest.approx(g["aum_change"])


def test_segment_uhnw_tier():
    """One segment: 2024 UHNW Ending AUM, and the Retail tier grows mostly from new money (51.58%)."""
    uhnw = apply_filters(MONTHLY, year=2024, tiers=["UHNW"])
    assert m.ending_aum(uhnw) == pytest.approx(9_647_598_427, abs=1)

    by_tier = m.growth_breakdown(MONTHLY, 2024, "client_tier").set_index("client_tier")
    assert by_tier.loc["Retail", "net_flows_share"] == pytest.approx(0.5158, abs=0.0001)


def test_trap_ending_aum_is_not_sum_of_months():
    """Trap: Ending AUM is the December balance, not the sum of 12 monthly balances."""
    summed = Y2024["ending_aum"].sum()          # about $135B: the wrong answer
    assert m.ending_aum(Y2024) != pytest.approx(summed)
    assert m.ending_aum(Y2024) < summed / 10


def test_first_year_has_no_prior_year():
    """2020 is the first year: prior-year values are NaN (n/a), not zero."""
    g = m.growth_split(MONTHLY, 2020)
    assert math.isnan(g["ending_aum_ly"])
    assert math.isnan(g["market_change"])
    assert math.isnan(g["organic_growth"])
    assert m.money(g["market_change"]) == "n/a"


def test_money_formats_negative_and_missing():
    """money(): sign before the $ for negatives, n/a for missing values."""
    assert m.money(-1_234_567) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(12_729_572_079) == "$12.73B"


def test_weighted_alpha_excludes_suspect_returns():
    """Weighted alpha uses only rows with is_return_suspect = 0, so alpha_den is below total AUM."""
    snap = TABLES["fact_portfolio_snapshot"]
    assert snap["is_return_suspect"].sum() > 0           # there are suspect rows to exclude
    last = Y2024[Y2024["month"] == Y2024["month"].max()]
    assert last["alpha_den"].sum() < last["ending_aum"].sum()
    assert m.weighted_alpha(Y2024) == pytest.approx(0.0145, abs=0.0001)
    assert m.alpha_signal(m.weighted_alpha(Y2024)) == "Outperforming"


def test_share_of_clients_beating_benchmark():
    """62% of 2024 clients beat their benchmark (suspect returns excluded), as in the About summary."""
    clients = m.client_year_end(client_snapshots(TABLES), 2024)
    clean = clients[clients["is_return_suspect"] == 0]
    beat = (clean["return_ytd"] > clean["benchmark_return_ytd"]).mean()
    assert len(clean) == 2177
    assert beat == pytest.approx(0.62, abs=0.005)


def test_two_advisors_below_firm_fee_rate():
    """2 of 25 advisors charge more than 2 bps below the firm's 2024 fee rate, as in the About summary."""
    firm = m.effective_fee_rate_bps(Y2024)
    gaps = [m.effective_fee_rate_bps(g) - firm for _, g in Y2024.groupby("advisor_id")]
    assert len(gaps) == 25
    assert sum(g < -2 for g in gaps) == 2
