"""Render one slide per narration scene and join them with the audio into demo/demo.mp4.

    python -m demo.make_video

Needs Microsoft Edge, ffmpeg and the clips in demo/audio.
"""
import json
import subprocess
import tempfile
from html import escape
from pathlib import Path

import pandas as pd

from src.config import REPORT_DIR, ROOT, Config
from src.dashboard import STYLE, curves, signed, table
from src.words import explain, stay_out

CFG = Config()
DEMO = ROOT / "demo"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DECISION_DAY = "2023-06-30"
SLIDE_STYLE = """
body{width:1280px;height:720px;overflow:hidden}main{max-width:none;padding:40px 72px}
h1{font-size:46px}table{font-size:19px}th{position:static}li{font-size:24px;margin:14px 0}
.big{font-size:104px;font-weight:700;margin:20px 0 0}.y,.plot{height:170px}h3{margin:14px 0 4px}
.cross,.tip{display:none}
"""


def bullets(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def decision_rows() -> list[list[str]]:
    """Two buys and three stay-outs from one real development-period day."""
    data = pd.read_csv(REPORT_DIR / "decisions_development.csv", keep_default_na=False)
    day = data[data["date"].astype(str).str.startswith(DECISION_DAY)]
    picked = pd.concat([day[day["action"] == "BUY"].head(2), day[day["action"] == "STAY OUT"].head(3)])
    return [[r.action, r.symbol, escape((stay_out(r.stay_out_reason) + ". " if r.stay_out_reason else "")
                                        + explain(r.why))] for r in picked.itertuples()]


def slides(results: dict) -> dict:
    test = results["test"]
    system, bench = test["system"], test["benchmarks"]
    nifty = next(v for k, v in bench.items() if k.startswith("NIFTYBEES"))
    ablations = test["ablations"]
    verdicts = [[v["Factor"], v["Helped, limits on"], v["Helped, limits off"]] for v in results["verdicts"]]
    return {
        "1_verdict": "<h1>Five-factor trading system for NSE stocks</h1>"
                     f'<p class="big">{signed(system["return"])}</p>'
                     f'<p class="lead">Unseen test, {test["start"]} to {test["end"]}. '
                     f'NIFTYBEES buy and hold: {signed(nifty["return"])}.</p>',
        "2_factors": "<h1>The five factors</h1>" + table(["Factor", "Idea being tested", "Role"], [
            ["Momentum", "Recent winners keep rising", "Ranks stocks, 40%"],
            ["Volume surge", "Unusual activity signals attention", "Ranks stocks, 20%"],
            ["Delivery %", "Shares taken home signal intent to hold", "Ranks stocks, 20%"],
            ["Insider buying (own factor)", "Insiders know the business", "Ranks stocks, 20%"],
            ["Foreign positioning", "Foreign money moves the market", "Sets 0, 5 or 10 slots"]]),
        "3_decision": f"<h1>Decisions on {DECISION_DAY} (development period)</h1>"
                      + table(["Action", "Stock", "Reason"], decision_rows()),
        "4_risk": "<h1>Risk rules</h1>" + bullets([
            f"{CFG.risk_per_trade:.0%} planned loss per trade (gaps can exceed it)",
            f"{CFG.drawdown_limit:.0%} drawdown: sell all, pause {CFG.pause_sessions} sessions",
            f"Hard stop at {1 - CFG.drawdown_limit:.0%} of starting capital",
            f"{CFG.monthly_target:.0%} monthly target: reported, not enforced",
            "Indian delivery charges and slippage included"]),
        "5_results": "<h1>Unseen test against benchmarks</h1>" + curves("test"),
        "6_ablation": "<h1>Did each factor help?</h1>"
                      + table(["Factor", "Limits on", "Limits off"], verdicts)
                      + f'<p class="lead">Test return with all factors {signed(ablations["Full system"]["return"])}. '
                        f'The score beat {test["random"]["beaten"]} of {test["random"]["seeds"]} random scores.</p>',
        "7_close": "<h1>What stayed honest</h1>" + bullets([
            "No rule was tuned after the unseen test",
            "A rerun after code cleanup gave identical trades",
            "AI log: what was accepted, rejected and got wrong",
            "A review caught a look-ahead flaw before coding"]),
    }


def run(*command: str):
    subprocess.run(command, check=True, capture_output=True)


def main():
    results = json.loads((REPORT_DIR / "results.json").read_text(encoding="utf-8"))
    frames = DEMO / "slides"
    frames.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        clips = []
        for name, body in slides(results).items():
            page, image = Path(tmp) / f"{name}.html", frames / f"{name}.png"
            page.write_text(f'<!doctype html><meta charset="utf-8"><style>{STYLE}{SLIDE_STYLE}</style>'
                            f"<main>{body}</main>", encoding="utf-8")
            run(EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--window-size=1280,720",
                "--force-device-scale-factor=1.5", f"--user-data-dir={tmp}/edge",
                f"--screenshot={image}", page.as_uri())
            clip = Path(tmp) / f"{name}.mp4"
            run("ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", str(image),
                "-i", str(DEMO / "audio" / f"{name}.mp3"), "-c:v", "libx264", "-tune", "stillimage",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-shortest", str(clip))
            clips.append(clip)
        listing = Path(tmp) / "clips.txt"
        listing.write_text("".join(f"file '{clip.as_posix()}'\n" for clip in clips), encoding="utf-8")
        run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
            "-movflags", "+faststart", str(DEMO / "demo.mp4"))
    print(DEMO / "demo.mp4")


if __name__ == "__main__":
    main()
