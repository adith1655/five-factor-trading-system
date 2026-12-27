# Design: rules for the trading system

Written by the AI decision-maker agent before any strategy return was computed. Section 1 separates what the user decided from AI proposals the user accepted. Everything else is an AI decision and can be overridden. All numbers are defaults that have not been optimised.

## 1. Fixed choices

- **User's own decisions:** keep six factors (later changed to exactly five); momentum is the most trusted factor.
- **AI proposals the user accepted:** NSE stocks on daily data, the factor list, holding 5 to 20 days, weighted score, maximum loss of 1% of capital per trade.

### Why each factor

| Factor | Idea | Why it could matter over 5 to 20 days | Tested by |
|---|---|---|---|
| Momentum | Rising stocks tend to keep rising | Well documented trend effect; the latest 5 days are skipped to avoid short-term reversal | run 2 |
| Volume surge | Unusual activity means new information or attention | Attention can carry a move for several days | run 3 |
| Delivery % | More shares are taken home, not day-traded | Suggests buyers intend to hold | run 4 |
| Insider buying/selling | Insiders know the business | SEBI disclosures are public and slow to be priced | run 5 |
| FPI flows | Foreign funds move the Indian market | Flows tend to persist for days | run 9 |
| FII index futures | Foreign funds' bet on the index | A rising long share signals improving appetite | run 8 |

**Five factors.** Momentum, volume surge, delivery %, insider buying (the bonus factor) and foreign positioning. Foreign positioning has two inputs, FPI flows and FII index futures; together they set 0, 5 or 10 slots. This regrouping was made after the test run, at the user's request for five factors. It changes no trade. Rows for FPI flows and FII futures below are the two inputs of factor five.

**Hard stop.** The stop at 90% of starting capital is an AI addition on top of the 10% drawdown pause. While the running peak equals starting capital both trigger together and the hard stop wins, so no pause happens. It ended the test run on 2025-04-07.

## 2. Data handling

- Load `prices_2021..2026.parquet`, sort by `SYMBOL, DATE`.
- Every rolling feature is computed within `(SYMBOL, SEGMENT)`. A new segment marks an unpriceable price break (`EVENT_MASK`), so nothing may span it.
- A "session" is a date present in the price data. A decision made at the close of session `t` may use prices up to `t`, and external data (insider, FPI, FII) dated **strictly before `t`**.
- Orders decided at `t` fill at the open of the next session.
- Trading uses `*_ADJ` prices. Quantities are fractional adjusted units. Dividends are ignored.
- Starting capital: ₹10,00,000. Idle cash earns nothing.

## 3. Universe

On each date `t`: `ELIGIBLE` is true, `SERIES == "EQ"`, then the 500 largest by `TURNOVER_MED60` (all of them if fewer). The stock also needs every stock feature below, and `SESS[t] - SESS[t-126] <= 140` (no long suspension inside the window).

`ELIGIBLE` is the dataset's trailing-only flag (turnover, price, trading frequency, at least 252 sessions of history, no recent masked break, has filed quarterly results). It was not independently verified.

- **BE series:** never bought. A held stock that moves to BE is sold at the next open.

## 4. Stock factors and score

`C` = `CLOSE_ADJ`, `t-k` = k rows earlier in the same segment.

| Factor | Formula | Score (0 to 1) |
|---|---|---|
| Momentum | `C[t-5] / C[t-126] - 1` | percentile rank in the day's universe |
| Volume surge | `mean(QTY_ADJ, last 5) / median(QTY_ADJ, the 60 rows before those 5)` | percentile rank |
| Delivery | `mean(DELIV_PER, last 5) - mean(DELIV_PER, the 60 rows before those 5)`; skip nulls, need at least 3 and 30 values | percentile rank |
| Insider | sign of net insider value (below) | net > 0 → 1.0; net = 0 or no filings → 0.5; net < 0 → 0.0 |

```
score = 0.40*momentum + 0.20*volume + 0.20*delivery + 0.20*insider
```

