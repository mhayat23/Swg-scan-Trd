"""Small indicator helpers."""
from __future__ import annotations

import pandas as pd


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """Wilder-style ATR on lower-case OHLC columns."""
    pc = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - pc).abs(),
        (df["low"] - pc).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()
