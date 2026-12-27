"""Run the backtest report, or show the decisions for one day.

    python run.py                      full report for all three periods
    python run.py --demo 2023-06-30    decisions and reasons on one date
"""
import argparse

import numpy as np

from src.config import PERIODS, Config
from src.data import load_panel
from src.engine import Backtest
from src.report import write_report


def demo(panel, cfg, date):
    period = next((p for p, (a, b) in PERIODS.items() if a <= date <= b), None)
    if period is None:
        raise SystemExit(f"{date} is outside the backtest periods")
    run = Backtest(panel, cfg, PERIODS[period][0], date).run()
    days = [d for d in run.decisions if d[0] <= np.datetime64(date)]
    if not days:
        raise SystemExit("No decisions up to that date")
    last = days[-1][0]
    print(f"Decisions at the close of {np.datetime_as_string(last, unit='D')} (filled next open):")
    for day, symbol, action, why_not, why in days:
        if day == last:
            print(f"  {action:8} {symbol:12} {why_not:18} {why}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--demo", metavar="YYYY-MM-DD")
    args = parser.parse_args()

    cfg = Config()
    panel = load_panel(cfg)
    if args.demo:
        demo(panel, cfg, args.demo)
        return
    print("Report written to", write_report(panel, cfg))


if __name__ == "__main__":
    main()