**Insider filter** (`insider_trades.csv`):
- `CLASS == "MARKET"` (drops pledges, ESOPs, gifts, off-market transfers).
- `PERSON_GROUP` in `PROMOTER, DIRECTOR, KMP, RELATIVE`. `EMPLOYEE` and `OTHER` are dropped.
- Drop `VALUE_FLAG == "unverified"`, blank `VALUE_CLEAN`, and rows where `TXN_TYPE` contradicts `SIDE` (`Buy` with -1, `Sell` with +1).
- Drop duplicates on `SYMBOL, ACQUIRER, TXN_FROM, TXN_TO, QUANTITY, SIDE`, keeping the earliest `BROADCAST_DT`.
- `net = sum(SIDE * VALUE_CLEAN)` over `t - 90 calendar days <= BROADCAST_DT < date(t)`.

## 5. Market switch (factor 5: foreign positioning)

- **FPI flag:** rows with `ASSET == "Equity"` and `ROUTE == "Stock Exchange"`. On if the sum of `NET_INR_CR` over the last 10 available rows dated before `t` is > 0.
- **FII futures flag:** rows with `CLIENT_TYPE == "FII"`. `ratio = FUTURE_INDEX_LONG / (FUTURE_INDEX_LONG + FUTURE_INDEX_SHORT)`. On if the latest ratio before `t` is above the mean of the last 20 such ratios.

```
max_positions = 5 * (FPI flag + FII flag)     # 0, 5 or 10
```

The flags limit new buys only. Turning off never forces a sale. A relative test is used for FII because the long ratio's level drifts a lot (yearly mean 0.64 in 2021, 0.40 in 2023), so a fixed level such as 50% would stay off for long stretches.

## 6. Decisions: buy, hold, sell, stay out

At each close, for held stocks first, then candidates.

**SELL** (fill next open), first rule that applies:
1. Series is now BE.
2. Held 20 sessions (counting the entry session as 1).
3. Held at least 5 sessions and the stock is outside the top 50 by score, or outside the universe.

Otherwise **HOLD**.

**BUY** (fill next open) if all are true:
- score rank is in the top 20 of the universe,
- momentum > 0,
- not already held, and not stopped out in the last 5 sessions,
- a slot is free: `held + pending buys < max_positions` (positions being sold at the same open count as free).

Fill free slots in score order (ties: higher momentum, then symbol).

**STAY OUT** for everything else. Record the reason for every top-20 stock not bought: `market_off`, `momentum_negative`, `no_slot`, `cooldown`, `limit_pause`. Stocks outside the top 20 are not logged. Every held stock is logged each day as `HOLD` or `SELL`.

"Sell" only closes a long position. There is no short selling: overnight shorting of cash equities is not practical for this system.

Each trade logs a reason string with the four factor scores, the total, the rank and both market flags, plus the exit reason.

## 7. Stops, sizing, limits

**Stop** (fixed at entry, no trailing, no per-trade profit target):
```
ATR20 = mean(max(H-L, |H-C_prev|, |L-C_prev|), 20 rows)     # at signal close
s     = clip(2.5 * ATR20 / C, 0.05, 0.15)
stop  = entry_fill_price * (1 - s)
```

**Size:**
```
value = equity_at_signal_close * min(0.01 / (s + 0.006), 0.10)
value = min(value, available cash after costs)     # skip if below 2% of equity
```
The 0.006 is twice the configured slippage plus 0.003 for charges, computed from config. The limit is therefore 1% of equity at the signal close **when the stop fills at its level**. Exceptions: gaps through the stop, delisting and event exits. Report how often a trade lost more than 1% and the worst single loss. No sector cap (the data has no sector field).

**Fill details**
- `entry_fill_price = open * (1 + slippage)`; the stop is set from it. A stop exit fills at `min(open, stop) * (1 - slippage)`.
- Slippage, STT, charges and DP apply to every exit, including delisting, event and period-end exits.
- A pending sell or triggered stop on a day with no bar, or locked down, is retried at the next available open, at any price.
- A pause or halt cancels pending buys. If both limits trigger, the hard stop wins. The pause is not re-triggered while active.

