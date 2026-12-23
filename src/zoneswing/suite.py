"""Swing Setup markets scan: ONE scan of all eight time frames, shown as four tabs.

Every market is scanned once on 1h, 2h, 3h, 4h, 6h, 8h, 12h and Daily. Each tab is a view of that single scan:

  deck      only the deck's own entry time frames for each market type
  1h-4h     1h, 2h, 4h and Daily on every market
  3h-12h    3h, 6h, 8h, 12h and Daily on every market
  all       all eight time frames side by side

A time frame is evaluated independently of the others, so a tab shows exactly what a separate scan of just those time
frames would show; each tab gets its own shortlist (at most 2 trades per side) from the setups inside it.

    python -m zoneswing.suite --out results --site docs --only-if-changed
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

from .compare import _market_type, comparison_html, comparison_md, use_profile
from .params import DECK_ENTRY_TFS
from .scan import (_all_setups, _client_for_listing, _digest, all_setups_md, high_probability_md, scan_markets,
                   shortlist)

DECKTXT = "forex and crypto 2h, 4h, D; commodities and indices 1h, 2h, D"

VIEWS = [
    {"key": "deck", "file": "deck.html", "tab": "Deck time frames", "note": "only the deck's own, per market type",
     "profile": {
         "title": "Zone swing scanner: the deck's own time frames",
         "subtitle": "Best setup per market on the time frames the course deck uses for that market type",
         "ltfs": ["1h", "2h", "4h", "D"], "deck_only": True,
         "groups": [("Deck time frames (each market only on its own)", ["1h", "2h", "4h", "D"], "g1")],
         "grid_note": "n/a = the deck does not use that time frame for the market type. A dash means no valid setup right now."}},
    {"key": "1h-4h", "file": "1h-4h.html", "tab": "1h · 2h · 4h · Daily", "note": "all markets, no cap",
     "profile": {
         "title": "Zone swing scanner: 1h, 2h, 4h and Daily",
         "subtitle": "Best setup per market on 1h, 2h, 4h and Daily, every time frame on every market (no cap)",
         "ltfs": ["1h", "2h", "4h", "D"], "deck_only": False,
         "groups": [("Entry time frames (all markets)", ["1h", "2h", "4h", "D"], "g1")],
         "grid_note": "Every time frame is scored the same way on every market. A dash means no valid setup right now."}},
    {"key": "3h-12h", "file": "3h-12h.html", "tab": "3h · 6h · 8h · 12h · Daily", "note": "all markets",
     "profile": {
         "title": "Zone swing scanner: 3h, 6h, 8h, 12h and Daily",
         "subtitle": "Best setup per market on 3h, 6h, 8h, 12h and Daily, every time frame on every market",
         "ltfs": ["3h", "6h", "8h", "12h", "D"], "deck_only": False,
         "groups": [("Entry time frames (all markets)", ["3h", "6h", "8h", "12h", "D"], "g2")],
         "grid_note": "Only Daily is one of the deck's own time frames. A dash means no valid setup right now."}},
    {"key": "all", "file": "all.html", "tab": "All time frames", "note": "side by side, deck's marked",
     "profile": {
         "title": "Time-frame comparison",
         "subtitle": "Best setup per market and time frame, all eight entry time frames on one screen",
         "ltfs": ["1h", "2h", "3h", "4h", "6h", "8h", "12h", "D"], "deck_only": False,
         "groups": [("Deck-style time frames", ["1h", "2h", "4h", "D"], "g1"),
                    ("Alternative time frames", ["3h", "6h", "8h", "12h"], "g2")],
         "grid_note": "Daily belongs to both sets and is shown once. A dash means no valid setup right now."}},
]


def view_results(results: list[dict], prof: dict) -> list[dict]:
    """The scan restricted to one tab: only setups on that tab's time frames (and, for the deck tab, the deck's own)."""
    out = []
    for r in results:
        if "error" in r:
            out.append(r)
            continue
        deck = DECK_ENTRY_TFS.get(_market_type(r), set())
        keep = [s for s in r.get("setups", []) if s["tf"] in prof["ltfs"] and (not prof["deck_only"] or s["tf"] in deck)]
        out.append({**r, "setups": keep})
    return out


def write_views(results: list[dict], stamp: str, out: Path, site: Path | None) -> None:
    for v in VIEWS:
        vr = view_results(results, v["profile"])
        short = shortlist([s for s in _all_setups(vr) if s["tier"] != "rejected"])
        d = out / v["key"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "high_probability.md").write_text(high_probability_md(vr, stamp))
        (d / "all_setups.md").write_text(all_setups_md(vr, stamp))
        with use_profile(v["profile"]):
            (d / "comparison.md").write_text(comparison_md(vr, stamp, short))
            if site is not None:
                site.mkdir(parents=True, exist_ok=True)
                (site / v["file"]).write_text(comparison_html(vr, stamp, short))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Swing Setup markets scan: one scan, four tabs")
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--markets", help="comma-separated names, default = the 17 markets in markets.py")
    ap.add_argument("--list-instruments", action="store_true", help="list instruments your OANDA account offers")
    ap.add_argument("--site", type=Path, default=None, help="folder for the tab pages (docs for GitHub Pages)")
    ap.add_argument("--only-if-changed", action="store_true", help="do not rewrite results when nothing changed")
    a = ap.parse_args(argv)

    if a.list_instruments:
        client = _client_for_listing()
        acct = os.environ.get("OANDA_ACCOUNT_ID", "").strip()
        if client is None or not acct:
            print("Set OANDA_API_TOKEN and OANDA_ACCOUNT_ID.", file=sys.stderr)
            return 2
        print("\n".join(client.list_instruments(acct)))
        return 0

    results = scan_markets(a.markets)
    digest = _digest(results)
    a.out.mkdir(parents=True, exist_ok=True)
    latest = a.out / "markets_latest.json"
    if a.only_if_changed and latest.exists():
        try:
            if json.loads(latest.read_text()).get("digest") == digest:
                print("Unchanged since last run; results not rewritten.")
                return 0
        except ValueError:
            pass
    stamp = pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M")
    latest.write_text(json.dumps({"updated": stamp, "digest": digest, "results": results}, indent=2, default=str))
    write_views(results, stamp, a.out, a.site)
    bad = [r for r in results if "error" in r]
    print(f"Scanned {len(results) - len(bad)} of {len(results)} markets; tabs written: {', '.join(v['key'] for v in VIEWS)}")
    for r in bad:
        print(f"  NO DATA  {r['market']}: {r['error']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
