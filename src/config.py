"""Every number in docs/DESIGN.md. Change behaviour here, not in the engine."""
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "nse-panel"
REPORT_DIR = ROOT / "reports"

PERIODS = {
    "development": ("2021-08-01", "2023-12-31"),
    "validation": ("2024-01-01", "2024-12-31"),
    "test": ("2025-01-01", "2026-10-13"),
}


@dataclass(frozen=True)
class Config:
    capital: float = 1_000_000.0

    universe_size: int = 500
    momentum_long: int = 126
    momentum_skip: int = 5
    max_session_span: int = 140
    short_window: int = 5
    base_window: int = 60
    insider_days: int = 90
    weights: dict = field(default_factory=lambda: {
        "momentum": 0.40, "volume": 0.20, "delivery": 0.20, "insider": 0.20})

    fpi_window: int = 10
    fii_window: int = 20
    market_mode: str = "both"
    slots_per_flag: int = 5

    buy_rank: int = 20
    keep_rank: int = 50
    min_hold: int = 5
    max_hold: int = 20
    cooldown: int = 5

    atr_window: int = 20
    atr_multiple: float = 2.5
    min_stop: float = 0.05
    max_stop: float = 0.15
    risk_per_trade: float = 0.01
    max_weight: float = 0.10
    min_weight: float = 0.02
    max_positions: int = 10

    limits_on: bool = True
    drawdown_limit: float = 0.10
    pause_sessions: int = 20
    monthly_target: float = 0.02

    delist_after: int = 20
    delist_recovery: float = 0.70

    slippage: float = 0.0015
    stt: float = 0.001
    exchange_fees: float = 0.000037
    stamp_duty_buy: float = 0.00015
    dp_charge_sell: float = 15.34

    @property
    def stop_cost_allowance(self) -> float:
        """Round-trip slippage plus charges, added to the stop distance when sizing."""
        return 2 * self.slippage + 0.003
