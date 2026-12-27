"""Metrics, ablations, benchmarks and the Markdown backtest report."""
import json
from collections import Counter
from dataclasses import replace

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import PERIODS, REPORT_DIR, Config
from .data import Panel
from .engine import FACTORS, Backtest

RANDOM_SEEDS = range(20)


def curve_stats(equity: pd.Series, start_value: float) -> dict:
    full = pd.concat([pd.Series([start_value]), equity.reset_index(drop=True)], ignore_index=True)
    returns = full.pct_change().dropna()
    total = equity.iloc[-1] / start_value - 1
    return {
        "return": total,
        "annual": (1 + total) ** (252 / len(equity)) - 1,
        "max_drawdown": (1 - full / full.cummax()).max(),
        "sharpe": returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0.0,
    }


def period_returns(equity: pd.Series, start_value: float, freq: str) -> pd.DataFrame:
    """Profit per calendar month or year, the first one measured from starting capital."""
    closing = equity.groupby(equity.index.to_period(freq)).last()
    previous = closing.shift(1).fillna(start_value)
    return pd.DataFrame({"profit": closing - previous, "return": closing / previous - 1})


def stats(run: Backtest) -> dict:
    curve, capital = run.equity_curve(), run.cfg.capital
    trades = pd.DataFrame(run.trades)
    out = curve_stats(curve["equity"], capital)
    months = period_returns(curve["equity"], capital, "M")["return"]
    out.update(trades=len(trades), costs=run.costs, exposure=curve["exposure"].mean(),
               months_at_target=(months >= run.cfg.monthly_target).mean(), months=len(months),
               pauses=sum(e == "drawdown_pause" for _, e in run.limit_events),
               halted=run.halted)
    if len(trades):
        wins, losses = trades[trades["pnl"] > 0], trades[trades["pnl"] <= 0]
        out.update(win_rate=len(wins) / len(trades), avg_win=wins["return"].mean(),
                   avg_loss=losses["return"].mean(), avg_sessions=trades["sessions"].mean(),
                   over_limit=int((trades["loss_of_equity"] > run.cfg.risk_per_trade).sum()),
                   worst_loss=trades["loss_of_equity"].max(),
                   exits=Counter(trades["exit_reason"]))
    return out


def variants(cfg: Config) -> dict:
    """The ablations in docs/DESIGN.md, one change each."""
    out = {"Full system": cfg}
    for factor in FACTORS:
        out[f"No {factor}"] = replace(cfg, weights={k: v for k, v in cfg.weights.items() if k != factor})
    out["Momentum only"] = replace(cfg, weights={"momentum": 1.0})
    out["No foreign positioning"] = replace(cfg, market_mode="off")
    out["FPI flag only (no FII)*"] = replace(cfg, market_mode="fpi")
    out["FII flag only (no FPI)*"] = replace(cfg, market_mode="fii")
    factor_runs = list(out.items())
    out.update({f"{name}, limits off": replace(c, limits_on=False) for name, c in factor_runs})
    out["Slippage 0.30% (also changes sizing)"] = replace(cfg, slippage=0.003)
    return out


def benchmarks(panel: Panel, start: str, end: str) -> dict:
    days = np.flatnonzero((panel.dates >= np.datetime64(start)) & (panel.dates <= np.datetime64(end)))
    index = pd.DatetimeIndex(panel.dates[days])
    etf = list(panel.symbols).index("NIFTYBEES")
    nifty = pd.Series(panel.values["close"][days, etf], index=index).ffill()
    daily = []
    for t in days:
        previous = panel.values["universe"][t - 1] if t else panel.values["universe"][t]
        returns = panel.values["ret"][t, previous]
        daily.append(np.nanmean(returns) if np.isfinite(returns).any() else 0.0)
    daily[0] = 0.0
    return {"NIFTYBEES buy and hold (no costs)": nifty / nifty.iloc[0],
            "Equal-weight universe (no costs)": pd.Series(np.cumprod(1 + np.array(daily)), index=index)}


def table(rows: list[dict]) -> str:
    head = list(rows[0])
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(r[h]) for h in head) + " |" for r in rows]
    return "\n".join(lines)


