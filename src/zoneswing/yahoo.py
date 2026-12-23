"""Yahoo Finance candles for the markets that normally come from OANDA (forex, gold, silver, oil, indices).

This is the no-token option. It builds the same frame dictionary as oanda.load_frames (1h, 2h, 3h, 4h, 6h, 8h, 12h,
D, W, M; lower-case OHLCV, naive UTC index of candle start times), so the scanner does not change.

What is different from OANDA, and why it can matter (check the data after the first run):
  * Hourly history is limited by Yahoo to about 730 days. All intraday time frames come from it.
  * Forex, gold, silver, WTI: Daily candles are built from the hourly candles on the same New York 17:00 day clock that
    OANDA uses, so 1 am / 2 am Dubai day starts stay the same. Years before the hourly history are added from Yahoo's own
    daily candles (their day starts near midnight London, a few hours away from 17:00 New York). Weekly and monthly
    candles are built from that daily series, so only the older part carries the small offset.
  * Indices (^GSPC, ^FTSE, ^N225) are cash indices: they only have candles while the exchange is open, and Daily is Yahoo's
    own session candle. 2h-12h candles hold only the session hours.
  * Yahoo forex has no volume (0), so volume rules are skipped for forex, as the notes in the setups say.
  * WTI is the front-month future (CL=F). The roll to the next contract leaves a price gap in the history.
  * Yahoo prices are mid-market quotes from one feed, not OANDA's; a few pips of difference is normal, but zones
    and entries can then differ slightly.
  * Yahoo is unofficial: it can rate-limit or change without notice. Run `python -m zoneswing.yahoo` to see what it
    returned for each market (first/last candle, last close).
"""
from __future__ import annotations

import sys
import time

import pandas as pd

from .data import AGG, drop_forming, normalize, resample
from .oanda import DERIVED, NY, derive

HOURLY_DAYS = 720          # Yahoo refuses hourly requests older than ~730 days
DAILY_YEARS = 12
MIN_HOURLY, MIN_DAILY = 500, 800


class YahooError(RuntimeError):
    pass


def _yf_fetch(ticker: str, interval: str, start: str) -> pd.DataFrame:
    import yfinance as yf  # imported lazily so tests and other sources do not need it

    return yf.Ticker(ticker).history(start=start, interval=interval, auto_adjust=False, actions=False)


class YahooClient:
    def __init__(self, fetch=None, retries: int = 3, pause: float = 1.0, sleep=time.sleep):
        self.fetch, self.retries, self.pause, self.sleep = fetch or _yf_fetch, retries, pause, sleep

    def _raw(self, ticker: str, interval: str, start: str) -> pd.DataFrame:
        last = None
        for i in range(self.retries):
            try:
                df = self.fetch(ticker, interval, start)
                if df is not None and len(df):
                    return df
                last = YahooError("empty answer")
            except Exception as exc:                      # network, rate limit, delisted ...
                last = exc
            if i + 1 < self.retries:
                self.sleep(self.pause * (i + 1))
        raise YahooError(f"{ticker} {interval}: {last}")

    def hourly(self, ticker: str, now: pd.Timestamp) -> pd.DataFrame:
        start = (now - pd.Timedelta(days=HOURLY_DAYS)).strftime("%Y-%m-%d")
        df = normalize(self._raw(ticker, "1h", start))       # tz-aware (exchange time) -> naive UTC
        self.sleep(self.pause / 2)
        return df

    def daily(self, ticker: str, now: pd.Timestamp) -> pd.DataFrame:
        """Yahoo's own daily candles, indexed by the exchange's calendar date (midnight, no time zone)."""
        start = (now - pd.Timedelta(days=365 * DAILY_YEARS)).strftime("%Y-%m-%d")
        df = self._raw(ticker, "1d", start)
        if getattr(df.index, "tz", None) is not None:
            df.index = df.index.tz_localize(None)             # keep the local date, do not shift it
        df.index = df.index.normalize()
        df = normalize(df)
        self.sleep(self.pause / 2)
        return df


