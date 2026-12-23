"""Synthetic price data for testing the scanner without any network access."""
from __future__ import annotations

import zlib

import numpy as np
import pandas as pd


def make_demo(ticker: str, today: pd.Timestamp, years: int = 15) -> pd.DataFrame:
    rng = np.random.default_rng(zlib.crc32(ticker.encode()))
    end = today - pd.Timedelta(days=1)
    idx = pd.bdate_range(end=end, periods=int(years * 252))
    n = len(idx)

    # alternate quiet consolidations and strong moves so zones actually form
    vol = np.empty(n)
    drift = np.empty(n)
    i = 0
    while i < n:
        length = int(rng.integers(4, 40))
        if rng.random() < 0.55:
            v, d = rng.uniform(0.004, 0.009), 0.0
        else:
            v, d = rng.uniform(0.012, 0.03), rng.choice([-1, 1]) * rng.uniform(0.002, 0.01)
        vol[i : i + length] = v
        drift[i : i + length] = d
        i += length
    ret = drift + rng.normal(0, 1, n) * vol
    close = rng.uniform(5, 150) * np.exp(np.cumsum(ret))
    prev = np.concatenate([[close[0]], close[:-1]])
    gap = np.where(rng.random(n) < 0.04, rng.normal(0, 0.02, n), rng.normal(0, 0.002, n))
    open_ = prev * (1 + gap)
    hi = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 1, n)) * vol * 0.6)
    lo = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 1, n)) * vol * 0.6)
    volu = rng.integers(100_000, 5_000_000, n).astype(float)
    return pd.DataFrame({"open": open_, "high": hi, "low": lo, "close": close, "volume": volu}, index=idx)
