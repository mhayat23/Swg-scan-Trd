"""Stock price data: Yahoo Finance, the PSX data portal and manual CSV files.

Every provider returns a DataFrame indexed by date with the columns open, high, low, close, volume, or None when
nothing usable came back. `build_stock_frames` turns the Daily candles into the {"D", "W", "M"} frames the engine
needs (Weekly ends Friday, Monthly starts on the 1st); candles still forming are dropped.
"""
from __future__ import annotations

import logging
import re
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..data import build_frames
from .universe import region_of

log = logging.getLogger("zoneswing")
COLS = ["open", "high", "low", "close", "volume"]


def clean(df: pd.DataFrame | None) -> pd.DataFrame | None:
    """Normalise to a date-indexed OHLCV frame with no bad rows."""
    if df is None or len(df) == 0:
        return None
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "volume" not in df.columns:
        df["volume"] = 0.0
    if any(c not in df.columns for c in COLS):
        return None
    df = df[COLS].apply(pd.to_numeric, errors="coerce")
    idx = pd.to_datetime(df.index, errors="coerce")
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df = df[~df.index.isna()]
    df["volume"] = df["volume"].fillna(0.0)
    df = df.dropna(subset=["open", "high", "low", "close"])
    df = df[(df[["open", "high", "low", "close"]] > 0).all(axis=1)]
    df["high"] = df[["open", "high", "low", "close"]].max(axis=1)      # make each candle internally consistent
    df["low"] = df[["open", "high", "low", "close"]].min(axis=1)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df if len(df) else None


def fetch_yahoo(ticker: str, years: int) -> pd.DataFrame | None:
    import yfinance as yf

    last_err = None
    for attempt in range(3):
        try:
            df = yf.Ticker(ticker).history(period=f"{years}y", interval="1d", auto_adjust=False, actions=False)
            df = clean(df)
            if df is not None:
                return df
            last_err = "Yahoo returned no rows"
        except Exception as exc:  # network, rate limit, unknown symbol
            last_err = str(exc)
        time.sleep(1.5 * (attempt + 1))
    log.info("  yahoo failed for %s: %s", ticker, last_err)
    return None


UAE_SUFFIXES = (".AE", ".AD")        # Yahoo's DFM suffix, then the Abu Dhabi (ADX) suffix (not confirmed; tried automatically)


def yahoo_symbols(ticker: str, extra: str | None = None) -> list[str]:
    """Yahoo symbols to try for one stock: the ones named in stocks.csv (column `yahoo`), then the ticker itself, and for
    UAE stocks the other exchange suffix too (DFM and ADX stocks both end in .AE in stocks.csv)."""
    out = [x for x in (extra or "").replace(",", " ").replace(";", " ").split() if x]
    out.append(ticker)
    if ticker.endswith(".AE"):
        out += [ticker[:-3] + sfx for sfx in UAE_SUFFIXES]
    return list(dict.fromkeys(out))


def fetch_yahoo_any(ticker: str, years: int, extra: str | None = None) -> tuple[pd.DataFrame | None, str]:
    """First Yahoo symbol that returns candles -> (frame, symbol used)."""
    for sym in yahoo_symbols(ticker, extra):
        df = fetch_yahoo(sym, years)
        if df is not None:
            return df, sym
    return None, ""


TWELVE_URL = "https://api.twelvedata.com/time_series"
TWELVE_EXCHANGES = ("ADX", "DFM")          # Twelve Data lists Abu Dhabi stocks under ADX (MIC XADS)


def fetch_twelvedata(ticker: str, key: str, exchanges=TWELVE_EXCHANGES, getter=None) -> pd.DataFrame | None:
    """Daily candles from Twelve Data (free API key), for UAE stocks Yahoo does not carry."""
    import requests

    get = getter or requests.get
    symbol = ticker.split(".")[0]
    for ex in exchanges:
        try:
            r = get(TWELVE_URL, params={"symbol": symbol, "exchange": ex, "interval": "1day", "outputsize": 5000,
                                        "order": "ASC", "apikey": key}, timeout=30)
            body = r.json()
            time.sleep(8)                    # the free plan allows about 8 requests a minute
            vals = body.get("values") if isinstance(body, dict) else None
            if not vals:
                log.info("  twelvedata %s on %s: %s", symbol, ex, (body or {}).get("message", "no rows") if isinstance(body, dict) else "no rows")
                continue
            df = pd.DataFrame(vals)
            df = df.set_index(pd.to_datetime(df["datetime"], errors="coerce"))
            for c in ("open", "high", "low", "close", "volume"):
                df[c] = pd.to_numeric(df.get(c), errors="coerce")
            out = clean(df[["open", "high", "low", "close", "volume"]])
            if out is not None:
                return out
        except Exception as exc:
            log.info("  twelvedata failed for %s on %s: %s", symbol, ex, exc)
    return None


