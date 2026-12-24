"""Deck rule engine for the pattern strategies.

Every strategy goes through the same pipeline:

  1. the candle/shape detector in patterns.py finds a candidate,
  2. HARD RULES from the deck are checked; any failure puts a plain-language reason in `rejects`
     and the setup is tiered "rejected" (kept in the output so you can see why),
  3. room to the opposing zone / EMA 20 (D) is measured; below the required reward-to-risk the
     setup becomes a "deeper entry" plan (deck: Adjusted Deeper Entry) or is rejected,
  4. PROBABILITY ENHANCERS from the deck are scored 0-100 and the setup is tiered A+ / A / B.

The weights are my encoding of the deck's enhancer lists (the deck gives no numbers) and are not
backtested: treat the score as a way of ordering setups, not as a win probability.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .context import PRIO_RANK, Ctx
from .indicators import atr
from .params import DECK_ENTRY_TFS, P
from .patterns import (ema_8_20, engulfing, inside_candle, pro_gap, rectangle_breakout,
                       trendline_breakout)
from .trend import (at_extreme, find_trendline, is_sideways, pivot_idx, round_level_near, travel_atr)
from .zones import Zone, detect_zones, ema

STRATEGY_NAMES = {
    "inside_candle": "Inside Candle", "engulf": "Engulf", "rectangle_breakout": "Rectangle Breakout",
    "trendline_breakout": "Trendline Breakout", "ema_8_20": "EMA 8/20", "pro_gap": "Pro Gap",
    "ftf": "Follow the Footprints",
}


@dataclass
class Setup:
    market: str
    tf: str
    strategy: str
    side: str
    entry: float
    stop: float
    target: float | None = None
    order: str = "stop"                # "stop" (buy/sell stop beyond a level) or "limit" (resting order at a zone)
    status: str = "ok"                 # ok | open | deeper | rejected
    room_rr: float | None = None
    block: str = ""
    deeper_entry: float | None = None
    score: int = 0
    tier: str = "B"                    # A+ | A | B | rejected
    deck_tf: bool = True
    htf_zone: str = ""
    priority: str = ""
    why: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    rejects: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    state: str = "pending"             # pending | triggered | invalid
    pattern_time: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class Card:
    """Weighted checklist of the deck's probability enhancers."""

    def __init__(self):
        self.items: list[tuple[str, float, float]] = []

    def add(self, label: str, weight: float, value) -> None:
        v = 1.0 if value is True else 0.0 if value is False else max(0.0, min(1.0, float(value)))
        self.items.append((label, weight, v))

    def score(self) -> int:
        tot = sum(w for _, w, _ in self.items)
        return int(round(100 * sum(w * v for _, w, v in self.items) / tot)) if tot else 0

    def earned(self) -> list[str]:
        return [lab for lab, _, v in self.items if v >= 0.5]

    def missed(self) -> list[str]:
        return [lab for lab, _, v in self.items if v < 0.5]


# ---------------------------------------------------------------------------------------------------
# shared checks
# ---------------------------------------------------------------------------------------------------
def pa_confluence(df: pd.DataFrame, side: str, entry: float, atr_tf: float) -> list[str]:
    """Deck 'confluence of any price action concept': support/resistance, trendline, round number."""
    out = []
    body = df.iloc[:-3].iloc[-120:]
    near = 0.5 * atr_tf
    for pk in ("high", "low"):
        arr = body[pk].to_numpy(float)
        if any(abs(arr[i] - entry) <= near for i in pivot_idx(body, pk, 2)):
            out.append("S/R level")
            break
    line = find_trendline(df, "support" if side == "long" else "resistance", atr_tf)
    if line is not None and abs(line.at(len(df)) - entry) <= near:
        out.append("trendline")
    if round_level_near(entry, atr_tf):
        out.append("round number")
    return out


