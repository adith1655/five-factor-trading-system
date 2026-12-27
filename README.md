# 5-Factor Trading Decision System (Dumroo Hackathon 2026, Problem 1)

Status: built and backtested. **The system lost money on unseen data** (-11.8%, 2025 to October 2026). See [PROPOSAL.md](PROPOSAL.md) (PDF: [reports/PROPOSAL.pdf](reports/PROPOSAL.pdf)), [reports/BACKTEST.md](reports/BACKTEST.md) and the dashboard [public/index.html](public/index.html).

## Setup
Python 3.11 or newer.

```powershell
pip install -r requirements.txt
```

Download the data (about 200 MB, see Data below):

```powershell
New-Item -ItemType Directory -Force data/nse-panel; $files = @(2021..2026 | ForEach-Object { "prices_$_.parquet" }) + "fpi_daily_nsdl.csv","fo_participant_oi.csv","insider_trades.csv","price_events.csv","corporate_actions.csv"; foreach ($f in $files) { Invoke-WebRequest "https://www.kaggle.com/api/v1/datasets/download/timontunes/nse-india-adjusted-equity-panel/$f" -OutFile "data/nse-panel/$f" }
```

The publisher may update the dataset, which would change the numbers.

## Run

```powershell
python -m pytest -q
```

```powershell
python run.py
```

This reports all three periods. `python run.py --demo 2023-06-30` prints one day's decisions with reasons.

Rebuild the dashboard from the report files (Node 20 or newer). The first command writes `web/src/data.json`, the last writes the site into `public/`, which is committed because Vercel serves it without a build step:

```powershell
python -m src.dashboard
npm --prefix web ci
npm --prefix web run build
```

Rebuild the one-page proposal (needs Microsoft Edge):

```powershell
python -m src.proposal
```

The dashboard is React with the [Astryx](https://www.npmjs.com/package/@astryxdesign/core) design system and Recharts, in `web/src/App.jsx`.

Code: `src/config.py` (every number), `src/data.py` (factors), `src/engine.py` (decisions and fills), `src/report.py` (metrics and ablations).

## Decisions
The user first chose to keep six factors and trusts momentum most, then asked for exactly five. The user accepted AI proposals for NSE daily data, a 5 to 20 day holding time, a weighted score and a 1% maximum loss per trade, and delegated the remaining choices to AI subagents.

| # | Factor | Level | File | Hypothesis |
|---|--------|-------|------|------------|
| 1 | Price momentum | stock | `prices_YYYY.parquet` | Recent winners keep rising for a while |
| 2 | Volume surge | stock | `prices_YYYY.parquet` | Unusual activity signals news or attention |
| 3 | Delivery % | stock | `prices_YYYY.parquet` | Shares taken home signal intent to hold |
| 4 | Insider buying (own factor) | stock | `insider_trades.csv` | Insiders know the business |
| 5 | Foreign positioning | market | `fpi_daily_nsdl.csv`, `fo_participant_oi.csv` | Foreign money moves the market |

Foreign positioning has two inputs (FPI cash flows and FII index futures). This regrouping of six inputs into five factors was made after the test run and changes no trade.

Full rules: [docs/DESIGN.md](docs/DESIGN.md).

| Decision (AI) | Rationale |
|---|---|
| Top 500 eligible stocks by past turnover | Liquid; uses trailing data only, source coverage unverified |
| Weights 40/20/20/20 | Momentum most; no basis to split the rest |
| FPI and FII set 0, 5 or 10 position slots | They are market-wide, so cannot rank stocks |
| Buy top 20, hold while top 50, 5 to 20 sessions | Cuts churn and costs |
| Stop 2.5x ATR, between 5% and 15% | Scales with volatility |
| Size for 1% risk, 10% cap per position | Meets loss limit, limits concentration |
| 2% monthly target, reported only | Chasing or stopping at a target distorts risk |
| 10% drawdown pauses 20 sessions; hard stop at 90% of capital | Bounds total loss |
| Indian delivery charges plus 0.15% slippage per side | Realistic costs; 0.30% stress test |
| Development to 2023, validation 2024, unseen test 2025 onwards | No parameter tuning; test rerun only to reproduce identical trades |

## Data
Source: [NSE India Adjusted Equity Panel](https://www.kaggle.com/datasets/timontunes/nse-india-adjusted-equity-panel) (CC BY-NC 4.0, non-commercial).

Files are in `data/nse-panel/`. Prices cover 1 January 2021 to 13 October 2026.

To get them again, download each file from
`https://www.kaggle.com/api/v1/datasets/download/timontunes/nse-india-adjusted-equity-panel/<file name>`:
`prices_2021.parquet` to `prices_2026.parquet`, `fpi_daily_nsdl.csv`, `fo_participant_oi.csv`, `insider_trades.csv`, `price_events.csv`, `corporate_actions.csv`.

## Data checks
- Downloaded the files above; Microsoft Defender found no threats.
- Checks passed: no duplicate date and symbol rows, no inconsistent OHLC prices, no non-positive closes.
- Not checked: prices against NSE's own records.

## Data handling
- Use insider trades from `BROADCAST_DT` (when they became public).
- Use flow and futures figures dated strictly before the decision day.
- Filter on `ELIGIBLE`; 142 of 151 daily moves above 25% are in ineligible rows.
- Choose stocks by past trading value, not today's index members.

See [AI_LOG.md](AI_LOG.md) for how AI was used.

The 42-second reel is `public/reel.mp4`; its source is `demo/reel/` (`python demo/reel/build.py`, then `npx hyperframes render` in that folder).
