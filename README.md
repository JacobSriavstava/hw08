# Wildcat Capital Insights

Live app:** https://wildcat-capital-insight.streamlit.app/


MIS3060 Business Intelligence with AI, Assignment 8 · Jacob Srivastava

> *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."*
> (Wildcat Capital managing director)

This app rebuilds my **Assignment 7 Power BI report** (*Where did 2024 growth come from?*) as a multi-page Streamlit app on the Wildcat Capital Clean data. It extends the report with advisor and client drill-downs. All KPI logic sits in one tested Python module (`wildcat/metrics.py`), and every number reconciles to my Assignment 6 values and the Power BI report.

---

## Pages

| Page | Question it answers | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Where did 2024 AUM growth come from: new money (net flows) or the market? KPI cards, a flows-vs-market waterfall, the growth split by client tier and by region, and an AUM trend. | **Replaces Page 1** (growth analysis). Adds Net Flows, Market Change and Organic Growth cards and an AUM trend. |
| **Advisor Explorer** | Which advisors manage the most AUM, and whose fee rate is below the firm's? A scorecard for all 25 advisors (gap vs. firm + flag), then a drill-down into one advisor: KPIs, AUM trend and top 10 clients. | **Extends Page 2** (segment drill-through). The top-10-clients table and AUM trend now show one advisor instead of one tier. |
| **Client Explorer** | How is each client doing against their benchmark? Filters (risk profile, AUM range, exclude suspect returns), a client list with CSV download, and one client's return vs. benchmark. | **New.** The risk-profile slicer from Page 1 moved here, because it is a client attribute. |
| **About** | How is each number defined, and can I trust it? KPI definitions, data limitations, and the AI-assisted, audited 2024 summary. | **New** |

**Shared sidebar filters** (Year, Client tier, Region) apply to every page and persist when switching pages (`st.session_state`, `key=`). Every page shows a caption with the active filters. A filter combination with no data shows a warning instead of an error.

The full design, including every Power BI visual mapped to its Streamlit element, is in [`spec.md`](spec.md). The Power BI screenshots are in [`design/`](design/).

---

## Project structure

```
hw08/
├── streamlit_app.py        # entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              # growth_overview.py, advisor_explorer.py, client_explorer.py, about.py
├── wildcat/
│   ├── data.py             # load_tables(), build_monthly(), client_snapshots(), apply_filters()
│   ├── metrics.py          # KPI functions: no Streamlit code
│   └── ui.py               # shared page helpers (filters, caption, empty states, colors)
├── tests/test_metrics.py   # 10 pytest tests against the Assignment 6 values
├── conftest.py             # empty: lets pytest import wildcat/
├── data/wildcat/*.csv      # the six Wildcat Capital Clean CSVs
├── design/                 # Assignment 7 screenshots + Power BI vs. Streamlit side-by-side
├── screenshots/            # one screenshot per app page (2024 defaults)
├── .streamlit/config.toml  # theme
├── requirements.txt
├── spec.md
└── claude/ai_use_log.md
```

---

## Run locally and test

From the `hw08/` folder:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest

