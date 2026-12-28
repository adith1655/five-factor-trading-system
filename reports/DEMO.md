# PENTALGO demo

The demo is a 16:9, 1 minute 57 second video, stored at [docs/demo.mp4](../docs/demo.mp4). It was built by AI from screenshots of the PENTALGO site, including its day-by-day replay, with an ElevenLabs voice.

| Scene | Narration |
|---|---|
| 1 | This is Pentalgo. We tested it, and it lost eleven point eight percent on data it had never seen. The NIFTY fund lost two point four. |
| 2 | Here is that unseen test, day by day. Green is the system, orange is the NIFTY fund. In April twenty twenty five the market fell, a hard stop fired, and trading ended for good. |
| 3 | Momentum is forty percent of a stock's score, because trends can persist. Volume surge, for news, delivery, for conviction, and insider buying are twenty each. Insider buying is our own custom factor. Foreign money decides how many positions may be open. |
| 4 | It buys top ranked uptrends, with stop losses, for up to twenty sessions, and every call keeps its reason. On the third of April twenty twenty five it chose four stocks. All four hit their stops by the seventh. |
| 5 | Trades were sized to lose at most one percent, but five of thirty two lost more. In the unseen test, the two percent monthly target was never met. The account fell ten percent below its starting money, and a hard stop ended trading. |
| 6 | After costs, it made fifty six point nine percent in development, where an equal weight basket did even better. It lost seven point one in validation, and eleven point eight in the unseen test. |
| 7 | We removed one factor at a time, and none passed robustly. With loss limits on, three of the five even lowered the unseen return. The real score beat just nine of twenty random ones. |
| 8 | We left out short selling, sector limits, dividends, taxes and fitted weights. AI wrote the code and most of the design. A second AI reviewer caught a look ahead error, fixed before coding. |
| 9 | Pentalgo. An honest backtest, with no clear evidence of an edge. Simulation only, not investment advice. |

For the live call: `python -m pytest -q`, then `python run.py --demo 2023-06-30`.