def _trading_dates(starts: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Calendar date a New York 17:00 day candle belongs to (the day that starts at its open: Sun 17:00 -> Monday)."""
    ny = starts.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    return (ny + pd.Timedelta(hours=7)).normalize()


def _week_month(daily_by_date: pd.DataFrame, now: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    return (drop_forming(resample(daily_by_date, "W-FRI"), "W", now),
            drop_forming(resample(daily_by_date, "MS"), "M", now))


def build_frames(hourly: pd.DataFrame, daily: pd.DataFrame, mtype: str, tfs: list[str] | None,
                 now: pd.Timestamp) -> dict[str, pd.DataFrame]:
    """Turn Yahoo hourly + daily candles into the scanner's frame dictionary (see module docstring)."""
    h = drop_forming(hourly, "1h", now)
    if mtype == "index":
        d_by_date = daily.copy()
        d = drop_forming(d_by_date, "D", now)             # session candle labelled with its date
        d_by_date = d
    else:
        d_new = derive(h, "D", now)                       # NY 17:00 day clock, closed candles only
        if d_new.empty:
            raise YahooError("not enough hourly candles to build daily candles")
        old = daily[daily.index + pd.Timedelta(days=1) <= d_new.index[0]]
        old = old[[c for c in d_new.columns if c in old.columns]]
        d = pd.concat([old, d_new]) if len(old) else d_new
        by_date = d_new.copy()
        by_date.index = _trading_dates(d_new.index)
        by_date = by_date[~by_date.index.duplicated(keep="last")]
        d_by_date = pd.concat([old, by_date]) if len(old) else by_date
    w, m = _week_month(d_by_date, now)
    frames = {"1h": h, "D": d, "W": w, "M": m}
    for tf in DERIVED:
        if tfs is None or tf in tfs:
            frames[tf] = derive(h, tf, now)
    return frames


def _usable(hourly, daily) -> bool:
    return len(hourly) >= MIN_HOURLY and len(daily) >= MIN_DAILY


def load_frames(client: YahooClient, market: dict, tfs: list[str] | None = None,
                now: pd.Timestamp | None = None) -> tuple[dict[str, pd.DataFrame], str]:
    """Frames for one market from Yahoo, trying market["yahoo"] and then market["yahoo_alt"].

    Returns (frames, ticker used)."""
    now = pd.Timestamp.now("UTC").tz_localize(None) if now is None else now
    errors = []
    for ticker in filter(None, (market.get("yahoo"), market.get("yahoo_alt"))):
        try:
            hourly, daily = client.hourly(ticker, now), client.daily(ticker, now)
            if not _usable(hourly, daily):
                raise YahooError(f"{ticker}: too little history ({len(hourly)} hourly, {len(daily)} daily candles)")
            return build_frames(hourly, daily, market["type"], tfs, now), ticker
        except Exception as exc:
            errors.append(str(exc))
    raise YahooError("; ".join(errors) or f"no Yahoo ticker set for {market['name']}")


def describe(market: dict, frames: dict, ticker: str) -> str:
    h, d = frames["1h"], frames["D"]
    return (f"{market['name']:7s} Yahoo {ticker:9s} 1h {len(h):6d} candles to {h.index[-1]:%Y-%m-%d %H:%M} UTC | "
            f"D {len(d):5d} from {d.index[0]:%Y-%m-%d} | W {len(frames['W'])} | M {len(frames['M'])} | "
            f"last close {h['close'].iloc[-1]:.5g}")


def main(argv: list[str] | None = None) -> int:
    """Print what Yahoo returns for each OANDA market, so the data can be compared with a chart before trusting it."""
    import argparse
    from .markets import MARKETS

    ap = argparse.ArgumentParser(description="Check the Yahoo Finance data for the forex, metal, oil and index markets")
    ap.add_argument("--markets", help="comma-separated names (default: all that have a Yahoo ticker)")
    a = ap.parse_args(argv)
    wanted = {x.strip().upper() for x in a.markets.split(",")} if a.markets else None
    client, bad = YahooClient(), 0
    for m in MARKETS:
        if not m.get("yahoo") or (wanted and m["name"] not in wanted):
            continue
        try:
            frames, ticker = load_frames(client, m)
            print(describe(m, frames, ticker))
        except Exception as exc:
            bad += 1
            print(f"{m['name']:7s} NO DATA: {exc}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
