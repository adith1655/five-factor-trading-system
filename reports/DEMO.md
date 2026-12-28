# PENTALGO demo

The demo is a 16:9, 1 minute 44 second video, stored at [docs/demo.mp4](../docs/demo.mp4). It was recorded before the project was named PENTALGO and the dashboard was redesigned. It was built by AI from screenshots of the dashboard, with an ElevenLabs voice.

| Scene | Narration |
|---|---|
| 1 | This trading system lost eleven point eight percent on data it had never seen. The NIFTY fund lost two point four. Here is how it decides, and what went wrong. |
| 2 | Momentum is forty percent of a stock's score, because trends can persist. Volume surge, for news, delivery, for conviction, and insider buying are twenty each. Insider buying is our own custom factor. Foreign money decides how many positions may be open. |
| 3 | It buys top ranked uptrends at the next open, with stop losses, for up to twenty sessions. Every trade keeps its reason. On the third of April twenty twenty five it chose four stocks. All four hit their stops by the seventh. |
| 4 | Trades were sized to lose at most one percent, but five of thirty two lost more. In the unseen test, the two percent monthly target was never met. The account fell ten percent below its starting money, and a hard stop ended trading. |
| 5 | After costs, it made fifty six point nine percent in development, where an equal weight basket did even better. It lost seven point one in validation, and eleven point eight in the unseen test. |
| 6 | We removed one factor at a time, and none passed robustly. In the unseen test, the real score beat just nine of twenty random ones. |
| 7 | We left out short selling, sector limits, dividends, taxes and fitted weights. AI wrote the code and most of the design. A second AI reviewer caught a look ahead error, fixed before coding. |
| 8 | An honest backtest, with no clear evidence of an edge. Simulation only, not investment advice. |

For the live call: `python -m pytest -q`, then `python run.py --demo 2023-06-30`.
