"""Write public/index.html, one self-contained page built from the files in reports/.

    python -m src.dashboard
"""
import json
from html import escape

import pandas as pd

from .charts import chart, legend
from .config import REPORT_DIR, ROOT, Config
from .words import exit_reason, explain, stay_out

CFG = Config()
OUTPUT = ROOT / "public" / "index.html"
PERIOD_NAMES = {"test": "Unseen test", "validation": "Validation", "development": "Development"}
STYLES = ["sys", "nifty", "equal"]
FACTORS = [("Momentum", "No momentum"), ("Volume surge", "No volume"), ("Delivery %", "No delivery"),
           ("Insider buying", "No insider"), ("Foreign positioning", "No foreign positioning")]
ACTIONS = ["BUY", "STAY OUT", "HOLD", "SELL"]


def pct(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}%}"


def signed(x: float) -> str:
    return f"{x:+.1%}"


def day(text: str) -> str:
    return f"{pd.Timestamp(text):%d %b %Y}".lstrip("0")


def table(head: list[str], rows: list[list], scroll: bool = False) -> str:
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    head_row = "".join(f"<th>{h}</th>" for h in head)
    return (f'<div class="table{" tall" if scroll else ""}"><table><thead><tr>{head_row}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def fold(title: str, content: str) -> str:
    return f"<details><summary>{title}</summary>{content}</details>"


def curves(name: str) -> str:
    equity = pd.read_csv(REPORT_DIR / f"equity_{name}.csv", index_col="date", parse_dates=True)
    money = equity * CFG.capital / 100_000
    falls = -(1 - equity[["System"]] / equity[["System"]].cummax().clip(lower=1.0))
    names = list(equity.columns)
    return (f"<h3>Value of Rs {CFG.capital / 100_000:.0f} lakh</h3>{legend(names, STYLES)}"
            + chart(money, STYLES, "Account value against both benchmarks",
                    lambda v, d=1: f"{v:.{d}f}L")
            + "<h3>Drawdown: fall from the highest value so far</h3>"
            + chart(falls, ["sys"], "System drawdown with the drawdown limit",
                    pct, (-CFG.drawdown_limit, f"{CFG.drawdown_limit:.0%} limit")))


def summary(result: dict) -> str:
    rows = [["<b>This system</b>", result["system"]]] + [[k, v] for k, v in result["benchmarks"].items()]
    return table(["", "Return", "Per year", "Worst drawdown"],
                 [[n, signed(s["return"]), signed(s["annual"]), pct(s["max_drawdown"])] for n, s in rows])


def targets(result: dict) -> str:
    s, events = result["system"], dict((e, d) for d, e in result["limit_events"])
    met = round(s["months_at_target"] * s["months"])
    hard = f"Hit on {day(events['hard_stop'])}; no trading after" if "hard_stop" in events else "Not hit"
    pause = f"; paused {day(events['drawdown_pause'])}" if "drawdown_pause" in events else ""
    rows = [
        [f"Profit {CFG.monthly_target:.0%} a month", f"Met in {met} of {s['months']:.0f} months"],
        [f"Lose at most {CFG.risk_per_trade:.0%} per trade",
         f"{s['over_limit']:.0f} of {s['trades']:.0f} trades lost more; worst {pct(s['worst_loss'], 2)}"],
        [f"{CFG.drawdown_limit:.0%} drawdown trigger",
         f"Drawdown reached {pct(s['max_drawdown'])}{pause}"],
        [f"Hard stop at {1 - CFG.drawdown_limit:.0%} of starting money", hard],
        ["Win rate", f"{pct(s['win_rate'])} of {s['trades']:.0f} trades"],
        ["Average win / loss", f"{signed(s['avg_win'])} / {signed(s['avg_loss'])}"],
        ["Trading costs paid", f"Rs {s['costs']:,.0f}"],
    ]
    return table(["Target or limit", "Result"], rows)


def profit(result: dict) -> str:
    years = table(["Year", "Profit (Rs)", "Return"], [list(r.values()) for r in result["years"]])
    months = table(["Month", "Profit (Rs)", "Return", "Target met"],
                   [list(r.values()) for r in result["months"]], scroll=True)
    return years + fold("Profit by month", months)


def ablations(result: dict) -> str:
    rows_by_run = result["ablations"]

    def cells(run):
        s = rows_by_run[run]
        return [signed(s["return"]), pct(s["max_drawdown"]), f"{s['trades']:.0f}"]

    head = ["Run", "Return", "Drawdown", "Trades", "Return, limits off", "Drawdown, off", "Trades, off"]
    runs = [("All five factors", "Full system")] + [(f"Without {f.lower()}", r) for f, r in FACTORS]
    main = table(head, [[label] + cells(run) + cells(f"{run}, limits off") for label, run in runs])
    extra = [k for k in rows_by_run
             if not k.endswith(", limits off") and k not in [r for _, r in runs]]
    others = table(["Other run", "Return", "Drawdown", "Trades"], [[k.rstrip("*")] + cells(k) for k in extra])
    luck = result["random"]
    note = (f"<p>Same rules with random scores ({luck['seeds']} tries): median {signed(luck['median'])}, "
            f"from {signed(luck['min'])} to {signed(luck['max'])}. "
            f"<b>The real score beat {luck['beaten']} of {luck['seeds']}.</b></p>")
    return main + note + fold("Other runs (the FPI-only and FII-only rows are confounded by slot count)", others)


def trade_rows(data: pd.DataFrame) -> str:
    rows = [[f"<b>{escape(t['symbol'])}</b><br>{day(t['entry_date'])} to {day(t['exit_date'])}",
             f"{signed(t['return'])}<br>Rs {t['pnl']:,.0f}",
             explain(t["entry_reason"]), exit_reason(t["exit_reason"])]
            for t in data.to_dict("records")]
    return table(["Stock and dates", "Result", "Why bought", "Why sold"], rows, scroll=True)


def trades(name: str) -> str:
    data = pd.read_csv(REPORT_DIR / f"trades_{name}.csv")
    over = data[data.loss_of_equity > CFG.risk_per_trade].sort_values("loss_of_equity", ascending=False)
    rows = [[t["symbol"], day(t["exit_date"]), pct(t["loss_of_equity"], 2), signed(t["return"]),
             exit_reason(t["exit_reason"])] for t in over.to_dict("records")]
    return (f"<h3>Trades that lost more than {CFG.risk_per_trade:.0%} of the account</h3>"
            f"<p>The stop-loss sells at the next available price, so a price that jumps past it loses more.</p>"
            + table(["Stock", "Sold", "Loss of account", "Stock move", "Why sold"], rows)
            + fold(f"All {len(data)} trades with reasons", trade_rows(data)))


def decisions(name: str) -> str:
    data = pd.read_csv(REPORT_DIR / f"decisions_{name}.csv").fillna("")
    kinds = data.groupby("date").action.nunique()
    date = kinds[kinds == kinds.max()].index[-1]
    today = data[data.date == date]
    picked = pd.concat([today[today.action == a].head(4) for a in ACTIONS])
    rows = []
    for _, d in picked.iterrows():
        reason = stay_out(d.stay_out_reason) + ". " if d.stay_out_reason else ""
        rows.append([f"<b>{d.action}</b>", escape(d.symbol), reason + explain(d.why)])
    counts = ", ".join(f"{(today.action == a).sum()} {a}" for a in ACTIONS)
    return (f"<h3>One day of decisions: {day(date)}</h3><p>Made at the close, filled at the next open. "
            f"That day: {counts}. Up to four of each are shown. "
            "Factor scores rank a stock against the others that day (0 to 1), so a high momentum score can "
            "still mean a falling price.</p>"
            + table(["Decision", "Stock", "Reason"], rows))


def period(name: str, result: dict) -> str:
    return (f'<section class="period" id="{name}"><h2>{PERIOD_NAMES[name]}: {day(result["start"])} to '
            f'{day(result["end"])}</h2>' + summary(result) + curves(name)
            + "<h3>Results against targets</h3>" + targets(result)
            + "<h3>Profit by period</h3>" + profit(result)
            + "<h3>Did each factor help? Remove one and rerun</h3>" + ablations(result)
            + decisions(name) + trades(name) + "</section>")


def verdict(results: dict) -> str:
    test = results["test"]
    system, (nifty, equal) = test["system"], test["benchmarks"].values()
    stopped = next((day(d) for d, e in test["limit_events"] if e == "hard_stop"), None)
    halt = f" The hard stop ended trading on {stopped}." if stopped else ""
    luck = test["random"]
    return (f'<h1>It lost {pct(-system["return"])} on unseen data.</h1>'
            f"<p class=\"lead\">{day(test['start'])} to {day(test['end'])}. NIFTYBEES returned "
            f"{signed(nifty['return'])} and an equal-weight basket {signed(equal['return'])} over the same days, "
            f"both without costs.{halt} Its scores beat {luck['beaten']} of {luck['seeds']} random-score runs.</p>")


def factor_verdicts(results: dict) -> str:
    rows = results["verdicts"]
    robust = [r["Factor"] for r in rows if r["Helped, limits on"] == r["Helped, limits off"] == "yes"]
    only_on = [r["Factor"] for r in rows
               if r["Helped, limits on"] == "yes" and r["Helped, limits off"] != "yes"]
    text = f"{', '.join(robust)} passed both ways." if robust else "No factor passes robustly."
    if only_on:
        text += f" {', '.join(only_on)} helped with loss limits on only."
    return (f"<h2>Factor verdicts</h2><p><b>{text}</b> A factor helped only if removing it lowered return "
            "without reducing drawdown, in both validation and the unseen test.</p>"
            + table(["Factor", "Helped, limits on", "Helped, limits off"], [list(r.values()) for r in rows]))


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
    return "<h2>Rules and risk limits</h2>" + table(["Rule", "Setting"], rows)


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
    return "<h2>Read before trusting these numbers</h2><ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


STYLE = """
:root{--ink:#14171a;--soft:#5b636b;--line:#e3e6e9;--accent:#1d4ed8}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:920px;margin:auto;padding:32px 16px 64px}
h1{font-size:clamp(28px,6vw,44px);line-height:1.15;margin:0 0 12px}
h2{font-size:22px;margin:48px 0 12px}
h3{font-size:17px;margin:32px 0 8px}
.lead{font-size:18px;color:var(--soft);margin:0}
nav{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-top:32px}
nav button{font:inherit;background:none;border:0;border-bottom:3px solid transparent;padding:10px;color:var(--soft);cursor:pointer}
nav button[aria-pressed=true]{color:var(--accent);border-color:var(--accent)}
.table{overflow-x:auto;margin:8px 0}
.tall{max-height:460px;overflow:auto}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:left;vertical-align:top;padding:7px 12px 7px 0;border-bottom:1px solid var(--line)}
th{color:var(--soft);font-weight:600;background:#fff;position:sticky;top:0}
summary{cursor:pointer;color:var(--accent);margin:10px 0}
.chart{display:grid;grid-template-columns:44px minmax(0,1fr);margin:8px 0;font-size:12px;color:var(--soft)}
.y,.plot{position:relative;height:260px}
.y span{position:absolute;right:8px;transform:translateY(-50%)}
.x{grid-column:2;display:flex;justify-content:space-between;padding-top:6px}
.plot svg{width:100%;height:100%;overflow:visible;display:block}
.plot em{position:absolute;right:0;transform:translateY(-120%);font-style:normal;color:var(--ink)}
.cross,.tip{position:absolute;display:none;pointer-events:none}
.cross{top:0;bottom:0;border-left:1px solid var(--soft)}
.tip{top:0;background:#fff;border:1px solid var(--line);padding:6px 8px;color:var(--ink);white-space:nowrap}
svg polyline,svg path{fill:none;vector-effect:non-scaling-stroke}
.grid{stroke:var(--line)}
.limit{stroke:var(--ink);stroke-dasharray:6 4}
.sys{stroke:var(--accent);stroke-width:2.2}
.nifty{stroke:#4b5258;stroke-width:1.4}
.equal{stroke:#8a929a;stroke-width:1.4;stroke-dasharray:5 3}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px;margin:4px 0}
.legend svg{width:24px;height:8px;margin-right:6px}
footer{margin-top:48px;border-top:1px solid var(--line);padding-top:12px;font-size:13px;color:var(--soft)}
a{color:var(--accent)}
"""

SCRIPT = """
const sections=[...document.querySelectorAll('.period')],buttons=[...document.querySelectorAll('nav button')];
function show(id){sections.forEach(s=>s.hidden=s.id!==id);buttons.forEach(b=>b.setAttribute('aria-pressed',b.dataset.id===id))}
buttons.forEach(b=>b.onclick=()=>show(b.dataset.id));show('test');
document.querySelectorAll('.chart').forEach(c=>{
const data=JSON.parse(c.querySelector('script').textContent),plot=c.querySelector('.plot'),
cross=c.querySelector('.cross'),tip=c.querySelector('.tip');
plot.onpointermove=e=>{const box=plot.getBoundingClientRect(),
f=Math.min(1,Math.max(0,(e.clientX-box.left)/box.width)),i=Math.round(f*(data.d.length-1));
cross.style.display=tip.style.display='block';cross.style.left=f*100+'%';
tip.innerHTML='<b>'+data.d[i]+'</b>'+data.s.map(s=>'<br>'+s[0].replace(' (no costs)','')+': '+s[1][i]).join('');
tip.style.left=f<.5?f*100+2+'%':'auto';tip.style.right=f<.5?'auto':(1-f)*100+2+'%'};
plot.onpointerleave=()=>cross.style.display=tip.style.display='none'});
"""

CREDIT = ('<footer><p><a href="reel.mp4">Watch the 42-second reel</a> | <a href="demo.mp4">Watch the demo</a> | <a href="PROPOSAL.pdf">Read the one-page proposal</a></p>'
          'Data: <a href="https://www.kaggle.com/datasets/timontunes/nse-india-adjusted-equity-panel">'
          "NSE India Adjusted Equity Panel</a> by timontunes, CC BY-NC 4.0 (non-commercial). "
          "Historical simulation only, no real money. Not investment advice.</footer>")


def page(results: dict) -> str:
    nav = "".join(f'<button data-id="{k}">{v}</button>' for k, v in PERIOD_NAMES.items())
    body = (verdict(results) + f"<nav>{nav}</nav>"
            + "".join(period(name, results[name]) for name in PERIOD_NAMES)
            + factor_verdicts(results) + rules() + limits(results) + CREDIT)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>5-factor trading system: backtest</title><style>{STYLE}</style></head>"
            f"<body><main>{body}</main><script>{SCRIPT}</script></body></html>")


def main():
    results = json.loads((REPORT_DIR / "results.json").read_text(encoding="utf-8"))
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page(results), encoding="utf-8")
    print(f"{OUTPUT} ({OUTPUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