**Daily order of operations**
1. Open: a held position with `OPEN <= stop` is sold at the open. Then pending sells fill, then pending buys.
2. Intraday: if `LOW <= stop`, sell at the stop price. This includes the entry day.
3. Close: mark to market, check the limits, make decisions.

**Fill exceptions**
- `HIGH == LOW` with close above previous close (locked up): a buy is cancelled.
- `HIGH == LOW` with close below previous close (locked down): a sell or stop cannot fill; retry at the next open.
- Buy with no bar next session: cancelled.
- Held stock with no bar: carried at last close. After 20 missed sessions, closed at last close × 0.70 (`delisted`).
- Held stock whose next bar starts a new `SEGMENT` (`event_break`), matched to `price_events.csv` by symbol and date:
  - announced events (`DEMERGER`, `RIGHTS`, `SCHEME`, `VERIFIED_ACTION`, `VERIFIED_UNPRICEABLE`): closed at the last close of the old segment;
  - `GAP`, `UNEXPLAINED` and anything unmatched: closed at the first open of the new segment, taking the actual price move.
  Report the count and profit or loss of each kind.
- End of a test period: all positions closed at the last close with costs.

**Overall limits** (checked on closing equity)
- **Drawdown pause:** equity ≤ 90% of its running peak → sell everything at the next open, no buys for 20 sessions, then reset the peak to current equity.
- **Hard stop:** equity ≤ 90% of starting capital → sell everything and stop trading for the rest of that run. This is the overall loss limit; the peak reset cannot push losses past it (gaps aside).

**Profit target:** 2% per calendar month, for reporting only. It does not change sizing or stop trading. It compounds to about 27% a year, which is ambitious and may well be missed.

## 8. Costs (each side, on traded value)

| Item | Buy | Sell |
|---|---|---|
| STT | 0.1% | 0.1% |
| NSE transaction, SEBI, GST on them | 0.0037% | 0.0037% |
| Stamp duty | 0.015% | none |
| DP charge | none | ₹15.34 per sale |
| Slippage (price moves against you) | 0.15% | 0.15% |
| Brokerage (discount delivery) | 0 | 0 |

Rates are Zerodha's published delivery charges as read on 27 Dec 2026, applied flat to all years. The slippage figure is an assumption; also report the result at 0.30%. Income tax on gains is not modelled.

## 9. Test plan

| Period | Dates | Use |
|---|---|---|
| Warm-up | 2021-01-01 to 2021-07-31 | features only |
| Development | 2021-08-01 to 2023-12-31 | build and debug |
| Validation | 2024-01-01 to 2024-12-31 | check behaviour before the test |
| Unseen test | 2025-01-01 to 2026-10-13 | at the end |

Each period is a separate run starting with fresh capital. No parameter is tuned. The test was rerun after comment, logging and label changes, with identical trades. Rules were not changed.

The agent that wrote this looked at descriptive statistics for all years, including the test years (row counts, insider counts, FII ratio yearly means), but no strategy or price-performance results.

**Ablations** (same code, one change each; run on development and validation first, on test together with the final run):
1. Full system.
2. to 5. Drop one stock factor and rescale the other weights to sum to 1.
6. Momentum only.
7. No market switch (always 10 slots).
8. FPI flag only (10 slots on, else 0).
9. FII flag only (10 slots on, else 0).
10. Overall limits off (shows the signal without halts).
11. Slippage 0.30%.
12. Random scores, same rules, 20 seeds (is the score better than chance?).

A factor "helped" if removing it lowers total return without reducing maximum drawdown, in both validation and test; otherwise say it is unclear. Factor ablations (runs 1 to 9) are reported with limits on and off, so a halt cannot hide a difference. Runs 8 and 9 use 0 or 10 slots while the full system uses 0, 5 or 10, so those two comparisons are confounded and are labelled so.

**Benchmarks:** buy-and-hold `NIFTYBEES` (in the price files), and the equal-weighted daily `RET_1D` of the previous day's universe (no costs).

