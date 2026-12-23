"""Market-structure helpers: pivots, trend, trendlines and price-action confluence."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd


def pivot_idx(df: pd.DataFrame, kind: str, k: int = 2, start: int = 0, end: int | None = None) -> list[int]:
    """Fractal pivots: bar i is a pivot high (low) if it is the extreme of the 2k+1 bars around it.
    Only bars with k candles on both sides can be pivots, so the newest k bars never are."""
    arr = df["high" if kind == "high" else "low"].to_numpy(float)
    n = len(arr)
    hi = min(n - k, n if end is None else end)
    out = []
    for i in range(max(k, start), hi):
        w = arr[i - k:i + k + 1]
        if kind == "high":
            if arr[i] == w.max() and int(np.argmax(w)) == k:
                out.append(i)
        elif arr[i] == w.min() and int(np.argmin(w)) == k:
            out.append(i)
    return out


def trend_of(df: pd.DataFrame, k: int = 2, lookback: int = 150) -> str:
    """'up' = higher high and higher low, 'down' = lower high and lower low, else 'sideways'."""
    d = df.iloc[-lookback:]
    ph, pl = pivot_idx(d, "high", k), pivot_idx(d, "low", k)
    if len(ph) < 2 or len(pl) < 2:
        return "sideways"
    h, l = d["high"].to_numpy(float), d["low"].to_numpy(float)
    hh, lh = h[ph[-1]] > h[ph[-2]], h[ph[-1]] < h[ph[-2]]
    hl, ll = l[pl[-1]] > l[pl[-2]], l[pl[-1]] < l[pl[-2]]
    if hh and hl:
        return "up"
    if lh and ll:
        return "down"
    return "sideways"


def anticipated_trend(df: pd.DataFrame, entry: float, side: str, k: int = 2, lookback: int = 150) -> str:
    """Trend the higher-time-frame chart would show if price travels down (long) or up (short)
    to `entry`: 'up' / 'sideways' / 'down' (deck: FTF rule 7)."""
    d = df.iloc[-lookback:]
    t = trend_of(d, k, lookback)
    if side == "long":
        pl = pivot_idx(d, "low", k)
        if len(pl) < 2:
            return "sideways"
        l = d["low"].to_numpy(float)
        l1, l0 = l[pl[-1]], l[pl[-2]]
        if t == "down" or entry < min(l1, l0):
            return "down"
        if t == "up":
            return "up" if entry > l1 else ("sideways" if entry > l0 else "down")
        return "sideways"
    ph = pivot_idx(d, "high", k)
    if len(ph) < 2:
        return "sideways"
    h = d["high"].to_numpy(float)
    h1, h0 = h[ph[-1]], h[ph[-2]]
    if t == "up" or entry > max(h1, h0):
        return "up"
    if t == "down":
        return "down" if entry < h1 else ("sideways" if entry < h0 else "up")
    return "sideways"


def efficiency_ratio(close: pd.Series, n: int = 20) -> float:
    """Kaufman efficiency ratio: net move / total path. Near 0 = choppy/sideways, near 1 = straight trend."""
    c = close.to_numpy(float)[-(n + 1):]
    if len(c) < n + 1:
        return 1.0
    path = np.abs(np.diff(c)).sum()
    return float(abs(c[-1] - c[0]) / path) if path > 0 else 0.0


def is_sideways(df: pd.DataFrame, er_limit: float, n: int = 20) -> bool:
    return efficiency_ratio(df["close"], n) < er_limit


def travel_atr(df: pd.DataFrame, atr_val: float, n: int = 20) -> float:
    """Net distance covered over the last n bars, in ATRs."""
    c = df["close"].to_numpy(float)
    if len(c) < n + 1 or atr_val <= 0:
        return 0.0
    return float(abs(c[-1] - c[-1 - n]) / atr_val)


def at_extreme(df: pd.DataFrame, side: str, n: int = 10) -> bool:
    """The last candle's low (long) / high (short) is the most extreme of the last n candles."""
    d = df.iloc[-n:]
    if side == "long":
        return bool(d["low"].iloc[-1] <= d["low"].min() or d["low"].iloc[-2:].min() <= d["low"].min())
    return bool(d["high"].iloc[-1] >= d["high"].max() or d["high"].iloc[-2:].max() >= d["high"].max())


