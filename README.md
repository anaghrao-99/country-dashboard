# India Macro Monitor

**Question:** Is India sustaining growth while preserving price stability and external-sector resilience?

A Streamlit dashboard with a country headline, a three-way category switch, 2–3 sparkline KPI cards per category, and a long-run comparative historical trends chart. Exactly **eight** indicators, all annual, sourced from **World Bank World Development Indicators (WDI)** (an international organization providing primary official statistical series).

### Indicators (2000 onward)

| Category | Indicator (WDI code) | Units | Frequency | Transformation |
|---|---|---|---|---|
| Growth | Real GDP growth `NY.GDP.MKTP.KD.ZG` | % YoY | Annual | Source-reported real YoY growth |
| Growth | Industrial activity `NV.IND.TOTL.KD.ZG` | % YoY | Annual | Source-reported real YoY growth |
| Growth | Manufacturing output `NV.IND.MANF.KD.ZG` | % YoY | Annual | Source-reported real YoY growth |
| Inflation & Rates | CPI inflation `FP.CPI.TOTL.ZG` | % YoY | Annual | Source-reported CPI YoY change |
| Inflation & Rates | Lending interest rate `FR.INR.LEND` | % p.a. | Annual | YoY comparison in percentage points, not annual percent growth |
| External Sector | USD/INR `PA.NUS.FCRF` | INR per USD | Annual | Yearly average; annual percentage change calculated |
| External Sector | FX reserves `FI.RES.TOTL.CD` | USD billion | Annual | Divide USD by 1e9; YoY change calculated |
| External Sector | Current account `BN.CAB.XOKA.GD.ZS` | % of GDP | Annual | YoY differences in percentage points |

**Currency convention:** INR per one USD; a rising INR/USD quote indicates depreciation of the rupee. Do not confuse this with USD/INR expressed as USD per INR. This dashboard uses the World Bank's *annual average* official exchange rate.

### How to run

```bash
pip install -r requirements.txt
python refresh.py
python -m unittest discover -s tests -v
streamlit run app.py
```

A one-time `refresh.py` run retrieves data and generates `data/snapshot.json` and a successful refresh log. The app can also fetch on demand. No source values or observations are invented in the repository.

### Deploy and schedule

1. Create a new GitHub repository and upload **all project files**, including `.github/workflows/daily-refresh.yml`.
2. In GitHub **Settings → Actions → General**, enable actions and allow workflows to write repository contents (or adjust branch protection for the bot).
3. Open **Actions → Refresh official India indicators → Run workflow**. Inspect the green successful run, including the individual source reconciliation step, and save a screenshot.
4. In Streamlit Community Cloud, deploy `app.py` from the repository. The scheduled workflow runs daily at 04:20 UTC and commits successful source snapshots and the `data/refresh_log.jsonl` audit file.
5. When the Streamlit process first loads, it attempts live fetch and caches for 24h. Press **Refresh data** to force another fetch. The last *successful retrieval* timestamp and the *latest observation year for each indicator* are separately shown.

**Failures and caveats:** WDI indicators update at different publication dates and may lag the current year. A failed fetch never overwrites a successfully saved snapshot. In normal deployment the saved snapshot is tracked in Git; in-app refreshes are transient in Streamlit's filesystem until the next scheduled commit. The World Bank may revise earlier observations. `refresh.py --verify-only` rechecks the saved last observation for every series against the API. The source reconciliation compares to the response from which each series was parsed; for truly independent validation you should also check one figure per indicator on its linked official WDI webpage and attach a screenshot or source extract.

### Historical comparisons

The long-run section can display each indicator's original units (one at a time), or multiple series standardized to z-scores over the selected sample period. **A z-score is not YoY growth or a rebased index.** Hover shows original source units. Frequency and transformations are clearly labeled in the catalog and tooltips.

### Submission checklist

- [ ] Public GitHub URL, deployed Streamlit URL
- [ ] Screenshot of 3 category switches and the historical chart
- [ ] Latest observation year, unit, frequency and source for each series
- [ ] Green screenshot/log from a successful GitHub Actions refresh
- [ ] Verify one observation from **each** of the eight series against its linked original WDI page
- [ ] Screenshot of displayed last successful retrieval UTC distinct from per-series observation year

