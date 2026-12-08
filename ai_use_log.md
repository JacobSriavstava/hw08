# AI Use Log #
---
## Prompts ##

### Prompt 1 ###
Prompt: I am creating spec.md, I am going to upload screenshots of my dashboards, can you fill in the data with the appropriate data points and then update the current .md file. I attatched screenshots of both Power BI pages, and a screenshot of the KPI card in table view as it does not display on Power BI. In addition to pulling the data, fill in the following requirments (then I pasted the requirments for this file. Not going to paste here as it is very long)
What I Used: Helped me create spec.md, covering users and questions, a table mapping each Power BI visual to its Streamlit element, the data plan, and shared vs page-only filters. 
What I Changed: Checked tat the report has the two pages, reviewed and kept claude's three design changes, sna saved the screenshot in design.

### Prompt 2 ###
Prompt: These are the files (my ICE 13 wildcat_data.py and app.py), can you split wildcat_data.py into wildcat/data.py and wildcat/metrics.py following these guidelines (pasted from part b)
What I used: I used both files
What I changed/checked: Ran a check script before accepting it. All the checks matched my power bi report exactly.

### Prompt 3 ###
Prompt: create five tests based on the following requirments: 2024 Ending AUM, Total Fees, Net Flows, Effective Fee Rate (bps) at the firm level (the ICE 13 Checkpoint 2b values)
the 2024 growth split (Market Change, Organic Growth)
one segment (a client tier or a region)
a trap test: Ending AUM is not the sum of monthly AUM
the first year has no prior year
What I used: I ran the test_metrics.py which started with 8 tests, all 8 tests passed
What I changed/checked: I ran the test myself in the environment and all 8 tests passed. Later I added 2 tests so every numeber in the About summary is backed by a test

### Prompt 4 ###
Prompt: WHO I AM: I'm a business analytics student building a Streamlit app for Wildcat
Capital, a wealth management firm. The reader is the managing director, who is
busy and not technical.

GOAL: Write a 120–150 word summary of the firm's 2024 performance for the About
page of the app. It should answer "Where did 2024 growth come from, and what
should we look at next?"

