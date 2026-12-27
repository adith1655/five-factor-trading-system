"""Inline SVG line charts with HTML axis labels, so text stays readable on a phone."""
import json

import pandas as pd

WIDTH, HEIGHT = 1000, 400


def nice_ticks(low: float, high: float) -> list[float]:
    span = high - low or 1
    step = next(s for s in (0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20, 50) if span / s <= 6)
    first = int(low // step)
    last = int(-(-high // step))
    return [round(i * step, 4) for i in range(first, last + 1)]


def chart(frame: pd.DataFrame, styles: list[str], label, fmt, limit=None) -> str:
    """One line per column of a date-indexed frame; `limit` adds a labelled horizontal rule."""
    values = [frame.min().min(), frame.max().max()] + ([limit[0]] if limit else [])
    ticks = nice_ticks(min(values), max(values))
    low, high = ticks[0], ticks[-1]
    last = len(frame) - 1

    def y(v):
        return (high - v) / (high - low) * HEIGHT

    lines = "".join(f'<path class="grid" d="M0 {y(t):.1f}H{WIDTH}"/>' for t in ticks)
    if limit:
        lines += f'<path class="limit" d="M0 {y(limit[0]):.1f}H{WIDTH}"/>'
    for column, style in reversed(list(zip(frame.columns, styles))):
        points = " ".join(f"{i / last * WIDTH:.1f},{y(v):.1f}" for i, v in enumerate(frame[column]))
        lines += f'<polyline class="{style}" points="{points}"/>'
    y_axis = "".join(f'<span style="top:{y(t) / HEIGHT:.2%}">{fmt(t)}</span>' for t in ticks)
    x_axis = "".join(f"<span>{frame.index[i]:%b %Y}</span>" for i in (0, last // 2, last))
    note = (f'<em style="top:{y(limit[0]) / HEIGHT:.2%}">{limit[1]}</em>' if limit else "")
    data = {"d": [f"{d:%d %b %Y}" for d in frame.index],
            "s": [[name, [fmt(v) for v in frame[name]]] for name in frame.columns]}
    return (f'<figure class="chart" aria-label="{label}"><div class="y">{y_axis}</div>'
            f'<div class="plot"><svg viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="none">{lines}</svg>'
            f'{note}<i class="cross"></i><div class="tip"></div></div><div class="x">{x_axis}</div>'
            f'<script type="application/json">{json.dumps(data, separators=(",", ":"))}</script></figure>')


def legend(names: list[str], styles: list[str]) -> str:
    return '<p class="legend">' + "".join(
        f'<span><svg viewBox="0 0 24 8"><path class="{s}" d="M0 4H24"/></svg>{n}</span>'
        for n, s in zip(names, styles)) + "</p>"