@dataclass
class Line:
    slope: float          # price per bar
    level_b: float        # price on the line at bar b
    b: int                # absolute bar index of the last anchoring pivot
    a: int                # absolute bar index of the first anchoring pivot
    touches: list[int]    # absolute indexes of pivots on the line

    def at(self, x: int) -> float:
        return self.level_b + self.slope * (x - self.b)


def find_trendline(df: pd.DataFrame, kind: str, atr_val: float, lookback: int = 90, k: int = 2,
                   tol_atr: float = 0.3, min_touches: int = 3, end_excl: int = 0) -> Line | None:
    """Best valid trendline on bars up to (not including) the last `end_excl` bars.

    kind 'resistance': descending line through pivot highs; 'support': ascending line through pivot lows.
    Valid = at least `min_touches` pivots on the line (deck: 3 points) and no close beyond it in between.
    """
    n = len(df)
    stop = n - end_excl
    off = max(0, stop - lookback)
    d = df.iloc[off:stop]
    if len(d) < 15 or atr_val <= 0:
        return None
    col = "high" if kind == "resistance" else "low"
    arr = d[col].to_numpy(float)
    cl = d["close"].to_numpy(float)
    piv = pivot_idx(d, "high" if kind == "resistance" else "low", k)[-7:]
    tol = tol_atr * atr_val
    best, best_key = None, None
    for ia in range(len(piv)):
        for ib in range(ia + 1, len(piv)):
            a, b = piv[ia], piv[ib]
            slope = (arr[b] - arr[a]) / (b - a)
            if (kind == "resistance" and slope >= 0) or (kind == "support" and slope <= 0):
                continue
            xs = np.arange(a, len(d))
            line = arr[b] + slope * (xs - b)
            seg = cl[a:]
            if kind == "resistance" and np.any(seg > line + tol):
                continue
            if kind == "support" and np.any(seg < line - tol):
                continue
            touches = [p for p in piv if p >= a and abs(arr[p] - (arr[b] + slope * (p - b))) <= tol]
            if len(touches) < min_touches:
                continue
            key = (len(touches), b)
            if best_key is None or key > best_key:
                best_key = key
                best = Line(slope, float(arr[b]), off + b, off + a, [off + t for t in touches])
    return best


def round_level_near(price: float, atr_val: float, tol_atr: float = 0.25) -> bool:
    """Price within tol of a 'round' level (step = 1/20 of the price's power of ten:
    2650 -> 50, 1.0850 -> 0.05, 150.2 -> 5, 100000 -> 5000)."""
    if price <= 0 or atr_val <= 0:
        return False
    step = 10 ** math.floor(math.log10(price)) / 20
    return abs(price - round(price / step) * step) <= tol_atr * atr_val


def prior_level_in_zone(df: pd.DataFrame, kind: str, proximal: float, distal: float, base_idx: int,
                        k: int = 2) -> bool:
    """Deck A-priority confluence 1: a previous resistance sits inside a demand zone (it can now act as
    support), or a previous support sits inside a supply zone. Looks at pivots formed before the zone."""
    lo, hi = min(proximal, distal), max(proximal, distal)
    pad = 0.25 * (hi - lo)
    pk = "high" if kind == "demand" else "low"
    col = df["high" if kind == "demand" else "low"].to_numpy(float)
    for i in pivot_idx(df, pk, k, end=max(0, base_idx - k)):
        if lo - pad <= col[i] <= hi + pad:
            return True
    return False


def trendline_through_zone(df: pd.DataFrame, kind: str, proximal: float, distal: float, atr_val: float) -> bool:
    """Deck A-priority confluence 2: a valid support trendline runs through a demand zone (resistance
    trendline through a supply zone), projected to the next bar."""
    line = find_trendline(df, "support" if kind == "demand" else "resistance", atr_val)
    if line is None:
        return False
    y = line.at(len(df))
    lo, hi = min(proximal, distal), max(proximal, distal)
    return lo - 0.5 * atr_val <= y <= hi + 0.5 * atr_val
