"""Write web/src/data.json, the figures the dashboard shows, from the files in reports/.

    python -m src.dashboard
    npm --prefix web run build
"""
import json
import re

import pandas as pd

from .config import REPORT_DIR, ROOT, Config
from .words import exit_reason, explain, stay_out

CFG = Config()
OUTPUT = ROOT / "web" / "src" / "data.json"
PERIOD_NAMES = {"test": "Unseen test", "validation": "Validation", "development": "Development"}
FACTORS = [("Momentum", "No momentum"), ("Volume surge", "No volume"), ("Delivery %", "No delivery"),
           ("Insider buying", "No insider"), ("Foreign positioning", "No foreign positioning")]
ACTIONS = ["BUY", "STAY OUT", "HOLD", "SELL"]
VERDICT_WORDS = {"yes": "Helped", "unclear": "Unclear"}
ABOUT = {
    "Momentum": ("Weight 40%", "Price strength. Rising stocks may keep rising over the next few weeks."),
    "Volume surge": ("Weight 20%", "Unusual activity may signal news or attention that carries the move."),
    "Delivery %": ("Weight 20%", "More shares taken home may mean buyers intend to hold."),
    "Insider buying": ("Weight 20%", "Own factor, also my idea (AI listed it first): SEBI filings by promoters and directors may be priced slowly."),
    "Foreign positioning": ("Sets 0, 5 or 10 slots", "Foreign cash flows and index futures may persist and move the market."),
}


def pct(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}%}"


def signed(x: float) -> str:
    return f"{x:+.1%}"


def day(text: str) -> str:
    return f"{pd.Timestamp(text):%d %b %Y}".lstrip("0")


def curves(name: str) -> list[dict]:
    equity = pd.read_csv(REPORT_DIR / f"equity_{name}.csv", index_col="date")
    money = equity * CFG.capital / 100_000
    system = equity.iloc[:, 0]
    fall = system / system.cummax().clip(lower=1.0) - 1
    return [{"date": day(d), "system": round(a, 3), "nifty": round(b, 3), "equal": round(c, 3),
             "drawdown": round(f * 100, 2)}
            for d, (a, b, c), f in zip(money.index, money.itertuples(index=False), fall)]


def returns(result: dict) -> list[dict]:
    rows = [["This system", result["system"]]] + list(result["benchmarks"].items())
    return [{"name": n, "total": signed(s["return"]), "annual": signed(s["annual"]),
             "drawdown": pct(s["max_drawdown"])} for n, s in rows]


def targets(result: dict) -> list[dict]:
    s, events = result["system"], dict((e, d) for d, e in result["limit_events"])
    met = round(s["months_at_target"] * s["months"])
    pause = f"; paused {day(events['drawdown_pause'])}" if "drawdown_pause" in events else ""
    rows = [
        [f"Profit {CFG.monthly_target:.0%} a month", f"Met in {met} of {s['months']:.0f} months",
         "Missed" if met < s["months"] else "Met"],
        [f"Lose at most {CFG.risk_per_trade:.0%} per trade",
         f"{s['over_limit']:.0f} of {s['trades']:.0f} trades lost more; worst {pct(s['worst_loss'], 2)}",
         "Breached" if s["over_limit"] else "Met"],
        [f"{CFG.drawdown_limit:.0%} drawdown trigger", f"Drawdown reached {pct(s['max_drawdown'])}{pause}",
         "Breached" if s["max_drawdown"] > CFG.drawdown_limit else "Within"],
        [f"Hard stop at {1 - CFG.drawdown_limit:.0%} of starting money",
         f"Hit on {day(events['hard_stop'])}; no trading after" if "hard_stop" in events else "Not hit",
         "Triggered" if "hard_stop" in events else "Not triggered"],
    ]
    return [{"target": a, "result": b, "status": c} for a, b, c in rows]


def statistics(result: dict) -> list[dict]:
    s = result["system"]
    return [{"label": "Win rate", "value": f"{pct(s['win_rate'])} of {s['trades']:.0f} trades"},
            {"label": "Average win / loss", "value": f"{signed(s['avg_win'])} / {signed(s['avg_loss'])}"},
            {"label": "Largest drawdown", "value": pct(s["max_drawdown"])},
            {"label": "Trading costs paid", "value": f"Rs {s['costs']:,.0f}"}]