def strong_opposing_ltf(ctx: Ctx, df: pd.DataFrame, tf: str, side: str, entry: float, risk: float) -> bool:
    """True if a strong, good-quality opposing zone of the pattern's own time frame sits within 2R ahead."""
    opp = "supply" if side == "long" else "demand"
    key = ("ltf", tf, opp)
    if key not in ctx.cache:
        ctx.cache[key] = detect_zones(df.iloc[-400:], opp, tf, ema_tol_atr=1.0)
    for z in ctx.cache[key]:
        if z.strength != "strong" or z.quality != "best":
            continue
        if side == "long" and entry < z.proximal <= entry + 2 * risk:
            return True
        if side == "short" and entry - 2 * risk <= z.proximal < entry:
            return True
    return False


def _common_items(ctx: Ctx, card: Card, df: pd.DataFrame, tf: str, side: str, entry: float, stop: float,
                  atr_tf: float, use_ema: bool = True) -> None:
    risk = abs(entry - stop)
    if use_ema:
        card.add("EMA20(D): extended or taking support", 1, ctx.ema_support_or_extended(side, entry))
    card.add("no strong opposing zone on its own time frame within 2R", 1,
             not strong_opposing_ltf(ctx, df, tf, side, entry, risk))
    conf = pa_confluence(df, side, entry, atr_tf)
    card.add("price-action confluence (" + (", ".join(conf) if conf else "none") + ")", 2, min(len(conf), 2) / 2)


def _zone_items(ctx: Ctx, card: Card, zone: Zone | None) -> None:
    if zone is None:
        card.add("best-quality weekly/monthly zone", 3, 0)
        card.add("zone priority A/AA/AAA", 3, 0)
        return
    card.add("best-quality weekly/monthly zone" if zone.quality == "best" else "weekly/monthly zone (average)",
             3, 1.0 if zone.quality == "best" else 0.5)
    lab, n = ctx.priority(zone)
    card.add(f"zone priority {lab or '-'} ({n} price-action concept{'s' if n != 1 else ''})", 3, PRIO_RANK[lab] / 3)


def _context_rejects(ctx: Ctx, side: str, entry: float, need_zone: bool, rejects: list) -> Zone | None:
    zone = ctx.pick_zone(side, entry)
    kind = "demand" if side == "long" else "supply"
    if need_zone and zone is None:
        rejects.append(f"price is not reacting from a best/average weekly or monthly {'DZ' if kind == 'demand' else 'SZ'}")
    for z in ctx.opposing_inside(side, entry):
        rejects.append(f"price is inside the opposing higher-time-frame zone {z.label()}")
    return zone


def _assemble(ctx: Ctx, market_tf: str, strategy: str, side: str, entry: float, stop: float, order: str,
              card: Card, rejects: list, zone: Zone | None, notes: list, intraday: bool, df_time,
              required: float | None = None, use_ema_target: bool = True, tf_delta=None) -> Setup:
    p = ctx.p
    required = p.min_rr if required is None else required
    risk = abs(entry - stop)
    status, room, block_label, deeper, target = "ok", None, "", None, None
    if risk <= 0 or (side == "long" and stop >= entry) or (side == "short" and stop <= entry):
        rejects.append("stop is not on the loss side of the entry")
    else:
        sign = 1 if side == "long" else -1
        blk = ctx.blocking_level(side, entry, intraday, use_ema_target)
        if blk is None:
            status, target, block_label = "open", entry + sign * p.min_rr * risk, "no opposing zone ahead"
        else:
            level, block_label = blk
            room = sign * (level - entry) / risk
            if room >= required:
                target = entry + sign * p.min_rr * risk
            else:
                dp = (level + required * stop) / (1 + required)
                if (stop < dp < entry) if side == "long" else (entry < dp < stop):
                    status, deeper, target = "deeper", dp, level
                else:
                    rejects.append(f"only {max(room, 0):.1f}R to {block_label} and no workable deeper entry")
    return finish_setup(ctx, market_tf, strategy, side, entry, stop, order, card, rejects, zone, notes,
                        status, room, block_label, deeper, target, df_time)