**Report:** total and annualised return, monthly and yearly profit, maximum drawdown, Sharpe (zero risk-free rate), win rate, average win and loss, trade count, average holding, average exposure, costs paid, share of months ≥ 2%, trades losing more than 1% of capital, pause and halt dates, counts of each exit reason.

## 10. Code outline

`config.py` (every number above), `data.py` (load and features), `engine.py` (decisions and fills), `report.py` (metrics, ablations), `run.py`. Use pandas and numpy. A few hundred lines.

## 11. Rationale and rejected alternatives

| Decision | Why | Rejected, and the trade-off |
|---|---|---|
| Top 500 by trailing turnover | Liquid; uses trailing data only, source coverage unverified | All eligible: grows from about 360 to 850 names and adds illiquid ones |
| 6-month momentum, skipping 5 days | Avoids short-term reversal | 12-month: costs a year of data to warm up |
| Factors compared with the stock's own history | Volume and delivery levels differ by stock | Raw levels: would favour the same names permanently |
| Insider as a sign, not a size rank | Filings are sparse (about 7% of liquid stock-days had one in the prior 30 days) | Value-weighted rank: more parameters, outlier-prone |
| Weights 40/20/20/20 | Momentum most as the user asked; no basis to split the rest | Fitted weights: overfitting on a short history |
| Market factors as 0/5/10 slots | They are the same for every stock, so they cannot rank stocks | Adding them to the score; a strict on/off requiring both (trades too rarely by construction, untested) |
| Require momentum > 0 | A volume or delivery spike in a falling stock is not a buy | Score threshold: scale is arbitrary |
| Buy top 20, keep while top 50 | Buffer cuts churn and costs | Single cut-off: constant switching |
| ATR stop, 5% to 15% | Scales with each stock's volatility | Fixed 8%: too tight for some, loose for others |
| 1% risk and 10% position cap | Meets the user's loss limit, limits concentration | Risk sizing alone: 20% positions |
| No per-trade profit target | Momentum depends on letting winners run | Fixed take-profit |
| Pause at 10% drawdown plus hard stop at 90% of capital | Pause-and-restart alone lets losses repeat without bound | Pause only; permanent halt at 10% drawdown (too easily ends the test) |
| Monthly target reported only | Chasing or stopping at a target distorts risk | Stop after +2% |

## 12. Known limits

- Under two years of unseen data, about one market regime. Results are weak evidence.
- Insider data source changes from `legacy` to `xbrl` on 3 May 2026, inside the test period; the mix of filings may differ.
- Filing and publication times are unknown, so a one-session lag is used.
- `event_break` uses the prior close only for announced events; gaps and unexplained breaks exit at the next open. Report the count.
- A symbol rename looks like a delisting and takes the 30% haircut. Report the count.
- `ELIGIBLE` excludes some large stocks for long periods (for example MCX; HDFCLIFE until April 2025), apparently because of gaps in results-filing coverage.
- Daily bars cannot show the intraday path; stop fills are approximations. Only `HIGH == LOW` days are treated as locked.
- Prices were not checked against NSE records. Data licence is CC BY-NC 4.0.

**Left out, and why**
- Short selling: overnight shorting of cash equities is not practical.
- Sector limits: the data has no sector field.
- Dividends: small over a 5 to 20 day hold, and omitting them understates returns.
- Taxes: depend on the trader's own situation.
- Machine-learned weights and parameter search: too little history; high overfitting risk in 24 hours.

## 13. Deliverables

| Brief item | File |
|---|---|
| Working code with setup instructions | `src/`, `run.py`, `requirements.txt`, `README.md` |
| Backtest report | `reports/BACKTEST.md` |
| One page: design, limits, omissions, AI log | `PROPOSAL.md`, `reports/PROPOSAL.pdf`, `AI_LOG.md` |
| Short demo | recorded by the team, script `demo/script.json`, notes `reports/DEMO.md` |
| Tests | `tests/`: no look-ahead, stop fills, sizing, insider filter |