def runs(result: dict) -> tuple[list[dict], list[dict]]:
    table = result["ablations"]

    def row(label: str, key: str) -> dict:
        on, off = table[key], table.get(f"{key}, limits off")
        cells = {"run": label, "total": signed(on["return"]), "drawdown": pct(on["max_drawdown"]),
                 "trades": f"{on['trades']:.0f}"}
        if off:
            cells.update(totalOff=signed(off["return"]), drawdownOff=pct(off["max_drawdown"]),
                         tradesOff=f"{off['trades']:.0f}")
        return cells

    main = [("All five factors", "Full system")] + [(f"Without {f.lower()}", r) for f, r in FACTORS]
    used = [key for _, key in main]
    other = [k for k in table if not k.endswith(", limits off") and k not in used]
    return [row(*pair) for pair in main], [row(k.rstrip("*"), k) for k in other]


def trades(name: str) -> tuple[list[dict], list[dict]]:
    data = pd.read_csv(REPORT_DIR / f"trades_{name}.csv")
    rows = [{"id": i, "stock": t["symbol"], "held": f"{day(t['entry_date'])} to {day(t['exit_date'])}",
             "move": signed(t["return"]), "profit": f"Rs {t['pnl']:,.0f}", "sold": exit_reason(t["exit_reason"]),
             "bought": explain(t["entry_reason"]), "loss": pct(t["loss_of_equity"], 2),
             "over": bool(t["loss_of_equity"] > CFG.risk_per_trade), "size": float(t["loss_of_equity"])}
            for i, t in enumerate(data.to_dict("records"))]
    over = sorted((r for r in rows if r["over"]), key=lambda r: -r["size"])
    return rows, over


def scores(why: str) -> list[float] | None:
    found = re.search(r"momentum=([\d.]+) volume=([\d.]+) delivery=([\d.]+) insider=([\d.]+).*positioning (\d)/2", why)
    if not found:
        return None
    return [float(found[i]) for i in range(1, 5)] + [int(found[5]) / 2]


def decisions(name: str) -> dict:
    data = pd.read_csv(REPORT_DIR / f"decisions_{name}.csv").fillna("")
    kinds = data.groupby("date").action.nunique()
    date = kinds[kinds == kinds.max()].index[-1]
    today = data[data.date == date]
    picked = pd.concat([today[today.action == a].head(4) for a in ACTIONS])
    rows = [{"id": i, "action": d["action"], "stock": d["symbol"],
             "reason": (stay_out(d["stay_out_reason"]) + ". " if d["stay_out_reason"] else "") + explain(d["why"]),
             "note": stay_out(d["stay_out_reason"]) if d["stay_out_reason"] else explain(d["why"]).split(" Momentum")[0],
             "scores": scores(d["why"])}
            for i, d in enumerate(picked.to_dict("records"))]
    return {"date": day(date), "rows": rows,
            "counts": ", ".join(f"{(today.action == a).sum()} {a}" for a in ACTIONS)}


def replay(name: str, curve: list[dict], halt: str | None) -> list[dict]:
    data = pd.read_csv(REPORT_DIR / f"decisions_{name}.csv")
    data["day"] = data.date.map(day)
    by_day = {d: g for d, g in data.groupby("day", sort=False)}
    dates = [row["date"] for row in curve]
    last = dates.index(halt) + 1 if halt else len(dates) - 1
    names = lambda g, action: g[g.action == action].symbol.tolist()
    return [{"date": row["date"], "system": row["system"], "nifty": row["nifty"],
             "buys": names(g, "BUY"), "sells": names(g, "SELL"), "holds": int((g.action == "HOLD").sum())}
            for row in curve[: last + 1] for g in [by_day.get(row["date"], data.iloc[:0])]]


def period(name: str, result: dict) -> dict:
    main, other = runs(result)
    every, over = trades(name)
    halt = next((day(d) for d, e in result["limit_events"] if e == "hard_stop"), None)
    luck = result["random"]
    curve = curves(name)
    return {"id": name, "halt": halt, "label": PERIOD_NAMES[name], "range": f"{day(result['start'])} to {day(result['end'])}",
            "returns": returns(result), "curve": curve, "targets": targets(result),
            "replay": replay(name, curve, halt) if name == "test" else [],
            "statistics": statistics(result), "years": result["years"], "months": result["months"],
            "runs": main, "otherRuns": other,
            "luck": {"beaten": f"{luck['beaten']} of {luck['seeds']}", "low": signed(luck["min"]),
                     "median": signed(luck["median"]), "high": signed(luck["max"]),
                     "mine": signed(result["system"]["return"])},
            "trades": every, "overLimit": over, "decisions": decisions(name)}