def pct(x: float) -> str:
    return f"{x:.1%}"


def summary_row(name: str, s: dict) -> dict:
    return {"Run": name, "Return": pct(s["return"]), "Annualised": pct(s["annual"]),
            "Max drawdown": pct(s["max_drawdown"]), "Sharpe": f"{s['sharpe']:.2f}",
            "Trades": s["trades"], "Win rate": pct(s.get("win_rate", 0)),
            "Pauses": s["pauses"], "Hard stop": "yes" if s["halted"] else "no"}


def verdicts(results: dict) -> list[dict]:
    """A factor helped if removing it lowers return without reducing drawdown, in validation and test."""
    names = {"Momentum": "No momentum", "Volume surge": "No volume", "Delivery %": "No delivery",
             "Insider buying": "No insider", "Foreign positioning": "No foreign positioning"}

    def helped(without: str, suffix: str) -> bool:
        checks = []
        for period in ("validation", "test"):
            rows = results[period]["ablations"]
            full, drop = rows["Full system" + suffix], rows[without + suffix]
            checks.append(drop["return"] < full["return"] and drop["max_drawdown"] >= full["max_drawdown"])
        return all(checks)

    return [{"Factor": factor,
             "Helped, limits on": "yes" if helped(without, "") else "unclear",
             "Helped, limits off": "yes" if helped(without, ", limits off") else "unclear"}
            for factor, without in names.items()]


def plain(s: dict) -> dict:
    keys = ("return", "annual", "max_drawdown", "sharpe", "trades", "win_rate", "avg_win", "avg_loss",
            "avg_sessions", "exposure", "costs", "months", "months_at_target", "over_limit", "worst_loss",
            "pauses", "halted")
    return {k: (bool(s[k]) if k == "halted" else float(s[k])) for k in keys if k in s}


