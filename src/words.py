"""Turn the engine's reason codes and score strings into plain English."""
import re

from .config import Config

CFG = Config()

EXITS = {
    "stop": "Price fell to the stop-loss",
    "rank_dropped": f"Dropped out of the top {CFG.keep_rank} by score",
    "max_hold": f"Held {CFG.max_hold} sessions, the maximum",
    "hard_stop": f"Hard stop: account fell to {1 - CFG.drawdown_limit:.0%} of starting money",
    "drawdown_pause": f"{CFG.drawdown_limit:.0%} drawdown: everything sold, buying paused",
    "moved_to_BE": "Moved to the restricted BE series",
    "period_end": "Test period ended",
    "delisted": "Stopped trading (delisted or renamed)",
}

STAY_OUT = {
    "market_off": "Both foreign-money signals were off",
    "momentum_negative": "Price trend was not positive",
    "no_slot": "All open position slots were full",
    "cooldown": "Stopped out too recently",
    "limit_pause": "Buying was stopped by a loss limit",
}

PATTERN = re.compile(
    r"rank (\d+), score ([\d.]+) \(momentum=([\d.]+) volume=([\d.]+) delivery=([\d.]+) insider=([\d.]+)\); "
    r"foreign positioning (\d)/2 \(FPI (on|off), FII (on|off)\)")


def exit_reason(code: str) -> str:
    if code.startswith("event_break"):
        return "Price series broke (corporate event or data gap)"
    return EXITS.get(code, code)


def stay_out(code: str) -> str:
    return STAY_OUT.get(code, exit_reason(code))


def insider(score: float) -> str:
    return "net buying" if score > 0.5 else "net selling" if score < 0.5 else "neutral"


def explain(why: str) -> str:
    """Rank, four stock scores and the two foreign-money flags in words."""
    match = PATTERN.match(why)
    if not match:
        return why.replace("outside the universe today", "Not in today's stock list").split(";")[0]
    rank, score, momentum, volume, delivery, inside, on, fpi, fii = match.groups()
    return (f"Ranked {rank}, score {float(score):.2f}. Momentum {momentum}, volume {volume}, "
            f"delivery {delivery}, insider trades {insider(float(inside))}. "
            f"Foreign money {on} of 2 (flows {fpi}, futures {fii}).")
