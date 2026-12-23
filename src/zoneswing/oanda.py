"""OANDA v20 REST client for candles.

Fetches OANDA's H1, D, W and M candles and builds 2h, 3h, 4h, 6h, 8h and 12h from H1.

Day start for forex, gold, silver and oil: 17:00 New York time, the standard forex day (the market reopens on
Sunday at exactly that time, so there is no stray Sunday candle). That is 22:00 UTC = 02:00 Dubai in winter and
21:00 UTC = 01:00 Dubai while the US is on summer time. OANDA daily candles use dailyAlignment=17 in
America/New_York and weekly candles start on Friday, as on OANDA charts. The 2h-12h candles are built from
H1 on the same New York clock (12h = 17:00 and 05:00 New York, and so on), so they fit inside the daily candle.
Crypto is separate: see crypto.py (day starts 00:00 UTC = 04:00 Dubai).
Only candles flagged `complete` are kept, so a signal never uses a half-formed candle.

Environment variables read by the scanner:
  OANDA_API_TOKEN   personal access token (required)
  OANDA_ENV         "practice" (default) or "live"
  OANDA_ACCOUNT_ID  only for --list-instruments
"""
from __future__ import annotations

import pandas as pd

from .data import AGG, drop_forming

HOSTS = {"practice": "https://api-fxpractice.oanda.com", "live": "https://api-fxtrade.oanda.com"}
GRANULARITY = {"1h": "H1", "2h": "H2", "4h": "H4", "D": "D", "W": "W", "M": "M"}
COUNTS = {"1h": 5000, "2h": 5000, "4h": 5000, "D": 5000, "W": 1000, "M": 240}
FETCHED = ("1h", "D", "W", "M")                 # requested from OANDA
DERIVED = ("2h", "3h", "4h", "6h", "8h", "12h")   # resampled from the H1 candles
NY = "America/New_York"
DAY_START_HOUR = 17                              # New York time
ALIGN = {"dailyAlignment": DAY_START_HOUR, "alignmentTimezone": NY, "weeklyAlignment": "Friday"}
PRICE_KEY = {"M": "mid", "B": "bid", "A": "ask"}


class OandaError(RuntimeError):
    pass


class OandaClient:
    def __init__(self, token: str, env: str = "practice", price: str = "M",
                 session=None, timeout: int = 30):
        if env not in HOSTS:
            raise ValueError("env must be 'practice' or 'live'")
        if price not in PRICE_KEY:
            raise ValueError("price must be M, B or A")
        if session is None:
            import requests
            session = requests.Session()
        self.token, self.base, self.price = token, HOSTS[env], price
        self.session, self.timeout = session, timeout

    def _get(self, path: str, params: dict | None = None) -> dict:
        resp = self.session.get(
            self.base + path,
            headers={"Authorization": f"Bearer {self.token}", "Accept-Datetime-Format": "RFC3339"},
            params=params or {}, timeout=self.timeout)
        if resp.status_code != 200:
            try:
                msg = resp.json().get("errorMessage", "")
            except Exception:
                msg = ""
            raise OandaError(f"HTTP {resp.status_code} {msg}".strip())
        return resp.json()

    def candles(self, instrument: str, tf: str, count: int | None = None) -> pd.DataFrame:
        """Latest `count` complete candles as a lower-case OHLCV frame (naive UTC index)."""
        data = self._get(f"/v3/instruments/{instrument}/candles", {
            "price": self.price,
            "granularity": GRANULARITY[tf],
            "count": count or COUNTS[tf],
            **ALIGN,
        })
        key = PRICE_KEY[self.price]
        rows = []
        for c in data.get("candles", []):
            if not c.get("complete"):
                continue
            p = c[key]
            rows.append((c["time"], float(p["o"]), float(p["h"]), float(p["l"]), float(p["c"]),
                         float(c.get("volume", 0))))
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"])
        df.index = pd.to_datetime(df.pop("time"), utc=True).dt.tz_localize(None)
        return df[~df.index.duplicated(keep="last")].sort_index()

    def list_instruments(self, account_id: str) -> list[str]:
        data = self._get(f"/v3/accounts/{account_id}/instruments")
        return sorted(i["name"] for i in data.get("instruments", []))


def derive(hourly: pd.DataFrame, tf: str, now: pd.Timestamp) -> pd.DataFrame:
    """Build `tf` candles (2h/3h/4h/6h/8h/12h, or D) from H1 on the New York 17:00 day clock.

    A candle starts at 17:00 New York plus a multiple of its length (12h: 17:00 and 05:00; 8h: 17:00, 01:00, 09:00;
    6h: 17:00, 23:00, 05:00, 11:00; 4h: 17:00, 21:00, 01:00, ...; 3h: 17:00, 20:00, 23:00, ...). The wall clock is used, so the candles follow
    US daylight saving (the changes happen on Sunday morning, while forex is closed). The first candle may be cut
    off by the start of the data and is dropped; a candle that has not finished at `now` is dropped."""
    hours = 24 if tf == "D" else int(tf[:-1])      # "D": one candle per New York 17:00 day
    ny = hourly.index.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    wall = ny - pd.Timedelta(hours=DAY_START_HOUR)                 # day boundary moves to 00:00
    start_wall = wall.normalize() + pd.to_timedelta((wall.hour // hours) * hours + DAY_START_HOUR, unit="h")
    start = pd.DatetimeIndex(start_wall).tz_localize(NY, ambiguous="NaT", nonexistent="shift_forward")
    start = start.tz_convert("UTC").tz_localize(None)
    df = hourly.copy()
    df.index = start
    df = df[df.index.notna()]
    agg = {k: v for k, v in AGG.items() if k in df.columns}
    out = df.groupby(level=0, sort=True).agg(agg).iloc[1:]
    return drop_forming(out, tf, now)


def load_frames(client: OandaClient, instrument: str, tfs: list[str] | None = None,
                now: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    """Fetch every time frame the scanner needs for one instrument.

    `tfs` limits which of the derived time frames (2h-12h) are built; default all. Returns 1h, D, W, M and those. The 1h candles are scanned and also give the latest price and
    let the scanner check whether an entry or stop was already reached after a pattern formed."""
    now = pd.Timestamp.now("UTC").tz_localize(None) if now is None else now
    raw = {}
    for tf in FETCHED:
        df = client.candles(instrument, tf)
        if df.empty:
            raise OandaError(f"no {tf} candles returned for {instrument}")
        raw[tf] = df
    frames = {"1h": raw["1h"], "D": raw["D"], "W": raw["W"], "M": raw["M"]}
    for tf in DERIVED:
        if tfs is None or tf in tfs:
            frames[tf] = derive(raw["1h"], tf, now)
    return frames
