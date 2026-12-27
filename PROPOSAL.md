# Five-factor trading system: it lost money on unseen data

**Verdict.** On data kept unseen until the final test (2025 to 13 October 2026) the system lost 11.8%. It did worse than NIFTYBEES (-2.4%) and an equal-weight basket (+5.4%), and its scores beat only 9 of 20 random-score runs.

## Design
Long-only NSE stocks, daily data, trades of up to 20 sessions. Each day the top 500 eligible stocks by past turnover get a score: momentum 40%, volume surge, delivery % and insider trades 20% each. Foreign positioning allows 0, 5 or 10 open positions. Buy the top 20 with a rising price trend at the next open. Sell after 20 sessions, or from the 5th if outside the top 50. Every trade and every skipped top-20 candidate has a logged reason.

## Five factors (each reason is a hypothesis)
- **Momentum:** rising stocks may keep rising over the next few weeks.
- **Volume surge:** unusual activity may signal news or attention that carries the move.
- **Delivery %:** more shares taken home may mean buyers intend to hold.
- **Insider trades (own factor):** I had this idea too, though I had not said so when the AI proposed it. SEBI disclosures from promoters and directors may be priced slowly. It came up while choosing data: the dataset carried these filings, which say something prices and volume do not.
- **Foreign positioning:** foreign cash flows and index futures may persist and move the market.

## Results
<!-- results -->
| Period | System | NIFTYBEES | Equal weight | Worst drawdown | Win rate | Months at 2% |
|---|---|---|---|---|---|---|
| Unseen test, 2025 to 2026 | -11.8% | -2.4% | +5.4% | 12.3% | 34.4% | 0 of 22 |
| Validation, 2024 | -7.1% | +10.0% | +24.2% | 14.7% | 45.5% | 2 of 12 |
| Development, 2021 to 2023 | +56.9% | +40.1% | +67.4% | 10.9% | 48.5% | 11 of 29 |
<!-- /results -->

No factor passes robustly: "helped" means removing it lowers return without reducing drawdown, in validation and test. Insider trades passed with loss limits on only.

## Limits and risk
- 1% maximum loss per trade, by position size and an ATR stop (5% to 15%). Gaps break it: some trades lost more than 1% (worst in the test 1.72%).
- 10% drawdown sells everything for 20 sessions. It is a trigger, not a cap: drawdown reached 10.9%, 14.7% and 12.3%.
- A hard stop at 90% of starting money is an AI addition. It ended the test on 7 April 2025.
- 2% monthly target is reported, not enforced. Costs and 0.15% slippage per side are included.
- One short test period, daily bars, prices not checked against NSE records. The universe uses trailing data only; source coverage unverified.
- Five factors is a post-test regrouping of six inputs; it changed no trade. Rules are unchanged, but the test was rerun to reproduce it after comment and logging changes, with identical trades.

## Left out, and why
- Short selling: overnight shorting of cash equities is not practical.
- Sector limits: the data has no sector field.
- Dividends and taxes: small over short holds, and dependent on the trader.
- Fitted weights and parameter search: too little history, high risk of overfitting.

## AI log summary
- **Used AI for:** code, tests, design rules, reports, dashboard and its redesigns, demo reel with ElevenLabs narration (via Composio), finding and checking data.
- **My decisions:** six inputs at first, momentum trusted most, later five factors, and insider trading as a factor (my idea too, stated after the AI proposed it). Everything else was proposed or decided by AI.
- **AI got wrong:** it began a 21 GB download (I stopped it). Its design had a look-ahead exit, a misleading drawdown-ratio test, missing factor reasons and undefined fills; a second AI reviewer caught these and they were fixed.
- **Changed or rejected:** I stopped the full download. The AI's look-ahead exit was changed to the next open. The AI agents rejected loosening the hard stop or retuning weights after seeing the test.

Data: NSE India Adjusted Equity Panel by timontunes, CC BY-NC 4.0. Historical simulation, no real money. Full log: AI_LOG.md.
