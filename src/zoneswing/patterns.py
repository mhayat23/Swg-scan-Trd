"""Entry-pattern detectors with rules stated precisely in the deck.

Each function looks at the *last* candles of an OHLC frame and returns a dict
(entry, stop, ...) or None. They only test the candle shape; the higher
time-frame context (price reacting from a weekly/monthly zone, room to the
opposing zone, RR >= 2:1) must be checked separately with zones.py / risk.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .indicators import atr
from .trend import find_trendline
from .zones import ema


def _r(df: pd.DataFrame, k: int):
    row = df.iloc[k]
    return row["open"], row["high"], row["low"], row["close"]


def inside_candle(df: pd.DataFrame, side: str = "long", min_inside_ratio: float = 0.15):
    """Mother candle (body >= 70% of range, green for long / red for short)
    followed by a candle completely inside it that is not too narrow."""
    if len(df) < 2:
        return None
    mo, mh, ml, mc = _r(df, -2)
    io, ih, il, ic = _r(df, -1)
    m_range = mh - ml
    if m_range <= 0 or abs(mc - mo) / m_range < 0.70:
        return None
    if side == "long" and not mc > mo:
        return None
    if side == "short" and not mc < mo:
        return None
    if not (ih < mh and il > ml):
        return None
    if (ih - il) / m_range < min_inside_ratio:
        return None
    if side == "long":
        return {"pattern": "inside_candle", "side": "long", "entry": ih, "stop": il}
    return {"pattern": "inside_candle", "side": "short", "entry": il, "stop": ih}


def engulfing(df: pd.DataFrame, side: str = "long", min_cover: float = 0.70, max_wick: float = 0.20):
    """Bullish: red then green; green body covers >= 70% of the red body and its
    upper wick is <= 20% of its range. Bearish is the mirror image.
    Entry: just beyond the engulfing candle's close; stop beyond the extreme of
    the two candles."""
    if len(df) < 2:
        return None
    po, ph, pl, pc = _r(df, -2)
    co, ch, cl, cc = _r(df, -1)
    c_range = ch - cl
    p_body = abs(pc - po)
    if c_range <= 0 or p_body == 0:
        return None
    if side == "long":
        if not (pc < po and cc > co):
            return None
        if (ch - cc) / c_range > max_wick:
            return None
        covered = min(cc, po) - max(co, pc)
        if covered / p_body < min_cover:
            return None
        return {"pattern": "bullish_engulf", "side": "long", "entry": cc, "stop": min(cl, pl)}
    if not (pc > po and cc < co):
        return None
    if (cc - cl) / c_range > max_wick:
        return None
    covered = min(co, pc) - max(cc, po)
    if covered / p_body < min_cover:
        return None
    return {"pattern": "bearish_engulf", "side": "short", "entry": cc, "stop": max(ch, ph)}


def ema_8_20(df: pd.DataFrame, side: str = "long"):
    """Daily pull-back strategy (not a crossover).

    Long: EMA8 > EMA20, day-1 candle touched EMA20, day-2 closes higher than
    day-1's close. Entry above day-2 close, stop below the lower low of both
    candles. Trend (HH-HL) is approximated by close > EMA20 on day 2 and
    EMA8 > EMA20; check structure visually before trading.
    """
    if len(df) < 25:
        return None
    e8, e20 = ema(df["close"], 8), ema(df["close"], 20)
    d1, d2 = df.iloc[-2], df.iloc[-1]
    if side == "long":
        if not (e8.iloc[-1] > e20.iloc[-1] and d1["low"] <= e20.iloc[-2] and d2["close"] > d1["close"]):
            return None
        return {"pattern": "ema_8_20", "side": "long", "entry": float(d2["close"]),
                "stop": float(min(d1["low"], d2["low"]))}
    if not (e8.iloc[-1] < e20.iloc[-1] and d1["high"] >= e20.iloc[-2] and d2["close"] < d1["close"]):
        return None
    return {"pattern": "ema_8_20", "side": "short", "entry": float(d2["close"]),
            "stop": float(max(d1["high"], d2["high"]))}


def pro_gap(df: pd.DataFrame, side: str = "long", lookback: int = 10, min_fall_days: int = 4,
            big_move_atr: float = 2.0, min_gap_atr: float = 0.3, ext_atr: float = 2.0) -> list[dict]:
    """Pro Gap on daily candles. Returns pending (limit) setups that are still untested.

    Long: price falls 4-5+ days (or a 2-day fall of >= big_move_atr x ATR), the next
    day opens with a real gap up of >= min_gap_atr x ATR and reacts up (bullish candle,
    body >= 50% of range). Zone: proximal = gap-day open, distal = lowest low of the
    two candles. The zone must be extended from EMA 20 (>= ext_atr x ATR away) and
    never tested since. Entry at the proximal line, stop beyond the distal line.
    Short is the mirror image. "Good gap / good reaction" are not quantified in the
    deck, so the thresholds above are defaults to tune.
    """
    n = len(df)
    if n < 40:
        return []
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    a = atr(df).to_numpy()
    e = ema(df["close"]).to_numpy()
    up = side == "long"
    out = []
    for g in range(max(min_fall_days + 1, n - lookback), n):
        p = g - 1
        rng = h[g] - l[g]
        if rng <= 0 or a[p] <= 0:
            continue
        run, k = 0, p
        if up:
            if o[g] - h[p] < min_gap_atr * a[p]:
                continue
            while k > 0 and c[k] < c[k - 1]:
                run, k = run + 1, k - 1
            two_day = run >= 2 and (c[p - 2] - c[p]) >= big_move_atr * a[p]
            if not (run >= min_fall_days or two_day):
                continue
            if not (c[g] > o[g] and (c[g] - o[g]) / rng >= 0.5):
                continue
            proximal, distal = o[g], min(l[p], l[g])
            if e[p] - proximal < ext_atr * a[p]:
                continue
            if np.any(l[g + 1:] <= proximal) or np.any(c[g + 1:] < distal):
                continue
        else:
            if l[p] - o[g] < min_gap_atr * a[p]:
                continue
            while k > 0 and c[k] > c[k - 1]:
                run, k = run + 1, k - 1
            two_day = run >= 2 and (c[p] - c[p - 2]) >= big_move_atr * a[p]
            if not (run >= min_fall_days or two_day):
                continue
            if not (c[g] < o[g] and (o[g] - c[g]) / rng >= 0.5):
                continue
            proximal, distal = o[g], max(h[p], h[g])
            if proximal - e[p] < ext_atr * a[p]:
                continue
            if np.any(h[g + 1:] >= proximal) or np.any(c[g + 1:] > distal):
                continue
        out.append({"pattern": "pro_gap", "side": side, "entry": float(proximal),
                    "stop": float(distal), "gap_date": str(df.index[g]), "order": "limit"})
    return out


def _pivots(arr: np.ndarray, k: int, kind: str) -> list[int]:
    idx = []
    for i in range(k, len(arr) - k):
        w = arr[i - k:i + k + 1]
        if (kind == "high" and arr[i] == w.max()) or (kind == "low" and arr[i] == w.min()):
            idx.append(i)
    return idx


def _best_cluster(idxs: list[int], arr: np.ndarray, tol: float, top: bool) -> list[int]:
    best: list[int] = []
    for i in idxs:
        grp = [j for j in idxs if abs(arr[j] - arr[i]) <= tol]
        better_level = bool(best) and ((arr[i] > arr[best[0]]) if top else (arr[i] < arr[best[0]]))
        if len(grp) > len(best) or (len(grp) == len(best) and better_level):
            best = grp
    return best


def rectangle_breakout(df: pd.DataFrame, side: str = "long", lookback: int = 40, pivot_k: int = 2,
                       tol_atr: float = 0.5, max_width_atr: float = 6.0, min_span: int = 10,
                       wick_max: float = 0.30):
    """Breakout of a horizontal range on the last closed candle.

    Range: >= 2 highs within tol of each other (resistance) and >= 2 lows (support),
    so at least 4 reversal points, spanning >= min_span candles, narrow (<= max_width_atr
    x ATR) and with no close outside the lines before the breakout. Breakout candle:
    closes beyond the line (previous close did not), no opposite reaction (wick against
    the move <= 30% of range) and, when volume data exists, volume above the previous
    candle. Entry at the breakout close, stop at the breakout candle's far extreme.
    """
    n = len(df)
    if n < lookback + 20:
        return None
    b = n - 1
    win = df.iloc[b - lookback:b]
    a = float(atr(df).iloc[b - 1])
    if a <= 0:
        return None
    hi, lo, cl = (win[k].to_numpy(float) for k in ("high", "low", "close"))
    ph, pl = _pivots(hi, pivot_k, "high"), _pivots(lo, pivot_k, "low")
    if len(ph) < 2 or len(pl) < 2:
        return None
    tol = tol_atr * a
    gh, gl = _best_cluster(ph, hi, tol, True), _best_cluster(pl, lo, tol, False)
    if len(gh) < 2 or len(gl) < 2:
        return None
    res, sup = float(max(hi[j] for j in gh)), float(min(lo[j] for j in gl))
    pts = gh + gl
    if res <= sup or (res - sup) > max_width_atr * a or max(pts) - min(pts) < min_span:
        return None
    seg = cl[min(pts):]
    if seg.max() > res + tol or seg.min() < sup - tol:
        return None
    last, prev = df.iloc[b], df.iloc[b - 1]
    rng = float(last["high"] - last["low"])
    if rng <= 0:
        return None
    has_vol = "volume" in df.columns and bool((df["volume"].iloc[b - 1:b + 1] > 0).all())
    if has_vol and not last["volume"] > prev["volume"]:
        return None
    if side == "long":
        ok = (last["close"] > res and prev["close"] <= res and last["close"] > last["open"]
              and (last["high"] - last["close"]) / rng <= wick_max)
        stop = float(last["low"])
    else:
        ok = (last["close"] < sup and prev["close"] >= sup and last["close"] < last["open"]
              and (last["close"] - last["low"]) / rng <= wick_max)
        stop = float(last["high"])
    if not ok:
        return None
    return {"pattern": "rectangle_breakout", "side": side, "entry": float(last["close"]),
            "stop": stop, "resistance": res, "support": sup, "volume_checked": has_vol,
            "touches_res": len(gh), "touches_sup": len(gl), "span": int(max(pts) - min(pts))}


def trendline_breakout(df: pd.DataFrame, side: str = "long", lookback: int = 90, wick_max: float = 0.30):
    """Breakout of a valid trendline on the last closed candle (deck: Trendline Breakout strategy).

    Long: a descending resistance line through >= 3 pivot highs that price never closed above, broken by
    the last candle (close above the line, previous close on or below it). Short: ascending support line
    through >= 3 pivot lows. Breakout candle needs a larger volume than the previous candle (when volume
    exists) and no opposite reaction (wick against the move <= 30% of range). Entry at the breakout
    close, stop at the breakout candle's far extreme. The deck's "about 45 degrees" slope enhancer is not
    checked, because slope on a chart depends on how the chart is scaled.
    """
    n = len(df)
    if n < lookback + 10:
        return None
    a = float(atr(df).iloc[-2])
    if a <= 0:
        return None
    line = find_trendline(df, "resistance" if side == "long" else "support", a, lookback, end_excl=1)
    if line is None:
        return None
    last, prev = df.iloc[-1], df.iloc[-2]
    rng = float(last["high"] - last["low"])
    if rng <= 0:
        return None
    y_last, y_prev, tol = line.at(n - 1), line.at(n - 2), 0.3 * a
    has_vol = "volume" in df.columns and bool((df["volume"].iloc[-2:] > 0).all())
    if has_vol and not last["volume"] > prev["volume"]:
        return None
    if side == "long":
        ok = (last["close"] > y_last and prev["close"] <= y_prev + tol and last["close"] > last["open"]
              and (last["high"] - last["close"]) / rng <= wick_max)
        stop = float(last["low"])
    else:
        ok = (last["close"] < y_last and prev["close"] >= y_prev - tol and last["close"] < last["open"]
              and (last["close"] - last["low"]) / rng <= wick_max)
        stop = float(last["high"])
    if not ok:
        return None
    return {"pattern": "trendline_breakout", "side": side, "entry": float(last["close"]), "stop": stop,
            "touches": len(line.touches), "last_touch_age": int(n - 1 - line.touches[-1]),
            "line_now": float(y_last), "volume_checked": has_vol}
