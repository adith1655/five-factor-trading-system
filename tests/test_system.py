"""Small synthetic-data tests. They do not need the downloaded files."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src.config import Config
from src.data import add_stock_features, build_panel, clean_insider, insider_scores, market_flags
from src.engine import Backtest, position_value

CFG = replace(Config(), momentum_long=20, base_window=30, max_session_span=25, atr_window=10,
              fpi_window=3, fii_window=5, market_mode="off")


def make_prices(days=120, symbols=8, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2024-01-01", periods=days)
    frames = []
    for k in range(symbols):
        close = 100 * np.cumprod(1 + rng.normal(0.004, 0.02, days))
        open_ = close * (1 + rng.normal(0, 0.005, days))
        frames.append(pd.DataFrame({
            "DATE": dates, "SYMBOL": f"S{k}", "SERIES": "EQ", "SESS": np.arange(days), "SEGMENT": 0,
            "OPEN_ADJ": open_, "HIGH_ADJ": np.maximum(open_, close) * 1.01,
            "LOW_ADJ": np.minimum(open_, close) * 0.99, "CLOSE_ADJ": close,
            "QTY_ADJ": rng.integers(1000, 5000, days), "DELIV_PER": rng.uniform(20, 70, days),
            "TURNOVER_MED60": 10.0 + k, "RET_1D": pd.Series(close).pct_change(), "ELIGIBLE": True}))
    return pd.concat(frames, ignore_index=True)


def make_panel(prices, cfg=CFG):
    insider = pd.DataFrame({"SYMBOL": [], "BROADCAST_DT": pd.to_datetime([]), "signed": []})
    fpi = pd.DataFrame({"DATE": ["2024-01-01"], "ASSET": ["Equity"], "ROUTE": ["Stock Exchange"], "NET_INR_CR": [1.0]})
    oi = pd.DataFrame({"DATE": ["2024-01-01"], "CLIENT_TYPE": ["FII"], "FUTURE_INDEX_LONG": [1], "FUTURE_INDEX_SHORT": [1]})
    events = pd.DataFrame({"SYMBOL": [], "DATE": [], "KIND": []})
    return build_panel(add_stock_features(prices, cfg), insider, (fpi, oi), events, cfg)


def test_no_look_ahead():
    prices = make_prices()
    cut = prices["DATE"].sort_values().unique()[89]
    full = Backtest(make_panel(prices), CFG, "2024-01-01", "2024-12-31").run()
    short = Backtest(make_panel(prices[prices["DATE"] <= cut]), CFG, "2024-01-01", "2024-12-31").run()
    up_to_cut = [d for d in full.decisions if d[0] <= cut]
    assert up_to_cut and up_to_cut == short.decisions


def test_cash_reconciles_with_trades():
    run = Backtest(make_panel(make_prices()), CFG, "2024-01-01", "2024-12-31").run()
    assert run.trades and not run.positions
    assert run.cash == pytest.approx(CFG.capital + sum(t["pnl"] for t in run.trades))


def test_stop_loss_is_about_one_percent_of_equity():
    cfg = Config()
    equity, distance = 1_000_000, 0.10
    value = position_value(equity, equity, distance, cfg)
    entry = 100 * (1 + cfg.slippage)
    exit_ = entry * (1 - distance) * (1 - cfg.slippage)
    loss = value * (1 - exit_ / entry) + value * 0.0024 + cfg.dp_charge_sell
    assert 0.008 * equity < loss <= 0.0101 * equity


def test_position_is_capped_and_tiny_orders_are_skipped():
    cfg = Config()
    assert position_value(1_000_000, 1_000_000, 0.05, cfg) == pytest.approx(100_000)
    assert position_value(1_000_000, 5_000, 0.05, cfg) == 0


def test_stop_exits_when_price_gaps_down():
    prices = make_prices()
    panel = make_panel(prices)
    first = Backtest(panel, CFG, "2024-01-01", "2024-12-31").run().trades[0]
    j = list(panel.symbols).index(first["symbol"])
    i = int(np.searchsorted(panel.dates, first["entry_date"])) + 1
    for name in ("open", "high", "low", "close"):
        panel.values[name][i, j] *= 0.5
    again = Backtest(panel, CFG, "2024-01-01", "2024-12-31").run().trades
    hit = next(t for t in again if t["symbol"] == first["symbol"] and t["entry_date"] == first["entry_date"])
    assert hit["exit_reason"] == "stop" and hit["exit_date"] == panel.dates[i]
    assert hit["loss_of_equity"] > CFG.risk_per_trade


def test_insider_filter_and_window():
    base = {"SYMBOL": "A", "CLASS": "MARKET", "PERSON_GROUP": "PROMOTER", "VALUE_FLAG": "ok", "VALUE_CLEAN": 100.0,
            "SIDE": 1, "TXN_TYPE": "Buy", "BROADCAST_DT": "2024-03-01", "ACQUIRER": "x", "TXN_FROM": "a",
            "TXN_TO": "b", "QUANTITY": 1}
    raw = pd.DataFrame([base, base, {**base, "CLASS": "PLEDGE", "QUANTITY": 2},
                        {**base, "PERSON_GROUP": "EMPLOYEE", "QUANTITY": 3}])
    clean = clean_insider(raw)
    assert len(clean) == 1
    rows = pd.DataFrame({"SYMBOL": "A", "DATE": pd.to_datetime(["2024-03-01", "2024-03-02", "2024-07-01"])})
    assert list(insider_scores(rows, clean, Config())) == [0.5, 1.0, 0.5]


def test_market_flags_ignore_same_day_rows():
    days = ["2024-01-01", "2024-01-02", "2024-01-03"]
    fpi = pd.DataFrame({"DATE": days, "ASSET": "Equity", "ROUTE": "Stock Exchange", "NET_INR_CR": [-1.0, -1.0, 100.0]})
    oi = pd.DataFrame({"DATE": days, "CLIENT_TYPE": "FII", "FUTURE_INDEX_LONG": [1, 1, 9], "FUTURE_INDEX_SHORT": [9, 9, 1]})
    cfg = replace(Config(), fpi_window=2, fii_window=2)
    flags = market_flags(pd.to_datetime(["2024-01-03", "2024-01-04"]).to_numpy(), fpi, oi, cfg)
    assert list(flags["fpi"]) == [False, True]
    assert list(flags["fii"]) == [False, True]
