# AI log

Tool: Claude Code. Date: 27 Dec 2026.

## Used AI for
- Writing all the code, tests, design rules and reports.
- Building the dashboard, demo slides and video, with ElevenLabs narration generated through Composio.
- Finding datasets on Kaggle and comparing them.
- Downloading the NSE India Adjusted Equity Panel files, virus-scanning them (Microsoft Defender) and running basic quality checks.
- Proposing factors and design options.

## Decisions I made
- Six factors (the brief says five).
- Stopped the full 21 GB dataset download.
- Typical holding time: 5 to 20 days (AI had recommended the same).
- Decision engine: weighted score (AI had recommended it over a rule checklist and a machine learning model).
- Asked for a README recording the work.
- Momentum is the stock factor I trust most.
- Maximum loss per trade: 1% of capital (AI had recommended the same).

- Delegated all remaining design decisions to an AI subagent, and asked for a second read-only AI subagent to review the design before coding.

## Decided by AI (not by me)
- `decision-maker` subagent: universe, factor formulas, market switch, entries, exits, stops, sizing, costs, 2% monthly target (reported only), 10% drawdown pause plus hard stop, test split and ablations. Rationale table in `docs/DESIGN.md`.
- Proposed earlier by AI: the factor list, including the insider-disclosure factor.
- The user states that insider buying and trading was also their own idea, which they had not mentioned when the AI proposed it. Recorded on their statement, made after the build.

## What AI got wrong / what I changed or rejected
- AI began downloading the full dataset (4.1 GB zip, 21 GB unpacked) as first asked; I stopped it and asked for a way without downloading everything.
- The decision-maker's design exited a held stock at the last close before an unexplained price break, which is look-ahead. The reviewer subagent caught it; changed to exit at the next open for gaps and unexplained breaks.
- The reviewer also found: no reason given per factor, missing submission items, a drawdown-ratio test that misleads with negative returns, and undefined fill details. All added to the design.
- The system, designed by AI around my choices, made money in development (+56.9%) but lost in validation (-7.1%) and the unseen test (-11.8%). Nothing was tuned afterwards. Rules were not changed after the test; it was later rerun only to confirm identical trades.

## Later change of mine
- Asked for exactly five factors (replacing my earlier six), a UI, proposal, demo, GitHub repo, free hosting, and a four-agent workflow (`ceo`, `decision-maker`, `designer`, `reviewer`).

## Agent disagreements and `ceo` rulings
| Point | Raised by | Ruling |
|---|---|---|
| Reach five factors without tuning | decision-maker | Group FPI and FII into "foreign positioning"; no trade changes. AI chose the method. |
| Extra hard stop at 90% of capital | decision-maker | Kept and disclosed. It is an AI addition; removing it after seeing the test would be tuning. |
| "Only insider helped" | reviewer | True with limits on only; say so. |
| Drawdown passed 10% | reviewer | It is a trigger, not a cap; state 10.9%, 14.7%, 12.3%. |
| SELL and HOLD not logged | reviewer | Log them; do not log stocks outside the top 20. |
| `run.py` could overwrite the report without the test | reviewer | Remove the `--final` flag and always run all periods. |
| Factor names hard-coded in three files | reviewer | Left as is (ceo override). |

## Rejected ideas
- Removing or loosening the hard stop, or adding a pause-only variant after seeing the test.
- Retuning weights, or dropping momentum because ablations favoured removal.
- Acting on the 2% monthly target.
- Logging every stock outside the top 20.
- Refactoring factor names into one place.
- Changing how the higher-slippage run sizes positions.
- Keeping a second one-page summary beside `PROPOSAL.md`.

## Code changes after the test
Comments removed, SELL and HOLD logging added, labels changed and `run.py` simplified. Rules unchanged. The rerun gave identical trades in all three periods.


## `ceo` final check
- Override: sign-off withheld until the AI-use list included the dashboard, demo and narration.
- Override: narration changed from "filed with the securities regulator", which was inaccurate.
- Rejected: further cleanup of README working notes (not scored).
- Rejected: any rule or parameter change (the test has been seen).

## Demo reel
The user asked for a short social-style ad in place of the look of the first video.
- `decision-maker` proposed three storylines and picked "This bot lost money", so a viewer who leaves early or watches muted cannot think it makes money.
- Rejected: opening on the +56.9% development figure (reads as a profit claim) and a video built only around the random-score comparison (too narrow).
- The user removed the generated 2 to 3 minute walkthrough and will record their own.
- Built with HyperFrames; voice, music and sound effects generated with ElevenLabs through Composio. All figures are read from `reports/`.

## Dashboard redesign
The user rejected the first page as a plain printout. `decision-maker` chose an institutional fund tear sheet: navy header, sticky section bar with period switch, summary tiles, panels, monthly heatmap, factor cards, a random-score range bar, light theme.
- Rejected: sidebar (wastes phone width), dark theme (brief asks for white), a chart library (page must stay self-contained), leading with the development return, any invented company name or logo.
- Numbers, rules and caveats are unchanged.

## Dashboard rebuilt with Astryx
The user asked for a proper UI using the Astryx design system, accessible and more polished. The page is now a React app built to static files; Recharts draws the charts, replacing the hand-made SVG and the self-contained single file.
- `decision-maker` asked for: each factor's role and reason on its card, the insider factor marked as custom, "Helped/Unclear" verdicts, a "not the unseen test" banner on other periods, a neutral headline card, and the 7 April 2025 halt marked on both charts. All applied.
- Phone check found table words breaking letter by letter and a header taking a quarter of the screen; columns got minimum widths and the section links are hidden on phones.
- The old SVG chart module and the old demo video generator were removed.
- Audit: the backtest rerun from the raw data gave identical results, and returns, drawdowns, trade counts, win rates and monthly target counts matched a separate recomputation from the report files.
- `decision-maker` said three of the four 3 April 2025 buys hit stops; the trade file shows all four did.

## Dashboard views, dark mode and search

Asked for by the user: more use of 21st.dev, a dark mode, and a search bar. Design decisions below were made by the `decision-maker` agent and built by AI.

- Five views with a side menu instead of one long page, so each question has its own place. Rejected: top tabs, a separate search page.
- Search (Ctrl+K) over stocks, factors, rules, caveats and headline numbers, using the design system's command palette. Rejected: adding a fuzzy search library.
- Light by default with a remembered dark mode. Red and green are used only for results, and a loss is not styled as a success.
- This reverses the earlier decision against a sidebar and dark theme, at the user's request. No trading rule or result changed.
- 21st.dev was used for layout references only; no code was copied: [App Dashboard Layout](https://21st.dev/@shadcnstore/components/app-1) by shadcnstore (side menu, stat cards, filled line chart), [Finance Dashboard Workspace](https://21st.dev/@wrapcoders/components/finance-dashboard-workspace) by wrapcoders (stat cards with sparklines), [Command Palette](https://21st.dev/@vovalopuh13/components/command-palette) by vovalopuh13 (grouped search). `21st check` on the five UI files: 0 findings.
- Found in testing and fixed: Enter did not open the top search result, pages opened part-scrolled, and the decisions table was unreadable on a phone.
