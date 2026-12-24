"""Stocks to scan: the list lives in stocks.csv (columns: ticker,name). Edit that file to add or remove stocks.

Optional column `yahoo`: other Yahoo symbols to try for that stock (separate several with spaces).
Optional column `shariah`: Shariah, Non-Shariah or Disputed; shown as a small tag next to the ticker (blank = no tag).
Ticker format is the Yahoo Finance symbol: US as is (AAPL), PSX with .KA (HUBC.KA), DFM and ADX with .AE (EMAAR.AE).
The market (US / UAE / PSX) is read from the ending of the ticker.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CSV_PATH = ROOT / "stocks.csv"


def region_of(ticker: str) -> str:
    if ticker.endswith(".KA"):
        return "PSX"
    if ticker.endswith(".AE"):
        return "UAE"
    return "US"


def read_stocks(path: Path = CSV_PATH) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    out = []
    for r in csv.DictReader(lines):
        t = (r.get("ticker") or "").strip()
        if t:
            out.append({"name": t, "label": (r.get("name") or t).strip(), "type": "stock",
                        "region": region_of(t), "source": "stocks", "yahoo": (r.get("yahoo") or "").strip(),
                        "shariah": (r.get("shariah") or "").strip()})
    return out


MARKETS = read_stocks()
OPTIONAL_MARKETS: list[dict] = []
LTFS = ["D"]


def tfs_for(mtype: str) -> list[str]:
    """Stocks are scanned on Daily candles only (Weekly and Monthly give the zones and trend)."""
    return list(LTFS)