DATA (verified 2024 numbers — use only these, do not add or calculate new ones):
- Ending AUM: $12.73B, up 19.6% from $10.64B at the end of 2023
- Net flows (deposits − withdrawals): $77.5M
- Market Change: $2,007M, about 96% of the $2,085M AUM increase
- Organic growth (net flows ÷ last year's AUM): 0.73%
- Total fees: $48.7M; effective fee rate: 45.5 bps
- AUM-weighted alpha: 1.4% (Outperforming), suspect returns excluded
- Clients: 2,325
- By tier: Retail was the only tier that grew mostly from new money (51.6%)
- By region: every region grew mostly from markets; new money was only 3–4%
- Advisors: 2 of 25 charge more than 2 bps below the firm's fee rate
- 62% of clients beat their benchmark (suspect returns excluded)

BUSINESS RULES:
- Market Change is a residual: (Ending AUM − last year's AUM) − net flows. It
  includes investment performance, fees, other cash effects and clients who
  joined or left. Do not call it "market return" or "investment returns".
- Do not invent causes, forecasts or numbers that aren't listed above.
- The data is synthetic (a class dataset).

HOW TO WORK WITH ME:
- 120–150 words, plain English, one short paragraph or two.
- Lead with the main finding, end with one or two things worth looking into.
- Round numbers the way a manager would ($12.7B, 96%), but keep them accurate.
- After the summary, list each number you used and which item above it came
  from, so I can audit it.
What I used: I used most of this word for word. 
What I changed: Made a few formating changes to make it read easier. See below for the more detailed audit. 


### One Error my Checks Caught ###
For prompt 2, the first version of client_snapshots() crashed with AttributeError: 'DataFrame' object has no attribute 'dt'. The snapshot CSV already has its own numeric month column (1–12), so renaming snapshot_date to month created two columns with the same name. Running the check script caught it. The fix: select the needed columns before renaming.

---
# Claude Code Review #
## Prompt ## 
Review this whole hw08 folder. It's a multi-page Streamlit app (streamlit_app.py,app_pages/, wildcat/data.py, wildcat/metrics.py, tests/test_metrics.py) for a class assignment. Check specifically:
1. Correctness of balances vs. flows: AUM must be the last month (never summed
   across months), flows and fees summed, rates recomputed from sums, net flows
   = Deposits − Withdrawals only, 2020 returns NaN for prior-year values.
2. Caching: data loaded once with @st.cache_data; pages never re-read the CSVs.
3. Empty states: every filter combination with no data shows st.warning + st.stop, never a traceback or empty chart.
4. Deployment readiness: requirements.txt complete, relative paths, nothing that breaks on Streamlit Community Cloud.List each finding with the file, the problem, and a suggested fix. Don't changeany files yet.

## Output ## 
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

## Fix / Won't Fix
Finding #1: plotly>=5.20 too low for chart subtitles. 
- FIXED
- Changed to plotly>=5.23 in requirments.txt

Finding #2: README is empty
- FIXED
- The README was a work in progress and I had not finished it yet. 

Finding #3: Growth shares could be NaN or infinite if a group had no prior-year AUM or zero change
- FIXED
- growth_breakdown now sets shares to Nan in those cases; the chart title skips them

Finding 4: has_ly checked the whole firm, not the filtered segment
- FIXED
- Now checks the segment's own prior-year AUM so "AUM fell $nanM" can't happen.

Finding #5: st.cache_data copies the data on each return
- WON'T FIX
- The copy is a safety feature

---
## Audited Summary ##
### Prompt ###
 WHO I AM: I'm a business analytics student building a Streamlit app for Wildcat
Capital, a wealth management firm. The reader is the managing director, who is
busy and not technical.

GOAL: Write a 120–150 word summary of the firm's 2024 performance for the About
page of the app. It should answer "Where did 2024 growth come from, and what
should we look at next?"

DATA (verified 2024 numbers — use only these, do not add or calculate new ones):
- Ending AUM: $12.73B, up 19.6% from $10.64B at the end of 2023
- Net flows (deposits − withdrawals): $77.5M
- Market Change: $2,007M, about 96% of the $2,085M AUM increase
- Organic growth (net flows ÷ last year's AUM): 0.73%
- Total fees: $48.7M; effective fee rate: 45.5 bps
- AUM-weighted alpha: 1.4% (Outperforming), suspect returns excluded
- Clients: 2,325
- By tier: Retail was the only tier that grew mostly from new money (51.6%)
- By region: every region grew mostly from markets; new money was only 3–4%
- Advisors: 2 of 25 charge more than 2 bps below the firm's fee rate
- 62% of clients beat their benchmark (suspect returns excluded)

BUSINESS RULES:
- Market Change is a residual: (Ending AUM − last year's AUM) − net flows. It
  includes investment performance, fees, other cash effects and clients who
  joined or left. Do not call it "market return" or "investment returns".
- Do not invent causes, forecasts or numbers that aren't listed above.
- The data is synthetic (a class dataset).

HOW TO WORK WITH ME:
- 120–150 words, plain English, one short paragraph or two.
- Lead with the main finding, end with one or two things worth looking into.
- Round numbers the way a manager would ($12.7B, 96%), but keep them accurate.
- After the summary, list each number you used and which item above it came
  from, so I can audit it.

### Output ###
Wildcat Capital ended 2024 with $12.7B in assets under management, up 19.6% from $10.6B a year earlier. Almost all of that $2.1B increase came from Market Change: about 96%, or $2.0B. Net new money added only $77.5M, an organic growth rate of 0.73%. Retail was the only client tier that grew mostly from new money; in every region, new money explained just 3–4% of growth. Market Change is a residual, so it also reflects fees, other cash effects and clients who joined or left, not market performance alone.

The firm earned $48.7M in fees at an effective rate of 45.5 bps. AUM-weighted alpha was 1.4%, and 62% of clients beat their benchmark. Worth looking into next: how to raise net new money outside Retail, and the 2 of 25 advisors whose fee rates sit more than 2 bps below the firm's.

### My edits ###
"up 19.6% from $10.6B a year earlier" → "up 19.6% from a year earlier ($10.6B)", so the growth rate reads first.
"Almost all of that $2.1B increase" → "Almost all of the $2.1B increase".
Checked every number against the list and the tests. Kept "not market performance alone", which follows the business rule (Market Change is never called a market return).
Noted that "how to raise net new money outside Retail" is a suggestion, not a finding from the data. That's fine for "worth looking into".

### Final ###
Wildcat Capital ended 2024 with $12.7B in assets under management, up 19.6% from a year earlier ($10.6B). Almost all of the $2.1B increase came from Market Change: about 96%, or $2.0B. Net new money added only $77.5M, an organic growth rate of 0.73%. Retail was the only client tier that grew mostly from new money; in every region, new money explained just 3–4% of growth. Market Change is a residual, so it also reflects fees, other cash effects and clients who joined or left, not market performance alone.

The firm earned $48.7M in fees at an effective rate of 45.5 bps. AUM-weighted alpha was 1.4%, and 62% of clients beat their benchmark. Worth looking into next: how to raise net new money outside Retail, and the 2 of 25 advisors whose fee rates sit more than 2 bps below the firm's.

### Audit table (also on the About page)###
 
| Number in summary | Metric function (`wildcat/metrics.py`) | Verified by |
|---|---|---|
| $12.7B Ending AUM | `ending_aum()` | `test_2024_firm_kpis` · README reconciliation row 1 |
| 19.6% AUM growth | `growth_split()['aum_yoy_pct']` | `test_2024_growth_split` |
| $10.6B a year earlier | `growth_split()['ending_aum_ly']` | `test_2024_growth_split` (via YoY %) |
| $2.1B increase | `growth_split()['aum_change']` | `test_2024_growth_split` (flows + market = change) |
| 96%, $2.0B Market Change | `growth_split()['market_change']` | `test_2024_growth_split` · README reconciliation row 3 |
| $77.5M net new money | `net_flows()` | `test_2024_firm_kpis` · README reconciliation row 2 |
| 0.73% organic growth | `growth_split()['organic_growth']` | `test_2024_growth_split` |
| Retail the only tier mostly from new money | `growth_breakdown(…, 'client_tier')` | `test_segment_uhnw_tier` (Retail 51.58%) |
| 3–4% new money in every region | `growth_breakdown(…, 'region')` | Matches the Assignment 7 region chart |
| $48.7M fees | `total_fees()` | `test_2024_firm_kpis` |
| 45.5 bps fee rate | `effective_fee_rate_bps()` | `test_2024_firm_kpis` |
| 1.4% AUM-weighted alpha | `weighted_alpha()` | `test_weighted_alpha_excludes_suspect_returns` |
| 62% beat their benchmark | `client_year_end()` | `test_share_of_clients_beating_benchmark` |
| 2 of 25 advisors > 2 bps below firm | `effective_fee_rate_bps()` per advisor | `test_two_advisors_below_firm_fee_rate` |