def fetch_psx(ticker: str) -> pd.DataFrame | None:
    """PSX's own data portal via the free `psxdata` library."""
    symbol = ticker.split(".")[0]
    try:
        import psxdata

        df = psxdata.stocks(symbol, cache=False)
        if df is None or len(df) == 0:
            return None
        return clean(df.copy().set_index("date"))
    except Exception as exc:
        log.info("  psx portal failed for %s: %s", ticker, exc)
        return None


def _num_with_suffix(value) -> float:
    """Parse volumes like '1.2M', '350K', '12,345'."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return 0.0
    s = str(value).strip().replace(",", "")
    if s in ("", "-", "nan"):
        return 0.0
    mult = 1.0
    if s[-1:].upper() in "KMB":
        mult = {"K": 1e3, "M": 1e6, "B": 1e9}[s[-1].upper()]
        s = s[:-1]
    try:
        return float(s) * mult
    except ValueError:
        return 0.0


def read_manual_csv(path: Path) -> pd.DataFrame | None:
    """Read a CSV exported from Yahoo, Investing.com, TradingView, DFM, etc."""
    try:
        raw = pd.read_csv(path, thousands=",", dtype=str)
    except Exception as exc:
        log.warning("  cannot read %s: %s", Path(path).name, exc)
        return None
    names = {re.sub(r"[^a-z]", "", c.lower()): c for c in raw.columns}

    def pick(*options):
        return next((names[o] for o in options if o in names), None)

    c_date, c_open, c_high, c_low = pick("date", "time", "datetime", "day"), pick("open"), pick("high"), pick("low")
    c_close, c_vol = pick("close", "price", "last", "adjclose"), pick("volume", "vol")
    if not all([c_date, c_open, c_high, c_low, c_close]):
        log.warning("  %s: needs Date, Open, High, Low, Close columns", Path(path).name)
        return None
    out = pd.DataFrame({
        "open": raw[c_open].map(_num_with_suffix), "high": raw[c_high].map(_num_with_suffix),
        "low": raw[c_low].map(_num_with_suffix), "close": raw[c_close].map(_num_with_suffix),
        "volume": raw[c_vol].map(_num_with_suffix) if c_vol else 0.0,
    })
    dates = pd.to_datetime(raw[c_date], errors="coerce")
    if dates.isna().mean() > 0.5:
        dates = pd.to_datetime(raw[c_date], errors="coerce", dayfirst=True)
    out.index = dates
    return clean(out)


def load_history(ticker: str, cfg: dict, data_dir: Path, yahoo: str | None = None) -> tuple[pd.DataFrame | None, str, str]:
    """Return (daily frame, source label, note). The frame is None when nothing could be loaded."""
    years = cfg["history_years"]
    region = region_of(ticker)
    if region == "PSX":
        auto, src = fetch_psx(ticker), "PSX portal"
        if auto is None:
            auto, sym = fetch_yahoo_any(ticker, years, yahoo)
            src = "Yahoo" if sym in ("", ticker) else f"Yahoo {sym}"
    else:
        auto, sym = fetch_yahoo_any(ticker, years, yahoo)
        src = "Yahoo" if sym in ("", ticker) else f"Yahoo {sym}"
        key = os.environ.get("TWELVEDATA_API_KEY", "").strip()
        if auto is None and region == "UAE" and key:
            auto, src = fetch_twelvedata(ticker, key), "Twelve Data"

    manual = None
    csv_path = Path(data_dir) / f"{ticker}.csv"
    if csv_path.exists():
        manual = read_manual_csv(csv_path)

    if auto is not None and manual is not None:
        both = pd.concat([manual, auto])
        return both[~both.index.duplicated(keep="last")].sort_index(), f"{src} + CSV", ""
    if auto is not None:
        return auto, src, ""
    if manual is not None:
        return manual, "CSV", "automatic download failed; using CSV only"
    where = "PSX portal / Yahoo" if region == "PSX" else "Yahoo"
    tried = ", ".join(yahoo_symbols(ticker, yahoo))
    if region == "UAE":
        tried += ", Twelve Data" if os.environ.get("TWELVEDATA_API_KEY", "").strip() else " (no Twelve Data key set)"
    return None, "none", f"no data from {where} (tried {tried}); add data/{ticker}.csv"


def build_stock_frames(daily: pd.DataFrame, now: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    """{"D", "W", "M"} of closed candles from one Daily frame (weeks end on Friday)."""
    now = pd.Timestamp.now("UTC").tz_localize(None) if now is None else now
    return build_frames(pd.DataFrame(), daily, "W-FRI", now)