def rules() -> str:
    c = CFG
    rows = [
        ["Buy", f"Top {c.buy_rank} by score with a rising price trend, if a slot is free"],
        ["Position slots", f"{c.slots_per_flag} for each foreign-money signal that is on (0 to {c.max_positions})"],
        ["Sell", f"After {c.max_hold} sessions, or from session {c.min_hold} if outside the top {c.keep_rank}"],
        ["Stop-loss", f"{c.atr_multiple} times the average daily range, between {c.min_stop:.0%} and {c.max_stop:.0%}"],
        ["Position size", f"Aims to lose {c.risk_per_trade:.0%} at the stop; at most {c.max_weight:.0%} of the account"],
        ["Drawdown trigger", f"At {c.drawdown_limit:.0%} below the peak: sell all, no buys for "
                             f"{c.pause_sessions} sessions"],
        ["Hard stop (added by AI)", f"At {1 - c.drawdown_limit:.0%} of starting money: stop for good"],
        ["Costs", f"STT {c.stt:.2%} per side, exchange fees, stamp duty, Rs {c.dp_charge_sell} per sale, "
                  f"{c.slippage:.2%} slippage per side"],
    ]
    return rows


def limits(results: dict) -> str:
    falls = " / ".join(pct(results[p]["system"]["max_drawdown"]) for p in ("development", "validation", "test"))
    stopped = next(day(d) for d, e in results["test"]["limit_events"] if e == "hard_stop")
    items = [
        f"Drawdown reached {falls} (development, validation, test). The {CFG.drawdown_limit:.0%} limit is a "
        "trigger checked at the close, not a cap.",
        f"Some trades lost more than {CFG.risk_per_trade:.0%}: the limit holds only if the stop fills at its level.",
        f"The hard stop is an AI addition. It ended the test on {stopped}, so later months say nothing "
        "about the signal.",
        "Five factors is a regrouping, made after the test, of six inputs. It changed no trade.",
        "The rules are unchanged. The test was rerun to reproduce it after comment and logging changes, "
        "with identical trades.",
        "The stock universe uses trailing data only; source coverage unverified.",
        "One short test period, daily bars only, and prices not checked against NSE records.",
    ]
    return items


def data(results: dict) -> dict:
    test = results["test"]
    system, (nifty, equal) = test["system"], test["benchmarks"].values()
    luck = test["random"]
    stopped = next((day(d) for d, e in test["limit_events"] if e == "hard_stop"), None)
    verdicts = []
    for row in results["verdicts"]:
        factor, on, off = list(row.values())[:3]
        role, why = ABOUT[factor]
        verdicts.append({"factor": factor, "role": role, "why": why, "custom": factor == "Insider buying",
                         "on": VERDICT_WORDS.get(on, on), "off": VERDICT_WORDS.get(off, off)})
    return {
        "hero": {"headline": f"It lost {pct(-system['return'])} on unseen data.",
                 "detail": f"{day(test['start'])} to {day(test['end'])}."
                           + (f" The hard stop ended trading on {stopped}." if stopped else "")
                           + " No clear evidence the scores are better than chance."},
        "tiles": [
            {"label": "This system", "value": signed(system["return"]), "note": "Unseen test, after costs"},
            {"label": "NIFTYBEES", "value": signed(nifty["return"]), "note": "Buy and hold, no costs"},
            {"label": "Equal-weight universe", "value": signed(equal["return"]), "note": "No costs"},
            {"label": "Worst drawdown", "value": pct(system["max_drawdown"]),
             "note": f"Trigger at {CFG.drawdown_limit:.0%}"},
            {"label": "Random runs beaten", "value": f"{luck['beaten']} of {luck['seeds']}",
             "note": "Same rules, random scores"},
            {"label": "Win rate", "value": pct(system["win_rate"]), "note": f"Across {system['trades']:.0f} trades"},
        ],
        "periods": [period(name, results[name]) for name in PERIOD_NAMES],
        "verdicts": verdicts,
        "rules": [{"rule": a, "setting": b} for a, b in rules()],
        "caveats": limits(results),
    }


def main():
    results = json.loads((REPORT_DIR / "results.json").read_text(encoding="utf-8"))
    OUTPUT.write_text(json.dumps(data(results), separators=(",", ":")), encoding="utf-8")
    print(f"{OUTPUT} ({OUTPUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
