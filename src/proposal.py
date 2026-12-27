"""Fill the results table in PROPOSAL.md, then render it to HTML and a one-page PDF.

    python -m src.proposal
"""
import json
import re
import subprocess
from html import escape
from pathlib import Path

from .config import REPORT_DIR, ROOT

SOURCE = ROOT / "PROPOSAL.md"
HTML = REPORT_DIR / "proposal.html"
PDF = REPORT_DIR / "PROPOSAL.pdf"
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

STYLE = """
@page{size:A4;margin:13mm 15mm}
body{margin:0 auto;max-width:180mm;background:#fff;color:#14171a;font:9.6pt/1.38 system-ui,"Segoe UI",sans-serif}
h1{font-size:17pt;margin:0 0 6px}
h2{font-size:11pt;color:#1d4ed8;margin:9px 0 3px}
p,ul{margin:3px 0}
ul{padding-left:16px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:2px 8px 2px 0;border-bottom:1px solid #e3e6e9}
@media screen{body{padding:24px 16px}}
"""


def years(period: dict) -> str:
    start, end = period["start"][:4], period["end"][:4]
    return start if start == end else f"{start} to {end}"


def results_table(results: dict) -> str:
    """Markdown table of each period, test first."""
    lines = ["| Period | System | NIFTYBEES | Equal weight | Worst drawdown | Win rate | Months at 2% |",
             "|---|---|---|---|---|---|---|"]
    for name, label in (("test", "Unseen test"), ("validation", "Validation"), ("development", "Development")):
        r = results[name]
        s = r["system"]
        nifty, equal = (b["return"] for b in r["benchmarks"].values())
        lines.append(f"| {label}, {years(r)} | {s['return']:+.1%} | {nifty:+.1%} | "
                     f"{equal:+.1%} | {s['max_drawdown']:.1%} | {s['win_rate']:.1%} | "
                     f"{s['months_at_target'] * s['months']:.0f} of {s['months']:.0f} |")
    return "\n".join(lines)


def inline(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text, quote=False))


def cells(line: str, tag: str) -> str:
    return "<tr>" + "".join(f"<{tag}>{inline(c.strip())}</{tag}>" for c in line.strip("|").split("|")) + "</tr>"


def block(chunk: str) -> str:
    """Render one blank-line separated block: heading, list, table or paragraph."""
    lines = chunk.splitlines()
    if chunk.startswith("#"):
        level = len(lines[0]) - len(lines[0].lstrip("#"))
        rest = "\n".join(lines[1:])
        return f"<h{level}>{inline(lines[0].lstrip('# '))}</h{level}>" + (block(rest) if rest else "")
    if chunk.startswith("- "):
        return "<ul>" + "".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "</ul>"
    if chunk.startswith("|"):
        return "<table>" + cells(lines[0], "th") + "".join(cells(line, "td") for line in lines[2:]) + "</table>"
    return f"<p>{inline(' '.join(lines))}</p>"


def render(markdown: str) -> str:
    text = re.sub(r"<!--.*?-->\n?", "", markdown)
    body = "".join(block(c.strip()) for c in text.split("\n\n") if c.strip())
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Proposal</title><style>{STYLE}</style></head><body>{body}</body></html>")


def page_count(pdf: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf.read_bytes()))


def main():
    results = json.loads((REPORT_DIR / "results.json").read_text(encoding="utf-8"))
    markdown = re.sub(r"<!-- results -->.*?<!-- /results -->",
                      lambda _: f"<!-- results -->\n{results_table(results)}\n<!-- /results -->",
                      SOURCE.read_text(encoding="utf-8"), flags=re.S)
    SOURCE.write_text(markdown, encoding="utf-8", newline="\n")
    HTML.write_text(render(markdown), encoding="utf-8")
    subprocess.run([str(EDGE), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True, timeout=60)
    pages = page_count(PDF)
    if pages != 1:
        raise SystemExit(f"Proposal is {pages} pages, expected 1")
    print(f"{PDF} (1 page)")


if __name__ == "__main__":
    main()