pytest -q                          # run the tests
streamlit run streamlit_app.py     # run the app at http://localhost:8501
```

### Test output

```
$ pytest -q
..........                                                               [100%]
10 passed in 1.14s
```

| Test | What it checks |
|---|---|
| `test_monthly_table_shape` | Monthly table is month × tier × advisor = 4,500 rows |
| `test_2024_firm_kpis` | Ending AUM, Total Fees, Net Flows, Effective Fee Rate (ICE 13 Checkpoint 2b values) |
| `test_2024_growth_split` | AUM YoY %, Market Change, Organic Growth, and flows + market = AUM change |
| `test_segment_uhnw_tier` | UHNW Ending AUM; Retail grows 51.58% from new money |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** Ending AUM is the December balance, not the sum of 12 months (~$135B) |
| `test_first_year_has_no_prior_year` | 2020 prior-year values are NaN and display as "n/a", not 0 |
| `test_money_formats_negative_and_missing` | `money()` shows `-$1.2M` and `n/a` |
| `test_weighted_alpha_excludes_suspect_returns` | Alpha uses only non-suspect rows; 2024 alpha = 1.45% |
| `test_share_of_clients_beating_benchmark` | 62% of clients beat their benchmark (About summary) |
| `test_two_advisors_below_firm_fee_rate` | 2 of 25 advisors are more than 2 bps below the firm rate (About summary) |

---

## Reconciliation: app vs. Assignment 6 vs. Power BI

2024, all client tiers, all regions (the app's default filters).

| Row | Number | Streamlit app | Assignment 6 (verified) | Power BI (Assignment 7) | Match |
|---|---|---|---|---|---|
| 1 | Ending AUM | $12.73B | $12,729,572,079 | $12,729,572,079 | ✅ |
| 2 | Net Flows | $77.5M | $77,513,055 | $78M | ✅ |
| 3 | Market Change | $2.01B | $2,007,087,287 | $2,007M | ✅ |
| — | AUM YoY % | +19.6% | 19.6% | 19.6% | ✅ |
| — | Effective Fee Rate | 45.5 bps | 45.5 bps | — | ✅ |
| — | Retail share of growth from new money | 51.6% | 51.58% | 51.58% | ✅ |
| — | UHNW top 10 clients, Ending AUM | $784.0M | $784,005,019 | $784,005,019 | ✅ |

Power BI rounds Net Flows and Market Change to the nearest $1M in the waterfall labels. The app shows the same values in $B/$M format.

Screenshots of every page with these filters are in [`screenshots/`](screenshots/). A side-by-side of Power BI Page 1 and the Growth Overview is in [`design/side_by_side_growth.png`](design/side_by_side_growth.png).

---

## Claude Code review

I ran a Claude Code review of the whole `hw08/` folder, checking balances vs. flows, caching, empty states and deployment readiness. It confirmed that all four areas were correct and reported five findings:

| # | File | Finding | Decision |
|---|---|---|---|
| 1 | `requirements.txt` | `plotly>=5.20` was too low. Two charts use chart subtitles (`title.subtitle`), which Plotly added in 5.23. | **Fixed:** changed to `plotly>=5.23` |
| 2 | `app_pages/about.py` | The audit table cited "README reconciliation rows", but the README was still empty. | **Fixed:** added the reconciliation table above (rows 1–3) |
| 3 | `wildcat/metrics.py`, `app_pages/growth_overview.py` | If a group had no prior-year AUM or a zero AUM change, the growth shares would be NaN or infinite and the chart title would crash. This can't happen with the current data. | **Fixed:** `growth_breakdown` sets shares to NaN in those cases; the title skips missing shares |
| 4 | `app_pages/growth_overview.py` | `has_ly` checked whether the whole firm had a prior year, not the filtered segment, so a segment without one could show "AUM fell $nanM". | **Fixed:** now checks the segment's own prior-year AUM |
| 5 | `streamlit_app.py` | `st.cache_data` returns a copy of the data on every rerun; `st.cache_resource` would skip the copy. | **Won't fix:** the copy protects the cached data if a page ever modifies a table by mistake, and the app is already responsive |

After the fixes, all 10 tests pass and every page runs without errors for 2020, 2022 and 2024.

---

## Known limitations

- **Synthetic data.** Wildcat Capital is a class dataset, so the results show the method, not a real firm.
- **Market Change is a residual, not market return.** It is everything net flows don't explain: investment performance plus fees, other cash effects, and clients who joined or left.
- **Suspect returns.** Rows flagged `is_return_suspect = 1` (988 in 2024) are excluded from AUM-weighted alpha and, by default, from the Client Explorer list. Their AUM still counts.
- **Month-start snapshots.** A year's Ending AUM is its last snapshot (December 1), not December 31.
- **2020 has no prior year,** so YoY %, Market Change and Organic Growth show "n/a".
- **No drill-through.** Streamlit has no Power BI-style drill-through. The sidebar tier filter plus the advisor and client selectboxes do the same job.
- **Community Cloud sleeps** after inactivity. The first visit can take about 30 seconds while the app wakes up.

---

## AI use

I built this app with Claude (drafting code, the spec and the About summary) and reviewed it with Claude Code. Every number was checked by tests and against my Power BI report. The prompts, what I kept and changed, and the errors Claude made that my checks caught are logged in [`claude/ai_use_log.md`](claude/ai_use_log.md).
