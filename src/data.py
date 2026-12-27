"""Load the NSE panel and build the factors. Nothing here may use data after the decision date."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import DATA_DIR, Config

PRICE_COLUMNS = ["DATE", "SYMBOL", "SERIES", "SESS", "SEGMENT", "OPEN_ADJ", "HIGH_ADJ",
                 "LOW_ADJ", "CLOSE_ADJ", "QTY_ADJ", "DELIV_PER", "TURNOVER_MED60",
                 "RET_1D", "ELIGIBLE"]
INSIDER_GROUPS = ["PROMOTER", "DIRECTOR", "KMP", "RELATIVE"]
ANNOUNCED_EVENTS = {"DEMERGER", "RIGHTS", "SCHEME", "VERIFIED_ACTION", "VERIFIED_UNPRICEABLE"}


def load_prices(data_dir=DATA_DIR) -> pd.DataFrame:
    frames = [pd.read_parquet(p, columns=PRICE_COLUMNS)
              for p in sorted(data_dir.glob("prices_*.parquet"))]
    if not frames:
        raise FileNotFoundError(f"No prices_*.parquet in {data_dir}. See README.md.")
    return pd.concat(frames, ignore_index=True)


def add_stock_features(prices: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Momentum, volume surge, delivery change and ATR, never spanning a price break."""
    df = prices.sort_values(["SYMBOL", "DATE"], ignore_index=True)
    keys = [df["SYMBOL"], df["SEGMENT"]]
    by = df.groupby(keys, sort=False)
    short, base = cfg.short_window, cfg.base_window

    def rolling(series, window, stat, min_periods=None):
        r = series.groupby(keys, sort=False).rolling(window, min_periods=min_periods or window)
        return getattr(r, stat)().droplevel([0, 1]).sort_index()

    def lag(series, n):
        return series.groupby(keys, sort=False).shift(n)

    df["momentum"] = by["CLOSE_ADJ"].shift(cfg.momentum_skip) / by["CLOSE_ADJ"].shift(cfg.momentum_long) - 1
    df["volume"] = (rolling(df["QTY_ADJ"], short, "mean")
                    / lag(rolling(df["QTY_ADJ"], base, "median"), short))
    df["delivery"] = (rolling(df["DELIV_PER"], short, "mean", 3)
                      - lag(rolling(df["DELIV_PER"], base, "mean", 30), short))
    previous = by["CLOSE_ADJ"].shift(1)
    true_range = pd.concat([df["HIGH_ADJ"] - df["LOW_ADJ"],
                            (df["HIGH_ADJ"] - previous).abs(),
                            (df["LOW_ADJ"] - previous).abs()], axis=1).max(axis=1)
    df["atr_pct"] = rolling(true_range, cfg.atr_window, "mean") / df["CLOSE_ADJ"]
    df["span_ok"] = (df["SESS"] - by["SESS"].shift(cfg.momentum_long)) <= cfg.max_session_span
    return df


def clean_insider(raw: pd.DataFrame) -> pd.DataFrame:
    """Open-market trades by people who run the company, one row per real trade."""
    df = raw[(raw["CLASS"] == "MARKET") & raw["PERSON_GROUP"].isin(INSIDER_GROUPS)]
    df = df[(df["VALUE_FLAG"] != "unverified") & df["VALUE_CLEAN"].notna() & df["SIDE"].isin([1, -1])]
    contradiction = (((df["TXN_TYPE"] == "Buy") & (df["SIDE"] == -1))
                     | ((df["TXN_TYPE"] == "Sell") & (df["SIDE"] == 1)))
    df = df[~contradiction].copy()
    df["BROADCAST_DT"] = pd.to_datetime(df["BROADCAST_DT"], format="mixed").dt.normalize()
    df = df.sort_values("BROADCAST_DT").drop_duplicates(
        ["SYMBOL", "ACQUIRER", "TXN_FROM", "TXN_TO", "QUANTITY", "SIDE"], keep="first")
    df["signed"] = df["SIDE"] * df["VALUE_CLEAN"].abs()
    return df[["SYMBOL", "BROADCAST_DT", "signed"]]


def insider_scores(rows: pd.DataFrame, insider: pd.DataFrame, cfg: Config) -> np.ndarray:
    """1 = net buying in the window, 0 = net selling, 0.5 = nothing or balanced.

    The window is [t - insider_days, t): a filing made on day t is not yet usable.
    """
    scores = np.full(len(rows), 0.5)
    filings = {s: g for s, g in insider.groupby("SYMBOL", sort=False)}
    dates = rows["DATE"].to_numpy()
    window = np.timedelta64(cfg.insider_days, "D")
    for symbol, positions in rows.groupby("SYMBOL", sort=False).indices.items():
        g = filings.get(symbol)
        if g is None:
            continue
        when = g["BROADCAST_DT"].to_numpy()
        total = np.concatenate([[0.0], np.cumsum(g["signed"].to_numpy())])
        t = dates[positions]
        net = total[np.searchsorted(when, t, "left")] - total[np.searchsorted(when, t - window, "left")]
        scores[positions] = np.where(net > 0.5, 1.0, np.where(net < -0.5, 0.0, 0.5))
    return scores


