"""Price data helpers: resampling and closed-candle filtering (Yahoo download kept as an unused extra).

All frames use lower-case OHLC(V) columns and a timezone-naive UTC index.
Candles that are still forming are dropped, so every signal is based on
closed candles only.
"""
from __future__ import annotations

import pandas as pd

AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
PERIOD = {"1h": pd.Timedelta(hours=1), "2h": pd.Timedelta(hours=2), "3h": pd.Timedelta(hours=3),
          "4h": pd.Timedelta(hours=4), "6h": pd.Timedelta(hours=6), "8h": pd.Timedelta(hours=8),
          "12h": pd.Timedelta(hours=12), "D": pd.Timedelta(days=1)}


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_convert("UTC").tz_localize(None)
    keep = [c for c in ("open", "high", "low", "close", "volume") if c in df.columns]
    df = df[keep].dropna(subset=["open", "high", "low", "close"])
    return df[~df.index.duplicated(keep="last")].sort_index()


def _agg(df: pd.DataFrame) -> dict:
    return {k: v for k, v in AGG.items() if k in df.columns}


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    kw = {"origin": "start_day"} if rule.endswith("h") else {}
    out = df.resample(rule, **kw).agg(_agg(df))
    return out.dropna(subset=["open"])


def drop_forming(df: pd.DataFrame, tf: str, now: pd.Timestamp) -> pd.DataFrame:
    """Remove the last candle if its period has not finished at `now` (UTC)."""
    if df.empty:
        return df
    start = df.index[-1]
    if tf in PERIOD:
        end = start + PERIOD[tf]
    elif tf == "M":
        end = start + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1)
    else:  # W: index label is the last day of the week (Fri or Sun)
        end = start + pd.Timedelta(days=1)
    return df.iloc[:-1] if end > now else df


def build_frames(hourly: pd.DataFrame, daily: pd.DataFrame, weekly_rule: str,
                 now: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    """Return {"1h","2h","4h","D","W","M"} of closed candles."""
    now = pd.Timestamp.now("UTC").tz_localize(None) if now is None else now
    frames: dict[str, pd.DataFrame] = {}
    if not hourly.empty:
        frames["1h"] = drop_forming(hourly, "1h", now)
        frames["2h"] = drop_forming(resample(hourly, "2h"), "2h", now)
        frames["4h"] = drop_forming(resample(hourly, "4h"), "4h", now)
    if not daily.empty:
        d = daily.copy()
        d.index = d.index.normalize()
        frames["D"] = drop_forming(d, "D", now)
        frames["W"] = drop_forming(resample(d, weekly_rule), "W", now)
        frames["M"] = drop_forming(resample(d, "MS"), "M", now)
    return frames


def _download(ticker: str, interval: str, period: str) -> pd.DataFrame:
    import yfinance as yf  # imported lazily so tests do not need it

    raw = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False)
    return normalize(raw)


def load_market(market: dict, now: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    """Download and build frames for one market from Yahoo Finance."""
    weekly_rule = "W-SUN" if market["type"] == "crypto" else "W-FRI"
    for ticker in filter(None, (market["yahoo"], market.get("fallback"))):
        daily = _download(ticker, "1d", "max")
        hourly = _download(ticker, "1h", "730d")
        if not daily.empty:
            return build_frames(hourly, daily, weekly_rule, now)
    return {}
