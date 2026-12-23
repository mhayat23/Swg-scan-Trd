"""Crypto candles from public exchange APIs (no key needed): Bitstamp first, Binance as fallback.

Why not OANDA for BTC/ETH: not every OANDA account or region offers them, and OANDA's history for them
is short. Bitstamp's BTC/USD history starts in 2011 and ETH/USD in 2017, which is plenty for weekly and
monthly zones.

Bitstamp:  GET https://www.bitstamp.net/api/v2/ohlc/{pair}/?step=<seconds>&limit=1000&start=<ts>&end=<ts>
           -> {"data": {"ohlc": [{"timestamp": "...", "open": "...", "high": "...", "low": "...",
                                   "close": "...", "volume": "..."}]}}
Binance:   GET https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000&endTime=<ms>
           (market-data-only host; BTCUSDT is quoted in USDT, so prices differ slightly from BTCUSD)

Frames are UTC; the daily candle is 00:00-24:00 UTC. Weekly (Monday-Sunday) and monthly candles are built from
daily candles. Unfinished candles are dropped.
"""
from __future__ import annotations

import time

import pandas as pd

from .data import drop_forming, resample

BITSTAMP_URL = "https://www.bitstamp.net/api/v2/ohlc/{pair}/"
BINANCE_URL = "https://data-api.binance.vision/api/v3/klines"
STEPS = {"1h": 3600, "2h": 7200, "4h": 14400, "6h": 21600, "12h": 43200, "D": 86400}
BINANCE_INTERVAL = {"1h": "1h", "2h": "2h", "4h": "4h", "6h": "6h", "12h": "12h", "D": "1d"}
# 2h, 4h, 6h and 12h come straight from the exchange; 3h and 8h do not exist on Bitstamp, so they are built from 1h.
# 6000 hourly candles = about 8 months (2000 3h candles, 750 8h candles).
NATIVE = ("2h", "4h", "6h", "12h", "D")
BARS = {"1h": 6000, "2h": 3000, "4h": 3000, "6h": 3000, "12h": 3000, "D": 5000}
DERIVED = ("3h", "8h")
LIMIT = 1000


class CryptoError(RuntimeError):
    pass


class CryptoClient:
    def __init__(self, session=None, timeout: int = 30, now: float | None = None):
        if session is None:
            import requests
            session = requests.Session()
        self.session, self.timeout = session, timeout
        self.now = now

    def _now(self) -> int:
        return int(self.now if self.now is not None else time.time())

    def _json(self, url: str, params: dict):
        resp = self.session.get(url, params=params, timeout=self.timeout)
        if resp.status_code != 200:
            raise CryptoError(f"HTTP {resp.status_code} from {url.split('/')[2]}")
        return resp.json()

    # ---- Bitstamp -------------------------------------------------------------
    def bitstamp(self, pair: str, tf: str, bars: int | None = None) -> pd.DataFrame:
        step, want = STEPS[tf], bars or BARS[tf]
        end = self._now()
        rows: dict[int, tuple] = {}
        empty_windows = 0
        while len(rows) < want and empty_windows < 3:
            start = end - LIMIT * step
            data = self._json(BITSTAMP_URL.format(pair=pair),
                              {"step": step, "limit": LIMIT, "start": start, "end": end})
            ohlc = (data.get("data") or {}).get("ohlc") or []
            if not ohlc:
                empty_windows += 1          # before the pair existed, or a gap: keep stepping back a few windows
            else:
                empty_windows = 0
                for c in ohlc:
                    rows[int(c["timestamp"])] = (float(c["open"]), float(c["high"]), float(c["low"]),
                                                 float(c["close"]), float(c.get("volume", 0)))
            end = start - 1
        return self._frame(rows)

    # ---- Binance --------------------------------------------------------------
    def binance(self, symbol: str, tf: str, bars: int | None = None) -> pd.DataFrame:
        want = bars or BARS[tf]
        end_ms = self._now() * 1000
        rows: dict[int, tuple] = {}
        while len(rows) < want:
            data = self._json(BINANCE_URL, {"symbol": symbol, "interval": BINANCE_INTERVAL[tf],
                                            "limit": LIMIT, "endTime": end_ms})
            if not data:
                break
            for k in data:
                rows[int(k[0]) // 1000] = (float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5]))
            new_end = int(data[0][0]) - 1
            if new_end >= end_ms:
                break
            end_ms = new_end
        return self._frame(rows)

    @staticmethod
    def _frame(rows: dict) -> pd.DataFrame:
        if not rows:
            return pd.DataFrame()
        ts = sorted(rows)
        df = pd.DataFrame([rows[t] for t in ts], columns=["open", "high", "low", "close", "volume"],
                          index=pd.to_datetime(ts, unit="s"))
        return df[~df.index.duplicated(keep="last")]

    def candles(self, pair: str | None, binance_symbol: str | None, tf: str, bars: int | None = None) -> pd.DataFrame:
        """Bitstamp first, Binance as a fallback. A market with no Bitstamp pair (BNB, ZEC) goes straight to Binance."""
        if pair:
            try:
                df = self.bitstamp(pair, tf, bars)
                if not df.empty:
                    return df
            except Exception as exc:                 # fall through to Binance
                if not binance_symbol:
                    raise CryptoError(str(exc)) from exc
        if binance_symbol:
            return self.binance(binance_symbol, tf, bars)
        return pd.DataFrame()


def load_frames(client: CryptoClient, pair: str | None, binance_symbol: str | None = None,
                now: pd.Timestamp | None = None, bars: dict | None = None,
                tfs: list[str] | None = None) -> dict[str, pd.DataFrame]:
    """`tfs` limits which time frames are fetched or built (default all; D, W, M and 1h are always loaded).
    1h/2h/4h/6h/12h/D from the exchange, 3h and 8h built from 1h; W and M built from the daily candles.
    Crypto trades 24/7 and all candles are UTC-aligned (day starts 00:00 UTC = 04:00 Dubai; forex uses the New York
    17:00 day instead). Closed candles only. "1h" is scanned and also gives the latest price and the entry/stop check."""
    now = pd.Timestamp.now("UTC").tz_localize(None) if now is None else now
    bars = bars or {}
    frames = {}
    want = lambda tf: tfs is None or tf in tfs          # noqa: E731
    derived = [tf for tf in DERIVED if want(tf)]
    hourly = client.candles(pair, binance_symbol, "1h", bars.get("1h") or (BARS["1h"] if derived else 1500))
    if hourly.empty:
        raise CryptoError(f"no 1h candles for {pair or binance_symbol}")
    frames["1h"] = drop_forming(hourly, "1h", now)
    for tf in derived:
        frames[tf] = drop_forming(resample(frames["1h"], tf).iloc[1:], tf, now)
    for tf in NATIVE:
        if tf != "D" and not want(tf):
            continue
        df = client.candles(pair, binance_symbol, tf, bars.get(tf))
        if df.empty:
            raise CryptoError(f"no {tf} candles for {pair or binance_symbol}")
        frames[tf] = drop_forming(df, tf, now)
    d = frames["D"]
    frames["W"] = drop_forming(resample(d, "W-SUN"), "W", now)
    frames["M"] = drop_forming(resample(d, "MS"), "M", now)
    return frames
