# HW08 Code Review: Wildcat Capital Insights

Reviewed: `streamlit_app.py`, `app_pages/`, `wildcat/data.py`, `wildcat/metrics.py`, `wildcat/ui.py`, `tests/test_metrics.py`, `requirements.txt`, `.streamlit/config.toml`.

## Summary

All four areas pass. There are two real fixes (both small) and a few guards worth adding for data the app doesn't currently have.

**What was checked**

- `pytest -q`: all 10 tests pass.
- Every year × tier × region combination was run through `growth_split` and `growth_breakdown`. None produced a NaN or infinite share once a prior year existed.
- Every page was run headlessly with Streamlit's test runner (`AppTest`) using: default filters, 2020, no tiers, no regions, a narrow UHNW/West/2021 slice, and the Client Explorer's own filters set to empty. There were no tracebacks. Every empty case showed `st.warning` and stopped before drawing a chart.

## 1. Balances vs. flows: correct

- **AUM:** `ending_aum`, `ending_clients` and `weighted_alpha` all take `last_month()` and never sum across months. A test also catches summing by mistake (`test_trap_ending_aum_is_not_sum_of_months`).
- **Fees and rates:** Fees and flows are summed. The fee rate and fee yield are recomputed from summed numerators and denominators. `client_totals` builds YoY and alpha from sums too.
- **Net flows:** Only `Deposit` and `Withdrawal` count. The raw data stores both as positive amounts, so the sign flip in `wildcat/data.py` (line 92) is correct. Fee and snapshot dates are all the 1st of the month, so the monthly joins line up.
- **2020:** `growth_split` returns NaN for the prior-year values. `money` and `pct` show them as "n/a", and `test_first_year_has_no_prior_year` covers it.

## 2. Caching: correct

The data loads once in `get_data()` with `@st.cache_data` (`streamlit_app.py`, line 18). Pages only read it from `st.session_state`. No page calls `pd.read_csv` or `load_tables`.

## 3. Empty states: correct for every filter you can currently pick

Empty tier or region selections, and empty Client Explorer filters (no risk profile, $0–$0 AUM range), all show `st.warning` and call `st.stop()`.

## 4. Deployment readiness: ready, apart from Finding 1

- The repo root is `hw08/`, so Community Cloud finds `.streamlit/config.toml` and `requirements.txt`.
- The data path is built from `__file__`, and the `st.Page` paths are relative to the main script, so neither depends on where the app is launched from.
- `.venv/` is gitignored. The largest CSV is 16 MB, well under GitHub's 100 MB limit.
- `pytest` isn't in `requirements.txt`. That's fine, because Cloud doesn't run the tests.

## Findings

| # | File | Problem | Suggested fix |
|---|---|---|---|
| 1 | `requirements.txt` | `plotly>=5.20` is too low. Two charts use a chart subtitle (`title.subtitle`, in `app_pages/advisor_explorer.py` line 183 and `app_pages/client_explorer.py` line 138), which Plotly added in 5.23. Cloud installs the newest version, so it works today, but with 5.20–5.22 those charts would crash. | Change it to `plotly>=5.23`. |
| 2 | `app_pages/about.py` (lines 47–52) | The audit table cites "README reconciliation row 1/2/3", but `README.md` only contains `# hw08`. A grader following that trail finds nothing. | Add a short reconciliation table to the README (2024 Ending AUM, Net Flows, Market Change: app value vs. the Assignment 6 value), or reword those cells to cite only the tests. |
| 3 | `app_pages/growth_overview.py` (lines 51–53), `wildcat/metrics.py` (lines 183–184) | This can't happen with the current data. If one group had no prior-year AUM, `net_flows_share` would be NaN and `round(NaN * 100)` would throw a `ValueError`. If a group's AUM change were exactly 0, the share would be infinite. | In `growth_breakdown`, set the shares to NaN when `aum_change` is NaN or 0. In `mix_title`, call `.dropna()` before taking the min and max. |
| 4 | `app_pages/growth_overview.py` (line 15) | `has_ly` checks whether the whole firm has a prior year, not the filtered segment. If a segment had no prior-year data, the page would draw a waterfall from NaN values, and `waterfall_title` would read "AUM fell $nanM". | Use `has_ly = not pd.isna(split["ending_aum_ly"])` instead. |
| 5 | `streamlit_app.py` (lines 18–28) | Minor speed issue. `st.cache_data` hands back a fresh copy on every rerun, so each widget click copies the ~130k-row client table. | Optional: since the data is never changed after loading, `st.cache_resource` would skip the copy. Otherwise it's fine as is. |

## Priority

1. **Fix before submitting:** Findings 1 and 2.
2. **Worth adding as guards:** Findings 3 and 4. They only matter if the data changes.
3. **Optional:** Finding 5.