def period_section(panel: Panel, name: str, cfg: Config, results: dict) -> str:
    start, end = PERIODS[name]
    main = Backtest(panel, cfg, start, end).run()
    s, curve = stats(main), main.equity_curve()
    REPORT_DIR.mkdir(exist_ok=True)
    pd.DataFrame(main.trades).to_csv(REPORT_DIR / f"trades_{name}.csv", index=False)
    pd.DataFrame(main.decisions, columns=["date", "symbol", "action", "stay_out_reason", "why"]).to_csv(
        REPORT_DIR / f"decisions_{name}.csv", index=False)

    marks = benchmarks(panel, start, end)
    pd.DataFrame({"System": curve["equity"] / cfg.capital, **marks}).to_csv(
        REPORT_DIR / f"equity_{name}.csv", index_label="date")
    result = results[name] = {
        "start": start, "end": end, "system": plain(s),
        "benchmarks": {label: {k: float(v) for k, v in curve_stats(series, 1.0).items()}
                       for label, series in marks.items()},
        "limit_events": [[f"{pd.Timestamp(d):%Y-%m-%d}", e] for d, e in main.limit_events]}
    plt.figure(figsize=(9, 4))
    plt.plot(curve["equity"] / cfg.capital, label="System")
    for label, series in marks.items():
        plt.plot(series, label=label)
    plt.title(f"{name}: growth of 1 rupee")
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORT_DIR / f"equity_{name}.png", dpi=110)
    plt.close()

    compare = [summary_row("System", s)]
    for label, series in marks.items():
        b = curve_stats(series, 1.0)
        compare.append({"Run": label, "Return": pct(b["return"]), "Annualised": pct(b["annual"]),
                        "Max drawdown": pct(b["max_drawdown"]), "Sharpe": f"{b['sharpe']:.2f}",
                        "Trades": "-", "Win rate": "-", "Pauses": "-", "Hard stop": "-"})

    detail = [
        {"Measure": "Average win / loss per trade", "Value": f"{pct(s.get('avg_win', 0))} / {pct(s.get('avg_loss', 0))}"},
        {"Measure": "Average holding (sessions)", "Value": f"{s.get('avg_sessions', 0):.1f}"},
        {"Measure": "Average money invested", "Value": pct(s["exposure"])},
        {"Measure": "Costs paid", "Value": f"Rs {s['costs']:,.0f}"},
        {"Measure": f"Months reaching the {cfg.monthly_target:.0%} target",
         "Value": f"{s['months_at_target'] * s['months']:.0f} of {s['months']}"},
        {"Measure": f"Trades losing over {cfg.risk_per_trade:.0%} of equity", "Value": s.get("over_limit", 0)},
        {"Measure": "Worst single-trade loss (share of equity)", "Value": f"{s.get('worst_loss', 0):.2%}"},
        {"Measure": "Limit events", "Value": ", ".join(
            f"{pd.Timestamp(d):%Y-%m-%d} {e}" for d, e in main.limit_events) or "none"},
        {"Measure": "Exit reasons", "Value": ", ".join(f"{k} {v}" for k, v in s.get("exits", Counter()).most_common())},
    ]
    events = pd.DataFrame(main.trades)
    events = events[events["exit_reason"].str.startswith(("event_break", "delisted"))] if len(events) else events
    if len(events):
        grouped = events.groupby("exit_reason")["pnl"].agg(["count", "sum"])
        detail.append({"Measure": "Break and delisting exits (count, profit)", "Value": ", ".join(
            f"{k}: {int(r['count'])}, Rs {r['sum']:,.0f}" for k, r in grouped.iterrows())})

    result["detail"] = {row["Measure"]: str(row["Value"]) for row in detail}
    by = {}
    for freq, label in (("Y", "Year"), ("M", "Month")):
        frame = period_returns(curve["equity"], cfg.capital, freq)
        by[label] = [{label: str(i), "Profit (Rs)": f"{r['profit']:,.0f}", "Return": pct(r["return"]),
                      **({"Target met": "yes" if r["return"] >= cfg.monthly_target else "no"} if freq == "M" else {})}
                     for i, r in frame.iterrows()]
    result["years"], result["months"] = by["Year"], by["Month"]

    parts = [f"## {name.title()}: {start} to {end}", table(compare), f"![equity](equity_{name}.png)",
             table(detail), "### Profit by year", table(by["Year"]), "### Profit by month", table(by["Month"])]

    runs = {label: stats(Backtest(panel, c, start, end).run()) for label, c in variants(cfg).items()}
    rows = [summary_row(label, run) for label, run in runs.items()]
    random = [stats(Backtest(panel, cfg, start, end, seed=k).run()) for k in RANDOM_SEEDS]
    returns = np.array([r["return"] for r in random])
    beaten = int((s["return"] > returns).sum())
    result["ablations"] = {label: plain(run) for label, run in runs.items()}
    result["random"] = {"median": float(np.median(returns)), "min": float(returns.min()),
                        "max": float(returns.max()), "beaten": beaten, "seeds": len(returns)}
    parts += ["### Ablations", table(rows),
                  "\\* These use 0 or 10 slots while the full system uses 0, 5 or 10, so the comparison is confounded.",
                  "### Random scores, same rules (20 seeds)",
                  f"Return: median {pct(np.median(returns))}, range {pct(returns.min())} to {pct(returns.max())}. "
              f"The factor score beat {beaten} of {len(returns)} random runs."]
    return "\n\n".join(parts)


def write_report(panel: Panel, cfg: Config):
    results = {}
    sections = [period_section(panel, p, cfg, results) for p in PERIODS]
    checks = verdicts(results)
    sections.insert(0, "## Did each factor help?\n\nRule: removing it lowers return without reducing "
                       "drawdown, in both validation and test.\n\n" + table(checks))
    (REPORT_DIR / "results.json").write_text(json.dumps({**results, "verdicts": checks}, indent=1),
                                             encoding="utf-8")
    intro = ("# PENTALGO backtest report\n\nGenerated by `python run.py`. Each period starts with fresh capital of "
             f"Rs {cfg.capital:,.0f}. Costs and slippage are included in the system's results. "
             "Rules: [docs/DESIGN.md](../docs/DESIGN.md). The 2% monthly target is reported, not enforced. "
             "The 10% drawdown limit is a trigger checked at the close with fills at the next open, not a cap.")
    path = REPORT_DIR / "BACKTEST.md"
    path.write_text("\n\n".join([intro, *sections]) + "\n", encoding="utf-8")
    return path
