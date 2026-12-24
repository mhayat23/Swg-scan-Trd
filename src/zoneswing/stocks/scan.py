"""Scan every stock in stocks.csv with the deck-rule engine and write the results.

Daily candles are the entry time frame, Weekly the intermediate and Monthly the higher time frame. Weekly and
Monthly candles are built from the Daily prices; only completed candles are used.

    python -m zoneswing.stocks.scan                 # real data -> results/stocks/ and docs/stocks.html
    python -m zoneswing.stocks.scan --demo          # random sample prices, no internet needed (do not commit the output)
    python -m zoneswing.stocks.scan --only AAPL,MA,HUBC.KA
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
import time
from pathlib import Path

import pandas as pd

from dataclasses import replace

from ..params import P
from ..scan import _all_setups, all_setups_md, high_probability_md, scan_market, shortlist
from .data import build_stock_frames, load_history
from .page import comparison_html, comparison_md
from .universe import ROOT, read_stocks

# the stock rule: a breakout stop is exactly the breakout candle's low/high (no move beyond the zone)
P_STOCK = replace(P, breakout_stop_beyond_zone=False)

log = logging.getLogger("zoneswing")
PAGE = "stocks.html"


def _setups_csv(results: list[dict], path: Path) -> None:
    cols = ["market", "label", "region", "strategy", "side", "tier", "score", "state", "order", "entry", "deeper_entry",
            "stop", "target", "room_rr"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in results:
            for s in r.get("setups", []):
                if s["tier"] != "rejected":
                    w.writerow([r["market"], r.get("label", ""), r.get("region", "")] + [s.get(c) for c in cols[3:]])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Stocks zone scan (Daily / Weekly / Monthly)")
    ap.add_argument("--demo", action="store_true", help="use random sample prices")
    ap.add_argument("--only", help="comma separated tickers")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "stocks")
    ap.add_argument("--site", type=Path, default=ROOT / "docs")
    ap.add_argument("--page", default=PAGE, help="file name of the results page inside --site")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    cfg = json.loads((ROOT / "config.json").read_text())
    only = {t.strip() for t in a.only.split(",")} if a.only else None
    stocks = [m for m in read_stocks(ROOT / "stocks.csv") if not only or m["name"] in only]
    if not stocks:
        log.error("No stocks to scan. Check stocks.csv")
        return 1

    now = pd.Timestamp.now("UTC").tz_localize(None)
    results = []
    for i, m in enumerate(stocks, 1):
        t = m["name"]
        log.info("[%d/%d] %s", i, len(stocks), t)
        extra = {"label": m["label"], "region": m["region"], "shariah": m.get("shariah", "")}
        if a.demo:
            from .demo import make_demo
            daily, source, note = make_demo(t, now.normalize()), "demo", ""
        else:
            daily, source, note = load_history(t, cfg, ROOT / "data", m.get("yahoo"))
            time.sleep(0.4)
        if daily is None:
            results.append({"market": t, "error": note, **extra})
            continue
        try:
            frames = build_stock_frames(daily, now)
            res = scan_market(t, frames, "stock", ltfs=["D"], p=P_STOCK, allow_short=m["region"] in cfg["allow_short_markets"],
                              extra={**extra, "source": source})
        except Exception as exc:        # never let one stock stop the whole scan
            log.exception("scan failed for %s", t)
            res = {"market": t, "error": f"scan error: {exc}", **extra}
        if "error" in res and "history" in res["error"]:
            res["error"] += f"; add data/{t}.csv with more history"
        last = daily.index[-1]
        res["last_date"] = f"{last:%Y-%m-%d}"
        res["stale"] = (not a.demo) and (now.normalize() - last).days > cfg["stale_days"]
        results.append(res)

    stamp = now.strftime("%Y-%m-%d %H:%M")
    a.out.mkdir(parents=True, exist_ok=True)
    live = [s for s in _all_setups(results) if s["tier"] != "rejected"]
    short = shortlist(live)
    (a.out / "markets_latest.json").write_text(json.dumps({"updated": stamp, "demo": a.demo, "results": results}, indent=2, default=str))
    (a.out / "high_probability.md").write_text(high_probability_md(results, stamp))
    (a.out / "all_setups.md").write_text(all_setups_md(results, stamp))
    (a.out / "overview.md").write_text(comparison_md(results, stamp, short, demo=a.demo))
    _setups_csv(results, a.out / "setups.csv")
    a.site.mkdir(parents=True, exist_ok=True)
    (a.site / a.page).write_text(comparison_html(results, stamp, short, demo=a.demo))

    bad = [r for r in results if "error" in r]
    log.info("")
    log.info("Scanned %d of %d stocks | %d live setups (A+: %d, A: %d, B: %d) | %d without data",
             len(results) - len(bad), len(stocks), len(live), sum(s["tier"] == "A+" for s in live),
             sum(s["tier"] == "A" for s in live), sum(s["tier"] == "B" for s in live), len(bad))
    for r in bad:
        log.info("  NO DATA  %-14s %s", r["market"], r["error"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
