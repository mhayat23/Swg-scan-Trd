"""Risk / reward helpers from the deck's risk-management section.

Deck rules encoded here:
  * minimum reward-to-risk of 2:1 on every trade
  * risk per trade: 0.75% of capital (small spot account) or 1-2% (futures)
  * if RR to the opposing zone is below 2:1, plan a "deeper entry"
"""
from __future__ import annotations

import math


def reward_risk(entry: float, stop: float, target: float) -> float:
    risk = abs(entry - stop)
    if risk == 0:
        raise ValueError("entry and stop are equal")
    return abs(target - entry) / risk


def target_for_rr(entry: float, stop: float, rr: float = 2.0) -> float:
    """Target price that gives the requested RR (long if stop < entry)."""
    risk = entry - stop
    return entry + rr * risk


def deeper_entry(stop: float, target: float, rr: float = 2.0) -> float:
    """Entry that makes (target - entry) / (entry - stop) == rr.

    Works for longs (stop < entry < target) and shorts (target < entry < stop).
    entry = (target + rr * stop) / (1 + rr)
    """
    return (target + rr * stop) / (1 + rr)


def position_size(capital: float, risk_pct: float, entry: float, stop: float) -> int:
    """Whole shares such that a stop-out loses at most risk_pct of capital."""
    per_share = abs(entry - stop)
    if per_share == 0:
        raise ValueError("entry and stop are equal")
    return max(0, math.floor(capital * risk_pct / 100 / per_share))
