"""Multi-market scanner: deck flags, deck-rule setups ranked by probability.

Per market:
  1. Build weekly / monthly / daily zones, trends and the green / cyan / red flag.
  2. Find setups for Inside Candle, Engulf, Rectangle Breakout, Trendline Breakout, EMA 8/20, Pro Gap and
     Follow the Footprints on 3h, 6h, 8h, 12h and daily candles (closed candles only).
  3. Hard deck rules decide valid vs rejected (reasons kept); probability enhancers give a 0-100 score and a tier
     A+ / A / B. Setups are then checked against the candles that closed AFTER the pattern: if price hit the stop
     before the entry the setup is dropped (deck: "reject that trade"), if it already hit the entry it is marked
     TRIGGERED.

Outputs (in --out; the web page goes to --site):
  high_probability.md   shortlist + A+ and A setups
  all_setups.md         flags, every tier, near-miss rejections
  comparison.md         every market against every time frame (best setup per cell) + scoreboard
  markets_latest.json   everything, machine readable
  <site>/index.html     the same comparison as a web page (GitHub Pages), when --site is given

Usage:
  export OANDA_API_TOKEN=...  OANDA_ENV=practice|live        # BTC/ETH need no key
  python -m zoneswing.scan --out results --site docs [--markets XAUUSD,BTCUSD] [--only-if-changed]
  python -m zoneswing.scan --list-instruments                # needs OANDA_ACCOUNT_ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

from .compare import comparison_html, comparison_md
from .context import PRIO_RANK, QUAL_RANK, build_ctx, flag_for
from .data import PERIOD
from .ftf import evaluate_ftf
from .markets import LTFS, MARKETS, OPTIONAL_MARKETS, tfs_for
from .params import P
from .setups import STRATEGY_NAMES, Setup, evaluate_patterns
from .ui import dubai, dubai_ts

TIER_RANK = {"A+": 0, "A": 1, "B": 2, "rejected": 3}


# ---------------------------------------------------------------------------------------------------
# lifecycle: what happened after the pattern candle closed
# ---------------------------------------------------------------------------------------------------
def apply_lifecycle(setups: list[Setup], finest: pd.DataFrame) -> None:
    """Walk the candles that closed after each pattern. Deck: if price crosses the stop side before the entry
    the trade is rejected; if it crosses the entry first the trade is already on (TRIGGERED)."""
    for s in setups:
        if s.tier == "rejected":
            continue
        start = pd.Timestamp(s.pattern_time) + PERIOD[s.tf]
        bars = finest.loc[finest.index >= start]
        long = s.side == "long"
        fill = s.deeper_entry if s.deeper_entry is not None else s.entry
        limit = s.order == "limit" or s.deeper_entry is not None
        for ts, b in bars.iterrows():
            hit_stop = b["low"] <= s.stop if long else b["high"] >= s.stop
            if limit:
                hit_entry = b["low"] <= fill if long else b["high"] >= fill
            else:
                hit_entry = b["high"] >= fill if long else b["low"] <= fill
            if hit_stop:
                s.state, s.tier, s.status = "invalid", "rejected", "rejected"
                s.rejects.append("price crossed the stop " + ("before the entry (deck: reject)" if not hit_entry
                                 else "in the same candle as the entry (cannot tell which came first)"))
                s.notes.append(f"invalidated at {dubai_ts(ts)}")
                break
            if hit_entry:
                s.state = "triggered"
                s.notes.append(f"entry level already reached at {dubai_ts(ts)}")
                break


# ---------------------------------------------------------------------------------------------------
# one market
# ---------------------------------------------------------------------------------------------------
def scan_market(name: str, frames: dict, mtype: str = "forex", ltfs: list[str] | None = None,
                allow_short: bool = True, extra: dict | None = None, p=None) -> dict:
    """`allow_short=False` drops short setups (stocks that cannot be sold short); `extra` adds fields to the result."""
    ltfs = tfs_for(mtype) if ltfs is None else ltfs
    try:
        ctx = build_ctx(name, mtype, frames) if p is None else build_ctx(name, mtype, frames, p)
    except ValueError as exc:
        return {"market": name, "error": str(exc), **(extra or {})}
    flag, fz = flag_for(ctx)
    setups = evaluate_patterns(ctx, ltfs) + evaluate_ftf(ctx, ltfs)
    if not allow_short:
        setups = [s for s in setups if s.side == "long"]
    finest = frames.get("1h")
    finest = finest if finest is not None and len(finest) else frames["D"]
    apply_lifecycle(setups, finest)
    setups.sort(key=lambda s: (TIER_RANK[s.tier], -s.score, s.market))
    return {
        "market": name, "type": mtype, "price": round(ctx.price, 6), "flag": flag,
        "flag_zones": [f"{z.label()} prio {ctx.priority(z)[0] or '-'}"
                       for z in sorted(fz, key=lambda z: (-QUAL_RANK[z.quality], -PRIO_RANK[ctx.priority(z)[0]], -z.leg_idx))[:3]],
        "trend": ctx.trend, "ema20_daily": round(ctx.ema_d, 6), "atr_daily": round(ctx.atr_d, 6),
        "setups": [s.to_dict() for s in setups],
        **(extra or {}),
    }


# ---------------------------------------------------------------------------------------------------
# data loading
# ---------------------------------------------------------------------------------------------------
class Sources:
    """Lazily builds clients so a crypto-only run works without an OANDA token.

    Forex, metals, oil and indices: MARKET_DATA=auto (default) uses OANDA when OANDA_API_TOKEN is set (and Yahoo
    Finance for a market OANDA cannot deliver), and Yahoo Finance when there is no token. MARKET_DATA=oanda or
    =yahoo forces one of them. `used` records the source of each market for the run log."""

    def __init__(self):
        self._oanda = None
        self._crypto = None
        self._yahoo = None
        self.used: dict[str, str] = {}

    def oanda(self):
        if self._oanda is None:
            from .oanda import OandaClient
            token = os.environ.get("OANDA_API_TOKEN", "").strip()
            if not token:
                raise RuntimeError("OANDA_API_TOKEN is not set (OANDA > Manage API Access > Generate)")
            self._oanda = OandaClient(token, env=os.environ.get("OANDA_ENV", "practice"))
        return self._oanda

    def crypto(self):
        if self._crypto is None:
            from .crypto import CryptoClient
            self._crypto = CryptoClient()
        return self._crypto

    def yahoo(self):
        if self._yahoo is None:
            from .yahoo import YahooClient
            self._yahoo = YahooClient()
        return self._yahoo

    def _yahoo_frames(self, m: dict, tfs):
        from .yahoo import describe, load_frames
        frames, ticker = load_frames(self.yahoo(), m, tfs)
        self.used[m["name"]] = describe(m, frames, ticker)
        return frames

    def frames(self, m: dict, tfs: list[str] | None = None) -> dict:
        if m["source"] == "oanda":
            mode = os.environ.get("MARKET_DATA", "auto").strip().lower() or "auto"
            if mode not in ("auto", "oanda", "yahoo"):
                raise ValueError("MARKET_DATA must be auto, oanda or yahoo")
            has_token = bool(os.environ.get("OANDA_API_TOKEN", "").strip())
            if mode == "yahoo" or (mode == "auto" and not has_token):
                if not m.get("yahoo"):
                    raise RuntimeError(f"no Yahoo ticker set for {m['name']}")
                return self._yahoo_frames(m, tfs)
            from .oanda import load_frames
            try:
                frames = load_frames(self.oanda(), m["oanda"], tfs)
            except Exception as exc:
                if mode == "oanda" or not m.get("yahoo"):
                    raise
                print(f"{m['name']}: OANDA failed ({str(exc)[:80]}); using Yahoo Finance", file=sys.stderr)
                return self._yahoo_frames(m, tfs)
            self.used[m["name"]] = f"{m['name']:7s} OANDA {m['oanda']}"
            return frames
        from .crypto import load_frames
        frames = load_frames(self.crypto(), m.get("pair"), m.get("binance"), tfs=tfs)
        self.used[m["name"]] = f"{m['name']:7s} crypto feed (Bitstamp, Binance fallback) {m.get('pair') or m.get('binance')}"
        return frames


# ---------------------------------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------------------------------
def _p(x) -> str:
    return "-" if x is None else f"{x:.5g}"


def action(s: dict) -> str:
    buy = s["side"] == "long"
    word = "BUY" if buy else "SELL"
    if s["deeper_entry"] is not None:
        txt = f"{word} LIMIT {_p(s['deeper_entry'])} (deeper; pattern entry {_p(s['entry'])} has <2R room)"
    elif s["order"] == "limit":
        txt = f"{word} LIMIT {_p(s['entry'])}"
    else:
        txt = f"{word} STOP {_p(s['entry'])}"
    return txt + (" **TRIGGERED**" if s["state"] == "triggered" else "")


def _row(s: dict) -> str:
    why = "; ".join(s["why"][:4])
    notes = "; ".join(s["notes"][:2])
    zone = (s["htf_zone"] + (f" prio {s['priority']}" if s["priority"] else "")) or "-"
    tf = s["tf"] + (" (deck)" if s.get("deck_tf") else "")
    return (f"| {s['market']} | {tf} | {STRATEGY_NAMES[s['strategy']]} | {s['score']} | {action(s)} | "
            f"{_p(s['stop'])} | {_p(s['target'])} | {_p(s['room_rr'])} | {zone} | {why} | {notes or '-'} |")


HEADER = ("| Market | TF | Strategy | Score | Action | Stop | Target (2R) | Room (R) | Weekly/monthly zone | Why it scores | Notes |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|")


def shortlist(setups: list[dict], per_side: int = 2) -> list[dict]:
    """Deck: at most 2 positions on one side at a time. Best-scoring A+/A setups, one per market."""
    out = []
    for side in ("long", "short"):
        seen = set()
        for s in setups:
            if s["side"] == side and s["tier"] in ("A+", "A") and s["state"] == "pending" and s["market"] not in seen:
                out.append(s)
                seen.add(s["market"])
                if len(seen) == per_side:
                    break
    return out


def _all_setups(results: list[dict]) -> list[dict]:
    out = [s for r in results for s in r.get("setups", [])]
    out.sort(key=lambda s: (TIER_RANK[s["tier"]], -s["score"], s["market"]))
    return out


def _table(rows: list[dict]) -> list[str]:
    return [HEADER] + [_row(s) for s in rows] if rows else ["_None right now._"]


def high_probability_md(results: list[dict], stamp: str) -> str:
    sets = _all_setups(results)
    live = [s for s in sets if s["tier"] != "rejected"]
    lines = [f"# High-probability setups - {dubai(stamp)}", "",
             "Only setups that passed every hard rule from the course deck are listed. **Score** (0-100) adds up the deck's "
             "probability enhancers; A+ is 70 and above, A is 50-69. The score orders setups, it is **not** a win rate and has "
             "not been backtested. Entry: STOP = order beyond a level, LIMIT = resting order at a zone. "
             "Target is 2R; Room is the reward-to-risk to the nearest opposing zone or EMA 20 (D). "
             "TF marked (deck) is one of the course deck's own entry time frames for that market; "
             "it is a label only and does not change the score.", ""]
    sl = shortlist(live)
    lines += ["## Shortlist (deck: at most 2 positions on one side)", ""] + _table(sl) + [""]
    for tier, title in (("A+", "A+  highest probability"), ("A", "A  good")):
        rows = [s for s in live if s["tier"] == tier]
        lines += [f"## {title}", ""] + _table(rows) + [""]
    lines += ["## Watchlist (deck flags)", ""]
    for flag, meaning in (("green", "reacting from a best/average weekly or monthly demand zone"),
                          ("red", "reacting from a best/average weekly or monthly supply zone"),
                          ("cyan", "approaching such a zone: set an alert")):
        names = [r["market"] for r in results if r.get("flag") == flag]
        lines.append(f"- **{flag}** ({meaning}): {', '.join(names) if names else '-'}")
    bad = [f"{r['market']} ({r['error']})" for r in results if "error" in r]
    if bad:
        lines += ["", "No data: " + "; ".join(bad)]
    lines += ["", "_Technical screen only, not investment advice._"]
    return "\n".join(lines) + "\n"


def all_setups_md(results: list[dict], stamp: str) -> str:
    sets = _all_setups(results)
    lines = [f"# All setups - {dubai(stamp)}", "", "## Flags", "",
             "| Market | Price | Flag | Weekly/monthly zones | Trend M / W / D | EMA20 (D) |", "|---|---|---|---|---|---|"]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['market']} | - | no data | {r['error']} | - | - |")
        else:
            t = r["trend"]
            lines.append(f"| {r['market']} | {_p(r['price'])} | {r['flag']} | {'; '.join(r['flag_zones']) or '-'} | "
                         f"{t['M']} / {t['W']} / {t['D']} | {_p(r['ema20_daily'])} |")
    live = [s for s in sets if s["tier"] != "rejected"]
    for tier, title in (("A+", "A+"), ("A", "A"), ("B", "B (passes the rules, fewer enhancers)")):
        lines += ["", f"## Tier {title}", ""] + _table([s for s in live if s["tier"] == tier])
    rej = [s for s in sets if s["tier"] == "rejected"]
    lines += ["", "## Rejected by the deck's rules", "",
              f"{len(rej)} candidate setups failed at least one hard rule. Most common reasons:", ""]
    for reason, n in Counter(re_ for s in rej for re_ in s["rejects"]).most_common(8):
        lines.append(f"- {n} x {reason}")
    near = [s for s in rej if len(s["rejects"]) == 1][:15]
    if near:
        lines += ["", "Near misses (exactly one rule failed):", "",
                  "| Market | TF | Strategy | Side | Failed rule |", "|---|---|---|---|---|"]
        lines += [f"| {s['market']} | {s['tf']} | {STRATEGY_NAMES[s['strategy']]} | {s['side']} | {s['rejects'][0]} |" for s in near]
    lines += ["", "_Technical screen only, not investment advice._"]
    return "\n".join(lines) + "\n"


def _digest(results: list[dict]) -> str:
    return hashlib.sha256(json.dumps(results, sort_keys=True, default=str).encode()).hexdigest()


def _client_for_listing():
    from .oanda import OandaClient
    token = os.environ.get("OANDA_API_TOKEN", "").strip()
    if not token:
        print("OANDA_API_TOKEN is not set.", file=sys.stderr)
        return None
    return OandaClient(token, env=os.environ.get("OANDA_ENV", "practice"))


def scan_markets(markets_arg: str | None = None) -> list[dict]:
    """Load data and scan every market (or the comma-separated subset); one failing market never stops the batch."""
    pool = MARKETS + OPTIONAL_MARKETS if markets_arg else MARKETS
    wanted = {m.strip().upper() for m in markets_arg.split(",")} if markets_arg else None
    src, results = Sources(), []
    for m in pool:
        if wanted and m["name"] not in wanted:
            continue
        try:
            results.append(scan_market(m["name"], src.frames(m, tfs_for(m["type"])), m["type"]))
            print(f"Data {src.used.get(m['name'], m['name'])}")
        except Exception as exc:      # keep the batch going
            print(f"{m['name']}: {exc}", file=sys.stderr)
            results.append({"market": m["name"], "error": str(exc)[:120]})
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Multi-market zone scan ranked by deck probability")
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--markets", help="comma-separated names, default = the 17 markets in markets.py")
    ap.add_argument("--list-instruments", action="store_true", help="list instruments your OANDA account offers")
    ap.add_argument("--site", type=Path, default=None,
                    help="folder for the comparison web page (index.html), e.g. docs for GitHub Pages; default: not written")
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
    (a.out / "high_probability.md").write_text(high_probability_md(results, stamp))
    (a.out / "all_setups.md").write_text(all_setups_md(results, stamp))
    short = shortlist([s for s in _all_setups(results) if s["tier"] != "rejected"])
    (a.out / "comparison.md").write_text(comparison_md(results, stamp, short))
    if a.site is not None:
        a.site.mkdir(parents=True, exist_ok=True)
        (a.site / "index.html").write_text(comparison_html(results, stamp, short))
    print(high_probability_md(results, stamp))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
