"""Supply / demand zone detection following the swing-trading deck.

A zone is a *base* of 1-5 small-bodied candles followed by a *leg-out*
candle that leaves the base with momentum.

Demand zone (DZ):  bullish leg-out, proximal = top of the base bodies,
                   distal = lowest low of the base.
Supply zone (SZ):  bearish leg-out, proximal = bottom of the base bodies,
                   distal = highest high of the base.

Strength (deck, "Strong Zones vs Weak Zones"):
  strong = explosive leg-out, OR gap leg-out, OR average leg-out with follow-through
  weak   = anything else that still qualifies as a leg-out

Quality (deck, "Best / Average / Low Quality Zones"), from strength and the
zone's position relative to EMA 20 of the same time frame:

  DZ  strong: near/below EMA -> best,    above EMA -> average
  DZ  weak:   near/below EMA -> average, above EMA -> low
  SZ  strong: near/above EMA -> best,    below EMA -> average
  SZ  weak:   near/above EMA -> average, below EMA -> low

Extra facts recorded for the rule engine:
  achievement - how many of the last 3 swing pivots before the base the leg-out closed beyond
  tests       - how many separate times price has come back to the proximal line since
  age         - candles since the leg-out
  pattern     - 'reversal' (price was falling into a demand base / rising into a supply base)
                or 'continuation' (it was already moving in the leg-out direction)
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

import numpy as np
import pandas as pd

from .indicators import atr
from .trend import pivot_idx

OHLC = ["open", "high", "low", "close"]


@dataclass
class Zone:
    kind: str                 # "demand" or "supply"
    timeframe: str            # label only, e.g. "M", "W", "4h"
    base_start: pd.Timestamp
    leg_out: pd.Timestamp
    proximal: float
    distal: float
    base_len: int
    strength: str             # "strong" | "weak"
    reasons: list = field(default_factory=list)
    ema_pos: str = "near"     # "near" | "above" | "below"
    quality: str = "low"      # "best" | "average" | "low"
    fresh: bool = True        # price has not come back to the proximal line
    active: bool = True       # no close beyond the distal line since formation
    achievement: int = 0
    tests: int = 0
    age: int = 0
    pattern: str = "reversal"
    base_idx: int = 0         # index of the first base candle in the frame it was detected on
    leg_idx: int = 0

    @property
    def lo(self) -> float:
        return min(self.proximal, self.distal)

    @property
    def hi(self) -> float:
        return max(self.proximal, self.distal)

    @property
    def height(self) -> float:
        return self.hi - self.lo

    def label(self) -> str:
        return f"{self.timeframe} {'DZ' if self.kind == 'demand' else 'SZ'} {self.lo:.5g}-{self.hi:.5g} ({self.quality})"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["base_start"] = str(self.base_start)
        d["leg_out"] = str(self.leg_out)
        return d


def ema(series: pd.Series, span: int = 20) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def _quality(kind: str, strength: str, ema_pos: str) -> str:
    if kind == "demand":
        favourable = ema_pos in ("near", "below")
    else:
        favourable = ema_pos in ("near", "above")
    if strength == "strong":
        return "best" if favourable else "average"
    return "average" if favourable else "low"


def _ema_position(lo: float, hi: float, ema_val: float, tol: float, tol_abs: float | None = None) -> str:
    """Compare the zone band [lo, hi] with an EMA value.

    The tolerance is a fraction of the EMA (`tol`) or, when given, an absolute
    price distance (`tol_abs`, for example 1 x ATR)."""
    if np.isnan(ema_val):
        return "near"
    t = tol_abs if tol_abs is not None else ema_val * tol
    if lo > ema_val + t:
        return "above"
    if hi < ema_val - t:
        return "below"
    return "near"


def reclass(z: Zone, ema_val: float, tol_abs: float) -> Zone:
    """Re-grade a zone against a different EMA (e.g. EMA 20 of the daily chart for an intraday zone)."""
    z.ema_pos = _ema_position(z.lo, z.hi, float(ema_val), 0.0, tol_abs)
    z.quality = _quality(z.kind, z.strength, z.ema_pos)
    return z


def _achievement(h: np.ndarray, l: np.ndarray, c: np.ndarray, b0: int, i: int, up: bool) -> int:
    """How many of the 3 most recent confirmed swing pivots before the base the leg-out closed beyond."""
    start = max(0, b0 - 60)
    seg = pd.DataFrame({"high": h[start:b0], "low": l[start:b0]})
    if len(seg) < 6:
        return 0
    pk = "high" if up else "low"
    piv = pivot_idx(seg, pk, 2)[-3:]
    arr = h if up else l
    return sum(1 for p in piv if (c[i] > arr[start + p] if up else c[i] < arr[start + p]))


def detect_zones(
    df: pd.DataFrame,
    kind: str = "demand",
    timeframe: str = "D",
    max_base: int = 5,
    base_body: float = 0.5,
    leg_body: float = 0.6,
    leg_mult: float = 1.5,
    lookback: int = 20,
    ema_tol: float = 0.05,
    ema_tol_atr: float | None = None,
    ema_ref: pd.Series | None = None,
    only_active: bool = True,
) -> list[Zone]:
    """Find zones in an OHLC frame (lower-case columns, datetime index).

    ema_ref: optional EMA series to measure quality against (for example the
    monthly EMA 20 when classifying 3-month zones). Defaults to EMA 20 of df.
    ema_tol_atr: if set, "near EMA" means within this many ATRs (of df) instead of
    the percentage `ema_tol`; better for markets with very different volatility.
    """
    if kind not in ("demand", "supply"):
        raise ValueError("kind must be 'demand' or 'supply'")
    if len(df) < 8:
        return []

    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    idx = df.index
    body = np.abs(c - o)
    rng = h - l
    ratio = np.divide(body, rng, out=np.zeros_like(body), where=rng > 0)
    ema_series = ema(df["close"]) if ema_ref is None else ema_ref
    atr_arr = atr(df).to_numpy() if ema_tol_atr is not None else None
    up = kind == "demand"

    zones: list[Zone] = []
    n = len(df)
    for i in range(3, n):
        # --- leg-out candle -------------------------------------------------
        direction_ok = c[i] > o[i] if up else c[i] < o[i]
        if not direction_ok or ratio[i] < 0.5:
            continue
        prior = body[max(0, i - lookback):i]
        if len(prior) < 5:
            continue
        avg_body = prior.mean()
        if avg_body <= 0 or body[i] < avg_body:
            continue

        # --- base: up to max_base small candles right before the leg-out --
        base_len = 0
        for j in range(i - 1, max(i - 1 - max_base, -1), -1):
            if rng[j] == 0 or ratio[j] <= base_body:
                base_len += 1
            else:
                break
        if base_len == 0:
            continue
        b0 = i - base_len
        sl = slice(b0, i)
        if up:
            proximal = float(np.max(np.maximum(o[sl], c[sl])))
            distal = float(np.min(l[sl]))
            if c[i] <= proximal:
                continue
        else:
            proximal = float(np.min(np.minimum(o[sl], c[sl])))
            distal = float(np.max(h[sl]))
            if c[i] >= proximal:
                continue

        # --- strength -------------------------------------------------------
        reasons = []
        if ratio[i] >= leg_body and body[i] >= leg_mult * avg_body:
            reasons.append("explosive leg-out")
        gap = (o[i] > h[i - 1]) if up else (o[i] < l[i - 1])
        if gap:
            reasons.append("gap in leg-out")
        if i + 1 < n:
            follow = (c[i + 1] > c[i]) if up else (c[i + 1] < c[i])
            if follow:
                reasons.append("follow-through")
        strength = "strong" if reasons else "weak"

        # --- freshness / tests / validity after the leg-out ---------------
        after_c = c[i + 1:]
        if up:
            active = not np.any(after_c < distal)
            touch = l[i + 1:] <= proximal
        else:
            active = not np.any(after_c > distal)
            touch = h[i + 1:] >= proximal
        tests = int(np.sum(touch & ~np.r_[False, touch[:-1]])) if len(touch) else 0

        # --- reversal or continuation --------------------------------------
        ref = c[max(0, b0 - 5)]
        prev = c[max(0, b0 - 1)]
        pattern = ("reversal" if prev < ref else "continuation") if up else ("reversal" if prev > ref else "continuation")

        # --- EMA quality ----------------------------------------------------
        ema_val = ema_series.asof(idx[i - 1]) if ema_ref is not None else ema_series.iloc[i - 1]
        lo, hi = (distal, proximal) if up else (proximal, distal)
        tol_abs = ema_tol_atr * atr_arr[i - 1] if atr_arr is not None else None
        pos = _ema_position(lo, hi, float(ema_val), ema_tol, tol_abs)

        zones.append(Zone(
            kind=kind, timeframe=timeframe, base_start=idx[b0], leg_out=idx[i],
            proximal=proximal, distal=distal, base_len=base_len,
            strength=strength, reasons=reasons, ema_pos=pos,
            quality=_quality(kind, strength, pos), fresh=tests == 0, active=bool(active),
            achievement=_achievement(h, l, c, b0, i, up), tests=tests, age=n - 1 - i,
            pattern=pattern, base_idx=b0, leg_idx=i,
        ))

    if only_active:
        zones = [z for z in zones if z.active]
    return zones


def is_controlling_abs(price: float, zone: Zone, buffer: float) -> bool:
    """Price inside the zone or at most `buffer` (absolute price distance, for example
    2 x daily ATR) beyond its proximal line."""
    if zone.kind == "demand":
        return zone.distal <= price <= zone.proximal + buffer
    return zone.proximal - buffer <= price <= zone.distal


def is_controlling(price: float, zone: Zone, above_pct: float = 0.03) -> bool:
    """Price inside the zone or at most `above_pct` beyond its proximal line.

    Demand: distal <= price <= proximal * (1 + above_pct)
    Supply: proximal * (1 - above_pct) <= price <= distal
    """
    if zone.kind == "demand":
        return zone.distal <= price <= zone.proximal * (1 + above_pct)
    return zone.proximal * (1 - above_pct) <= price <= zone.distal