def market_flags(dates: np.ndarray, fpi: pd.DataFrame, oi: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """FPI and FII switches, each built only from rows dated strictly before the decision date."""
    flows = fpi[(fpi["ASSET"] == "Equity") & (fpi["ROUTE"] == "Stock Exchange")]
    flows = flows.groupby(pd.to_datetime(flows["DATE"]))["NET_INR_CR"].sum().sort_index()
    fii = oi[oi["CLIENT_TYPE"] == "FII"]
    longs, shorts = fii["FUTURE_INDEX_LONG"], fii["FUTURE_INDEX_SHORT"]
    ratio = pd.Series((longs / (longs + shorts)).to_numpy(),
                      index=pd.to_datetime(fii["DATE"])).sort_index()

    fpi_on = flows.rolling(cfg.fpi_window).sum() > 0
    fii_on = ratio > ratio.rolling(cfg.fii_window).mean()

    def before(signal):
        i = np.searchsorted(signal.index.to_numpy(), dates, "left") - 1
        return np.where(i >= 0, signal.to_numpy()[np.maximum(i, 0)], False)

    return pd.DataFrame({"fpi": before(fpi_on), "fii": before(fii_on)}, index=dates)


@dataclass
class Panel:
    """Dates x symbols matrices, the only thing the engine reads."""
    dates: np.ndarray
    symbols: np.ndarray
    values: dict
    flags: pd.DataFrame
    events: dict


def build_panel(features: pd.DataFrame, insider: pd.DataFrame, flags_source, events: pd.DataFrame,
                cfg: Config) -> Panel:
    df = features.copy()
    eligible = df["ELIGIBLE"] & (df["SERIES"] == "EQ")
    turnover_rank = df["TURNOVER_MED60"].where(eligible).groupby(df["DATE"]).rank(ascending=False, method="first")
    complete = df[["momentum", "volume", "delivery", "atr_pct"]].notna().all(axis=1) & df["span_ok"]
    df["universe"] = (turnover_rank <= cfg.universe_size) & complete

    members = df.loc[df["universe"]]
    for name in ("momentum", "volume", "delivery"):
        df[f"{name}_score"] = members.groupby("DATE")[name].rank(pct=True)
    df["insider_score"] = np.nan
    df.loc[df["universe"], "insider_score"] = insider_scores(members, insider, cfg)
    df["is_be"] = df["SERIES"] == "BE"

    dates = np.sort(df["DATE"].unique())
    symbols = np.sort(df["SYMBOL"].unique().astype(str))
    di = np.searchsorted(dates, df["DATE"].to_numpy())
    si = np.searchsorted(symbols, df["SYMBOL"].to_numpy().astype(str))

    columns = {"open": "OPEN_ADJ", "high": "HIGH_ADJ", "low": "LOW_ADJ", "close": "CLOSE_ADJ",
               "segment": "SEGMENT", "ret": "RET_1D", "atr_pct": "atr_pct", "momentum": "momentum",
               "momentum_score": "momentum_score", "volume_score": "volume_score",
               "delivery_score": "delivery_score", "insider_score": "insider_score"}
    values = {}
    for name, column in columns.items():
        matrix = np.full((len(dates), len(symbols)), np.nan)
        matrix[di, si] = df[column].to_numpy(dtype=float)
        values[name] = matrix
    for name in ("universe", "is_be"):
        matrix = np.zeros((len(dates), len(symbols)), dtype=bool)
        matrix[di, si] = df[name].to_numpy()
        values[name] = matrix

    index = {s: i for i, s in enumerate(symbols)}
    event_map = {}
    for symbol, date, kind in zip(events["SYMBOL"], pd.to_datetime(events["DATE"]), events["KIND"]):
        j = index.get(symbol)
        i = np.searchsorted(dates, date.to_datetime64())
        if j is not None and i < len(dates):
            event_map[(j, int(i))] = kind

    return Panel(dates, symbols, values, market_flags(dates, *flags_source, cfg), event_map)


def load_panel(cfg: Config = Config(), data_dir=DATA_DIR) -> Panel:
    features = add_stock_features(load_prices(data_dir), cfg)
    insider = clean_insider(pd.read_csv(data_dir / "insider_trades.csv", low_memory=False))
    flags_source = (pd.read_csv(data_dir / "fpi_daily_nsdl.csv"),
                    pd.read_csv(data_dir / "fo_participant_oi.csv"))
    events = pd.read_csv(data_dir / "price_events.csv")
    return build_panel(features, insider, flags_source, events, cfg)