def finish_setup(ctx: Ctx, market_tf: str, strategy: str, side: str, entry: float, stop: float, order: str,
                 card: Card, rejects: list, zone: Zone | None, notes: list, status: str, room: float | None,
                 block_label: str, deeper: float | None, target: float | None, df_time) -> Setup:
    """Add the shared scoring items, tier the setup and build the Setup record."""
    p = ctx.p
    if status in ("ok", "open"):
        card.add("room of 3R or more", 1, room is None or room >= 3)
    # The deck's own time frames are only a label: they do not change the score or the tier.
    deck = market_tf in DECK_ENTRY_TFS[ctx.mtype]
    score = card.score()
    if rejects:
        tier = "rejected"
    else:
        tier = "A+" if score >= p.tier_a_plus else "A" if score >= p.tier_a else "B"
    lab, _ = ctx.priority(zone) if zone is not None else ("", 0)
    return Setup(
        market=ctx.name, tf=market_tf, strategy=strategy, side=side, entry=float(entry), stop=float(stop),
        target=None if target is None else float(target), order=order, status="rejected" if rejects else status,
        room_rr=None if room is None else round(float(max(room, 0)), 2), block=block_label,
        deeper_entry=None if deeper is None else float(deeper), score=score, tier=tier, deck_tf=deck,
        htf_zone=zone.label() if zone is not None else "", priority=lab, why=card.earned(),
        missing=card.missed(), rejects=rejects, notes=notes, pattern_time=str(df_time))


def _wider(side: str, stop: float, atr_tf: float, p) -> float:
    """Give the stop more room: `stop_extra_atr` x ATR further from the entry than the pattern's own stop."""
    return stop - p.stop_extra_atr * atr_tf if side == "long" else stop + p.stop_extra_atr * atr_tf


def _stop_beyond_zone(ctx: Ctx, side: str, stop: float, zone: Zone | None, notes: list) -> float:
    """Deck: when the stop is near the distal line of the HTF zone, put it beyond the zone."""
    if zone is None:
        return stop
    beyond = zone.distal - ctx.p.stop_buffer_atr * ctx.atr_d if side == "long" else zone.distal + ctx.p.stop_buffer_atr * ctx.atr_d
    near = abs(stop - zone.distal) <= 0.5 * ctx.atr_d
    if near and ((side == "long" and beyond < stop) or (side == "short" and beyond > stop)):
        notes.append("stop moved beyond the distal line of the weekly/monthly zone (deck rule)")
        return beyond
    return stop


def _halt_before(df: pd.DataFrame) -> bool:
    """Price halts (small candles) just before the breakout candle."""
    rng = (df["high"] - df["low"]).to_numpy(float)
    return bool(rng[-4:-1].mean() < 0.8 * rng[-24:-4].mean())


# ---------------------------------------------------------------------------------------------------
# strategies
# ---------------------------------------------------------------------------------------------------
def eval_inside(ctx: Ctx, tf: str, side: str) -> Setup | None:
    df = ctx.frames.get(tf)
    if df is None or len(df) < 60:
        return None
    raw = inside_candle(df, side)
    if raw is None:
        return None
    p, atr_tf = ctx.p, float(atr(df).iloc[-1])
    mother, ins = df.iloc[-2], df.iloc[-1]
    rejects, notes = [], []
    body = (df["close"] - df["open"]).abs()
    mb = float(body.iloc[-2])
    if mb < p.mother_big * float(body.iloc[-22:-2].mean()):
        rejects.append("mother candle is not big compared with the recent candles")
    if is_sideways(df.iloc[:-2], p.sideways_er):
        rejects.append("formed in a sideways structure")
    entry, stop = raw["entry"], raw["stop"]
    stop = _wider(side, stop, atr_tf, ctx.p)
    if side == "long" and abs(mother["high"] - ins["high"]) < 0.1 * atr_tf:
        entry = float(mother["high"]); notes.append("mother and inside highs are almost equal: entry above both")
    if side == "short" and abs(mother["low"] - ins["low"]) < 0.1 * atr_tf:
        entry = float(mother["low"]); notes.append("mother and inside lows are almost equal: entry below both")
    zone = _context_rejects(ctx, side, entry, True, rejects)
    card = Card()
    _zone_items(ctx, card, zone)
    ratio = mb / float(mother["high"] - mother["low"])
    card.add("mother candle body 70-80% of its range", 0.5, 0.70 <= ratio <= 0.80)
    pressure = (ins["close"] >= (ins["high"] + ins["low"]) / 2) if side == "long" else (ins["close"] <= (ins["high"] + ins["low"]) / 2)
    card.add("inside candle shows pressure in the trade direction", 1, bool(pressure))
    card.add("formed after a breakout of, or right at, a pivot level", 1, _at_or_after_level(df, side, atr_tf))
    card.add("no long-distance travel before the pattern", 1, travel_atr(df.iloc[:-2], atr_tf) < p.long_travel_atr)
    _common_items(ctx, card, df, tf, side, entry, stop, atr_tf)
    return _assemble(ctx, tf, "inside_candle", side, entry, stop, "stop", card, rejects, zone, notes,
                     tf != "D", df.index[-1])


