"""Data layer for the Wildcat Capital Insights app.

Loads the Wildcat Capital Clean CSVs and builds the two tables the pages use:
- build_monthly():    month x client_tier x advisor_id (4,500 rows)
- client_snapshots(): one row per client per month, with names and attributes

No Streamlit code here: the app caches these with @st.cache_data in
streamlit_app.py, and the tests import this file directly.
"""

from pathlib import Path

import pandas as pd

# This file sits in hw08/wildcat/, so go up one folder to hw08/ first.
# (The ICE 13 path, parent / "data" / "wildcat", would point to
#  hw08/wildcat/data/wildcat and fail with FileNotFoundError.)
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files the app uses, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_client": ["client_since"],
    "dim_advisor": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSV files into a dict keyed by file name (e.g. tables["fact_fees"])."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_cols)

    # Display names, e.g. "Danielle Johnson" and "Amber Sanchez (#1001)".
    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    clients = tables["dim_client"]
    clients["client"] = (
        clients["first_name"] + " " + clients["last_name"]
        + " (#" + clients["client_id"].astype(str) + ")"
    )
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id with AUM, clients, fees, flows and alpha parts.

    Columns: month, year, client_tier, advisor_id, advisor, region,
    ending_aum, clients, fees, fee_basis, net_flows, alpha_num, alpha_den.

    Business rules:
    - AUM is a balance: summed across clients within one month here,
      never across months (the metrics take the last month).
    - net_flows counts Deposits - Withdrawals only.
    - alpha_num = sum(aum x active_alpha_ytd) and alpha_den = sum(aum),
      both over rows with is_return_suspect = 0 only.
    """
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots -> ending AUM and number of clients per group.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
    )

    # a2. Alpha parts, from snapshots whose returns are NOT suspect.
    ok = snap[snap["is_return_suspect"] == 0].copy()
    ok["alpha_x_aum"] = ok["aum"] * ok["active_alpha_ytd"]
    alpha_monthly = ok.groupby(KEYS, as_index=False).agg(
        alpha_num=("alpha_x_aum", "sum"),
        alpha_den=("aum", "sum"),
    )

    # b. Fees -> total fees and the AUM they were charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions -> net flows (deposits minus withdrawals only).
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(client_tier, on="client_id", how="left")
    # First day of the month, same date type as snapshot_date and fee_date.
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(
        net_flows=("signed_amount", "sum"),
    )

    # d. Combine; keep every row that appears in any of them.
    monthly = (
        snap_monthly
        .merge(alpha_monthly, on=KEYS, how="outer")
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows",
                   "alpha_num", "alpha_den"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows",
        "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client per month: AUM, returns vs. benchmark, and client/advisor/benchmark names.

    Columns: month, year, client_id, client, client_tier, risk_profile,
    advisor_id, advisor, region, benchmark, aum, return_ytd,
    benchmark_return_ytd, active_alpha_ytd, is_return_suspect.
    """
    # Pick columns first: the CSV already has its own numeric "month" column (1-12),
    # which would clash with renaming snapshot_date to "month".
    snap = tables["fact_portfolio_snapshot"][
        ["snapshot_date", "client_id", "advisor_id", "benchmark_id", "aum", "return_ytd",
         "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    ].rename(columns={"snapshot_date": "month"})

    clients = tables["dim_client"][["client_id", "client", "client_tier", "risk_profile"]]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})

    out = (
        snap.merge(clients, on="client_id", how="left")
        .merge(advisors, on="advisor_id", how="left")
        .merge(benchmarks, on="benchmark_id", how="left")
    )
    out["year"] = out["month"].dt.year
    columns = [
        "month", "year", "client_id", "client", "client_tier", "risk_profile",
        "advisor_id", "advisor", "region", "benchmark", "aum", "return_ytd",
        "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]
    return out[columns].sort_values(["client_id", "month"]).reset_index(drop=True)


def apply_filters(df, year=None, tiers=None, regions=None):
    """Filter a table by year, client tier and region (None = no filter on that field)."""
    if year is not None:
        df = df[df["year"] == year]
    if tiers is not None:
        df = df[df["client_tier"].isin(tiers)]
    if regions is not None:
        df = df[df["region"].isin(regions)]
    return df
