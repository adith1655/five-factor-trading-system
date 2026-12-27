"""Decision engine and day-by-day backtest.

Each session runs in the order: open fills, intraday stops, close (mark, limits, decisions).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import Config
from .data import ANNOUNCED_EVENTS, Panel

FACTORS = ("momentum", "volume", "delivery", "insider")


def scores_and_ranks(panel: Panel, cfg: Config, seed: int | None = None):
    """Weighted score and its rank (1 = best) inside each day's universe.

    A seed replaces the score with random numbers, to test whether the factors beat chance.
    """
    v = panel.values
    universe = v["universe"]
    if seed is None:
        total = sum(cfg.weights.values())
        score = sum(np.nan_to_num(v[f"{n}_score"]) * w for n, w in cfg.weights.items()) / total
    else:
        score = np.random.default_rng(seed).random(universe.shape)
    rank = np.full(universe.shape, np.inf)
    momentum = np.nan_to_num(v["momentum"])
    for t in range(len(panel.dates)):
        members = np.flatnonzero(universe[t])
        order = members[np.lexsort((members, -momentum[t, members], -score[t, members]))]
        rank[t, order] = np.arange(1, len(order) + 1)
    return score, rank


@dataclass
class Position:
    symbol: int
    qty: float
    entry_price: float
    entry_day: int
    stop: float
    segment: float
    last_close: float
    cost: float
    equity_at_signal: float
    reason: str
    sessions: int = 0
    missed: int = 0
    exit_reason: str | None = None


def max_slots(panel: Panel, t: int, cfg: Config) -> int:
    fpi, fii = bool(panel.flags["fpi"].iat[t]), bool(panel.flags["fii"].iat[t])
    if cfg.market_mode == "off":
        return cfg.max_positions
    if cfg.market_mode == "fpi":
        return cfg.max_positions * fpi
    if cfg.market_mode == "fii":
        return cfg.max_positions * fii
    return cfg.slots_per_flag * (fpi + fii)


def position_value(equity: float, cash: float, stop_distance: float, cfg: Config) -> float:
    """Rupees to buy so that a stop filled at its level loses about risk_per_trade of equity."""
    weight = min(cfg.risk_per_trade / (stop_distance + cfg.stop_cost_allowance), cfg.max_weight)
    buy_charges = cfg.stt + cfg.exchange_fees + cfg.stamp_duty_buy
    value = min(equity * weight, cash / (1 + buy_charges))
    return value if value >= cfg.min_weight * equity else 0.0


class Backtest:
    def __init__(self, panel: Panel, cfg: Config, start: str, end: str, seed: int | None = None):
        self.panel, self.cfg = panel, cfg
        self.score, self.rank = scores_and_ranks(panel, cfg, seed)
        self.days = np.flatnonzero((panel.dates >= np.datetime64(start)) & (panel.dates <= np.datetime64(end)))
        self.cash = self.equity = self.peak = cfg.capital
        self.positions: dict[int, Position] = {}
        self.orders: list[tuple] = []
        self.stopped_on: dict[int, int] = {}
        self.pause_left, self.halted = 0, False
        self.costs = 0.0
        self.trades, self.curve, self.decisions, self.limit_events = [], [], [], []

    def run(self) -> "Backtest":
        for t in self.days:
            t = int(t)
            self._open(t)
            self._intraday(t)
            self._close(t)
            if t == self.days[-1]:
                for j in list(self.positions):
                    self._sell(t, j, self.positions[j].last_close, "period_end")
                self.equity = self.cash
            exposure = sum(p.qty * p.last_close for p in self.positions.values())
            self.curve.append((self.panel.dates[t], self.equity, exposure / self.equity))
        return self

    def _bar(self, t, j):
        v = self.panel.values
        return v["open"][t, j], v["high"][t, j], v["low"][t, j], v["close"][t, j]

    def _sell(self, t, j, raw_price, reason):
        cfg, p = self.cfg, self.positions.pop(j)
        price = raw_price * (1 - cfg.slippage)
        value = p.qty * price
        charges = value * (cfg.stt + cfg.exchange_fees) + cfg.dp_charge_sell
        self.cash += value - charges
        self.costs += charges + p.qty * raw_price * cfg.slippage
        if reason == "stop":
            self.stopped_on[j] = t
        pnl = value - charges - p.cost
        self.trades.append({
            "symbol": self.panel.symbols[j], "entry_date": self.panel.dates[p.entry_day],
            "exit_date": self.panel.dates[t], "entry_price": p.entry_price, "exit_price": price,
            "qty": p.qty, "pnl": pnl, "return": pnl / p.cost,
            "loss_of_equity": max(0.0, -pnl) / p.equity_at_signal,
            "sessions": p.sessions, "entry_reason": p.reason, "exit_reason": reason})

    def _open(self, t):
        cfg = self.cfg
        for j, p in list(self.positions.items()):
            o, h, l, c = self._bar(t, j)
            if np.isnan(c):
                p.missed += 1
                if p.missed >= cfg.delist_after:
                    self._sell(t, j, p.last_close * cfg.delist_recovery, "delisted")
                continue
            p.missed = 0
            if self.panel.values["segment"][t, j] != p.segment:
                kind = self.panel.events.get((j, t), "UNMATCHED")
                price = p.last_close if kind in ANNOUNCED_EVENTS else o
                self._sell(t, j, price, f"event_break:{kind}")
                continue
            if o <= p.stop:
                p.exit_reason = "stop"
            if p.exit_reason and not (h == l and c < p.last_close):
                self._sell(t, j, o, p.exit_reason)

        orders, self.orders = self.orders, []
        v = self.panel.values
        for j, stop_distance, segment, equity, previous_close, reason in orders:
            o, h, l, c = self._bar(t, j)
            locked_up = h == l and c > previous_close
            if np.isnan(c) or locked_up or v["segment"][t, j] != segment or len(self.positions) >= cfg.max_positions:
                continue
            value = position_value(equity, self.cash, stop_distance, cfg)
            if value == 0:
                continue
            price = o * (1 + cfg.slippage)
            qty = value / price
            charges = value * (cfg.stt + cfg.exchange_fees + cfg.stamp_duty_buy)
            self.cash -= value + charges
            self.costs += charges + qty * o * cfg.slippage
            self.positions[j] = Position(j, qty, price, t, price * (1 - stop_distance), segment,
                                         previous_close, value + charges, equity, reason)

    def _intraday(self, t):
        for j, p in list(self.positions.items()):
            o, h, l, c = self._bar(t, j)
            if np.isnan(c) or not l <= p.stop:
                continue
            if h == l and c < p.last_close:
                p.exit_reason = "stop"
            else:
                self._sell(t, j, min(o, p.stop), "stop")

    def _close(self, t):
        for j, p in self.positions.items():
            close = self.panel.values["close"][t, j]
            p.sessions += 1
            if not np.isnan(close):
                p.last_close = close
        self.equity = self.cash + sum(p.qty * p.last_close for p in self.positions.values())
        self._check_limits(t)
        self._decide_sells(t)
        self._log_holdings(t)
        self._decide_buys(t)

    def _check_limits(self, t):
        cfg = self.cfg
        if not cfg.limits_on or self.halted:
            return
        date = self.panel.dates[t]
        if self.equity <= (1 - cfg.drawdown_limit) * cfg.capital:
            self.halted = True
            self.limit_events.append((date, "hard_stop"))
            for p in self.positions.values():
                p.exit_reason = "hard_stop"
        elif self.pause_left:
            self.pause_left -= 1
            if not self.pause_left:
                self.peak = self.equity
        elif self.equity <= (1 - cfg.drawdown_limit) * self.peak:
            self.pause_left = cfg.pause_sessions
            self.limit_events.append((date, "drawdown_pause"))
            for p in self.positions.values():
                p.exit_reason = "drawdown_pause"
        else:
            self.peak = max(self.peak, self.equity)

    def _decide_sells(self, t):
        cfg, v = self.cfg, self.panel.values
        for j, p in self.positions.items():
            if p.exit_reason:
                continue
            if v["is_be"][t, j]:
                p.exit_reason = "moved_to_BE"
            elif p.sessions >= cfg.max_hold:
                p.exit_reason = "max_hold"
            elif p.sessions >= cfg.min_hold and self.rank[t, j] > cfg.keep_rank:
                p.exit_reason = "rank_dropped"

    def _log_holdings(self, t):
        for j, p in self.positions.items():
            self.decisions.append((self.panel.dates[t], self.panel.symbols[j],
                                   "SELL" if p.exit_reason else "HOLD", p.exit_reason or "", self.explain(t, j)))

    def _decide_buys(self, t):
        cfg, v = self.cfg, self.panel.values
        slots = max_slots(self.panel, t, cfg)
        free = slots - sum(p.exit_reason is None for p in self.positions.values())
        top = np.flatnonzero(self.rank[t] <= cfg.buy_rank)
        for j in top[np.argsort(self.rank[t, top])]:
            j = int(j)
            if j in self.positions:
                continue
            if self.halted or self.pause_left:
                why = "limit_pause"
            elif slots == 0:
                why = "market_off"
            elif not v["momentum"][t, j] > 0:
                why = "momentum_negative"
            elif j in self.stopped_on and t - self.stopped_on[j] < cfg.cooldown:
                why = "cooldown"
            elif free <= 0:
                why = "no_slot"
            else:
                why = None
            reason = self.explain(t, j)
            self.decisions.append((self.panel.dates[t], self.panel.symbols[j],
                                   "STAY OUT" if why else "BUY", why or "", reason))
            if why is None:
                free -= 1
                distance = float(np.clip(cfg.atr_multiple * v["atr_pct"][t, j], cfg.min_stop, cfg.max_stop))
                self.orders.append((j, distance, v["segment"][t, j], self.equity, v["close"][t, j], reason))

    def explain(self, t, j) -> str:
        v, flags = self.panel.values, self.panel.flags
        fpi, fii = bool(flags["fpi"].iat[t]), bool(flags["fii"].iat[t])
        foreign = (f"foreign positioning {fpi + fii}/2 "
                   f"(FPI {'on' if fpi else 'off'}, FII {'on' if fii else 'off'})")
        if not v["universe"][t, j]:
            return f"outside the universe today; {foreign}"
        parts = " ".join(f"{n}={v[f'{n}_score'][t, j]:.2f}" for n in FACTORS)
        return f"rank {self.rank[t, j]:.0f}, score {self.score[t, j]:.3f} ({parts}); {foreign}"

    def equity_curve(self) -> pd.DataFrame:
        return pd.DataFrame(self.curve, columns=["date", "equity", "exposure"]).set_index("date")