def _at_or_after_level(df: pd.DataFrame, side: str, atr_tf: float) -> bool:
    pre = df.iloc[:-2].iloc[-40:]
    pk = "high" if side == "long" else "low"
    arr = pre[pk].to_numpy(float)
    mother, ins = df.iloc[-2], df.iloc[-1]
    for i in pivot_idx(pre, pk, 2):
        lvl = arr[i]
        if side == "long":
            if mother["close"] > lvl and ins["low"] >= lvl - 0.5 * atr_tf:
                return True
            if abs(ins["high"] - lvl) <= 0.4 * atr_tf:
                return True
        else:
            if mother["close"] < lvl and ins["high"] <= lvl + 0.5 * atr_tf:
                return True
            if abs(ins["low"] - lvl) <= 0.4 * atr_tf:
                return True
    return False


def eval_engulf(ctx: Ctx, tf: str, side: str) -> Setup | None:
    df = ctx.frames.get(tf)
    if df is None or len(df) < 60:
        return None
    raw = engulfing(df, side, ctx.p.engulf_cover, ctx.p.engulf_wick)
    if raw is None:
        return None
    p, atr_tf = ctx.p, float(atr(df).iloc[-1])
    rejects, notes = [], []
    for k, name in ((-2, "first"), (-1, "engulfing")):
        c = df.iloc[k]
        if abs(c["close"] - c["open"]) / max(float(c["high"] - c["low"]), 1e-12) < 0.5:
            rejects.append(f"{name} candle has too much wick (not a leg candle)")
    if is_sideways(df.iloc[:-2], p.sideways_er):
        rejects.append("formed in a sideways structure")
    if not at_extreme(df, side, 10):
        rejects.append("not formed at the extreme of a pivot")
    entry, stop = raw["entry"], raw["stop"]
    stop = _wider(side, stop, atr_tf, ctx.p)
    pair_lo, pair_hi = float(df["low"].iloc[-2:].min()), float(df["high"].iloc[-2:].max())
    kind = "demand" if side == "long" else "supply"
    zone = None
    for z in sorted(ctx.reacting(kind, entry), key=lambda z: -z.leg_idx):
        edge = pair_lo if side == "long" else pair_hi
        if (side == "long" and z.distal - 0.5 * ctx.atr_d <= edge <= z.proximal) or \
           (side == "short" and z.proximal <= edge <= z.distal + 0.5 * ctx.atr_d):
            zone = z
            break
    if zone is None:
        rejects.append(f"not formed inside a best/average weekly or monthly {'DZ' if kind == 'demand' else 'SZ'}")
    for z in ctx.opposing_inside(side, entry):
        rejects.append(f"price is inside the opposing higher-time-frame zone {z.label()}")
    stop = _stop_beyond_zone(ctx, side, stop, zone, notes)
    card = Card()
    _zone_items(ctx, card, zone)
    if zone is not None and zone.height > 0:
        edge_dist = (pair_lo - zone.distal) if side == "long" else (zone.distal - pair_hi)
        card.add("engulf is near the distal line of the zone", 1, edge_dist <= 0.35 * zone.height)
    else:
        card.add("engulf is near the distal line of the zone", 1, 0)
    _common_items(ctx, card, df, tf, side, entry, stop, atr_tf)
    return _assemble(ctx, tf, "engulf", side, entry, stop, "stop", card, rejects, zone, notes, tf != "D", df.index[-1])


