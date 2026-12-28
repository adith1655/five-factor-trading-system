# PENTALGO

**Five factors. One decision. Every reason on record.**

Dumroo Hackathon 2026, Problem 1. A long-only NSE stock system that weighs five factors, decides buy, sell, hold or stay out with a logged reason, and is backtested with costs.

**It lost 11.8% on unseen data** (2025 to 13 October 2026). This page says so first because the testing is the point. Historical simulation only, no real money, not investment advice.

**[Open the live site](https://five-factor-trading-system.vercel.app)** · [Demo video](docs/demo.mp4) · [One-page proposal](reports/PROPOSAL.pdf) · [Backtest report](reports/BACKTEST.md) · [Design rules](docs/DESIGN.md) · [AI log](AI_LOG.md)

<img src="docs/screenshots/landing.png" alt="PENTALGO landing page: the unseen test result and the value chart" width="100%">

<img src="docs/screenshots/landing-dark.png" alt="The landing page in dark mode" width="100%">

## Watch the demo

1 minute 44 seconds. Click the picture to open the video. It was recorded before the project was named PENTALGO and redesigned, so the screens differ from the live site.

<a href="docs/demo.mp4"><img src="docs/screenshots/video.png" alt="Play the demo video" width="100%"></a>

## The report

<img src="docs/screenshots/overview.png" alt="Overview: the unseen test result, comparisons and risk figures" width="100%">

## Results

| Period | System | NIFTYBEES | Equal weight | Worst drawdown | Win rate | Months at 2% |
|---|---|---|---|---|---|---|
| Unseen test, 2025 to 2026 | **-11.8%** | -2.4% | +5.4% | 12.3% | 34.4% | 0 of 22 |
| Validation, 2024 | -7.1% | +10.0% | +24.2% | 14.7% | 45.5% | 2 of 12 |
| Development, 2021 to 2023 | +56.9% | +40.1% | +67.4% | 10.9% | 48.5% | 11 of 29 |

No factor passed robustly, and in the unseen test the real score beat 9 of 20 random-score runs.

## How it decides

```mermaid
flowchart LR
  A[Daily NSE data] --> B[Score the top 500 stocks<br/>momentum 40, volume 20,<br/>delivery 20, insider 20]
  F[Foreign positioning] --> C[0, 5 or 10 open positions]
  B --> D{Top 20 and rising trend?}
  C --> D
  D -->|yes, slot free| E[BUY at the next open]
  D -->|no| G[STAY OUT, reason logged]
  E --> H[HOLD 5 to 20 sessions]
  H --> I[SELL: stop, rank or time]
```

Risk: size for a 1% loss per trade, a stop of 2.5 times ATR, a 10% drawdown pause and a hard stop at 90% of the starting money. Gaps can break the 1% limit, and did.

## More of the dashboard

<img src="docs/screenshots/replay.png" alt="Replay of the unseen test day by day with each buy and sell" width="100%">

<img src="docs/screenshots/factor-bars.png" alt="What each factor added to the return, with loss limits on and off" width="100%">

<img src="docs/screenshots/decisions.png" alt="Decisions: buy, sell, hold and stay-out calls with factor scores and reasons" width="100%">

| Performance | Factors |
|---|---|
| <img src="docs/screenshots/performance.png" alt="Returns, statistics and period switch" width="100%"> | <img src="docs/screenshots/factors.png" alt="Five factor cards with verdicts" width="100%"> |
| **Trades with their reasons** | **Remove one factor, and skill or luck** |
| <img src="docs/screenshots/trades.png" alt="Decisions for one day with reasons" width="100%"> | <img src="docs/screenshots/evidence.png" alt="Ablation table and random-score runs" width="100%"> |
| **Targets and limits** | **Search with Ctrl+K** |
| <img src="docs/screenshots/targets.png" alt="Results against targets and limits" width="100%"> | <img src="docs/screenshots/search.png" alt="Search palette finding the insider factor" width="100%"> |
| **Dark mode** | **Rules and caveats** |
| <img src="docs/screenshots/overview-dark.png" alt="Overview in dark mode" width="100%"> | <img src="docs/screenshots/rules.png" alt="Rules the system follows" width="100%"> |

<p align="center"><img src="docs/screenshots/phone.png" alt="Overview on a phone" width="260">&nbsp;&nbsp;&nbsp;<img src="docs/screenshots/phone-dark.png" alt="Factors on a phone in dark mode" width="260"></p>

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

The dashboard is React with the [Astryx](https://www.npmjs.com/package/@astryxdesign/core) design system and Recharts, in `web/src/`.

Code: `src/config.py` (every number), `src/data.py` (factors), `src/engine.py` (decisions and fills), `src/report.py` (metrics and ablations).

## Factors and decisions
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

See [AI_LOG.md](AI_LOG.md) for how AI was used.