def _breakout_common(ctx, df, tf, side, raw, label, extra_items) -> Setup:
    p, atr_tf = ctx.p, float(atr(df).iloc[-1])
    rejects, notes = [], []
    entry, stop = raw["entry"], raw["stop"]
    stop = _wider(side, stop, atr_tf, ctx.p)
    zone = _context_rejects(ctx, side, entry, True, rejects)
    if not raw.get("volume_checked"):
        notes.append("volume not checked (no volume data)")
    if p.breakout_stop_beyond_zone:
        stop = _stop_beyond_zone(ctx, side, stop, zone, notes)
    card = Card()
    _zone_items(ctx, card, zone)
    extra_items(card)
    card.add("price halts before the breakout candle", 1, _halt_before(df))
    if raw.get("volume_checked"):
        vol = df["volume"].to_numpy(float)
        card.add("breakout volume above each of the previous 5 candles", 1, bool(vol[-1] > vol[-6:-1].max()))
    card.add("no long-distance travel before the breakout", 1, travel_atr(df.iloc[:-1], atr_tf) < p.long_travel_atr)
    _common_items(ctx, card, df, tf, side, entry, stop, atr_tf)
    return _assemble(ctx, tf, label, side, entry, stop, "stop", card, rejects, zone, notes, tf != "D", df.index[-1])


def eval_rectangle(ctx: Ctx, tf: str, side: str) -> Setup | None:
    df = ctx.frames.get(tf)
    if df is None or len(df) < 80:
        return None
    raw = rectangle_breakout(df, side)
    if raw is None:
        return None

    def extra(card: Card) -> None:
        card.add("price stayed inside the rectangle for 25+ candles", 1, min(raw["span"] / 25, 1.0))
        card.add("each line tested 3+ times", 1, (min(raw["touches_res"], 3) + min(raw["touches_sup"], 3)) / 6)

    return _breakout_common(ctx, df, tf, side, raw, "rectangle_breakout", extra)


def eval_trendline(ctx: Ctx, tf: str, side: str) -> Setup | None:
    df = ctx.frames.get(tf)
    if df is None or len(df) < 100:
        return None
    raw = trendline_breakout(df, side)
    if raw is None:
        return None

    def extra(card: Card) -> None:
        card.add("trendline tested 4+ times", 1, min(raw["touches"] / 4, 1.0))
        card.add("trendline drawn through recent pivots", 1, raw["last_touch_age"] <= 15)

    return _breakout_common(ctx, df, tf, side, raw, "trendline_breakout", extra)


def eval_ema820(ctx: Ctx, side: str) -> Setup | None:
    df = ctx.frames.get("D")
    if df is None or len(df) < 60:
        return None
    raw = ema_8_20(df, side)
    if raw is None:
        return None
    rejects, notes = [], []
    want = "up" if side == "long" else "down"
    if ctx.trend["D"] != want:
        rejects.append(f"daily trend is not {want} (needs {'HH-HL' if side == 'long' else 'LH-LL'})")
    entry, stop = raw["entry"], raw["stop"]
    stop = _wider(side, stop, float(atr(df).iloc[-1]), ctx.p)
    opp = "supply" if side == "long" else "demand"
    for z in ctx.opposing_inside(side, entry) + ctx.reacting(opp, entry, good_only=False):
        rejects.append(f"price is in or coming from the opposing weekly/monthly zone {z.label()}")
        break
    kind = "demand" if side == "long" else "supply"
    inside = [z for z in ctx.wm if z.kind == kind and ctx.inside(z, entry)]
    coming = ctx.reacting(kind, entry, good_only=False)
    zone = max(inside or coming, key=lambda z: (z.quality == "best", z.leg_idx), default=None)
    card = Card()
    card.add("price is inside a weekly/monthly zone of the trade side" if inside else
             "price is coming from a weekly/monthly zone of the trade side", 2,
             1.0 if inside else 0.75 if coming else 0.0)
    if zone is not None:
        card.add("that zone is best quality", 1, zone.quality == "best")
    else:
        card.add("that zone is best quality", 1, 0)
    d1, d2 = df.iloc[-2], df.iloc[-1]
    colour = (d1["close"] < d1["open"] and d2["close"] > d2["open"]) if side == "long" else \
             (d1["close"] > d1["open"] and d2["close"] < d2["open"])
    card.add("pull-back candle and the next candle have opposite colours (as in the deck)", 1, bool(colour))
    card.add("one of the first 3 pull-backs after the EMA cross", 1, _pullbacks_since_cross(df, side) <= 3)
    atr_tf = float(atr(df).iloc[-1])
    _common_items(ctx, card, df, "D", side, entry, stop, atr_tf, use_ema=False)
    return _assemble(ctx, "D", "ema_8_20", side, entry, stop, "stop", card, rejects, zone, notes, True,
                     df.index[-1], use_ema_target=False)


def _pullbacks_since_cross(df: pd.DataFrame, side: str) -> int:
    e8, e20 = ema(df["close"], 8).to_numpy(), ema(df["close"], 20).to_numpy()
    n = len(df)
    cross = 0
    for i in range(n - 1, 0, -1):
        if (side == "long" and e8[i] > e20[i] and e8[i - 1] <= e20[i - 1]) or \
           (side == "short" and e8[i] < e20[i] and e8[i - 1] >= e20[i - 1]):
            cross = i
            break
    else:
        return 99
    touch = (df["low"].to_numpy()[cross:] <= e20[cross:]) if side == "long" else (df["high"].to_numpy()[cross:] >= e20[cross:])
    return int(np.sum(touch & ~np.r_[False, touch[:-1]]))


def eval_pro_gap(ctx: Ctx, side: str) -> list[Setup]:
    df = ctx.frames.get("D")
    if df is None or len(df) < 60:
        return []
    out = []
    for raw in pro_gap(df, side, ext_atr=ctx.p.ext_atr):
        rejects, notes = [], []
        entry, stop = raw["entry"], raw["stop"]
        stop = _wider(side, stop, float(atr(df).iloc[-1]), ctx.p)
        for z in ctx.opposing_inside(side, entry):
            rejects.append(f"pro gap lies inside the opposing weekly/monthly zone {z.label()}")
        kind = "demand" if side == "long" else "supply"
        inside = [z for z in ctx.wm if z.kind == kind and ctx.inside(z, entry)]
        zone = max(inside, key=lambda z: (z.quality == "best", z.leg_idx), default=None)
        stop = _stop_beyond_zone(ctx, side, stop, zone, notes)
        card = Card()
        card.add("pro gap sits inside a weekly/monthly zone of the trade side (deck: best-quality trade)", 3, zone is not None)
        if zone is not None:
            _zone_items(ctx, card, zone)
        card.add("looks like a pivot, not a zone (tight two-candle structure)", 1, abs(entry - stop) <= 2 * ctx.atr_d)
        notes.append(f"resting limit order at the gap-day open; gap on {raw['gap_date'][:10]}")
        out.append(_assemble(ctx, "D", "pro_gap", side, entry, stop, "limit", card, rejects, zone, notes, True,
                             df.index[-1]))
    return out


def evaluate_patterns(ctx: Ctx, tfs: list[str]) -> list[Setup]:
    out: list[Setup] = []
    for side in ("long", "short"):
        for tf in tfs:
            for fn in (eval_inside, eval_engulf, eval_rectangle, eval_trendline):
                s = fn(ctx, tf, side)
                if s is not None:
                    out.append(s)
        s = eval_ema820(ctx, side)
        if s is not None:
            out.append(s)
        out += eval_pro_gap(ctx, side)
    return out
