"""Follow the Footprints (FTF) - deck strategy 4, long and short.

Deck time frames (higher / intermediate / lower):
  deck (forex & crypto) : W/M - D - 4h or 2h     and   W/M - W - D
  deck (commodity)      : W/M - D - 1h or 2h     and   W/M - W - D
  this repo             : W/M - D - any intraday time frame (1h, 2h, 3h, 4h, 6h, 8h, 12h)   and   W/M - W - D

The ten rules (long; short is the mirror image) as implemented:
  1  price reacts from a best/average weekly/monthly DZ, or the weekly/monthly trend is up,
     and price is not coming from ANY weekly/monthly SZ
  2  intermediate-time-frame (ITF) trend: up = continuation or reversal DZ, sideways = reversal DZ at the
     extreme of a pivot, down = no FTF trade
  3  a lower-time-frame (LTF) demand zone near the current price
  4  the zone is strong, recent (1h/2h/4h: 5 trading days; 3h/6h/8h/12h: 10 days; daily: 15 days -
     see params.ZONE_RECENT_DAYS), fresh (untested) and has an
     achievement (its leg-out closed beyond a swing pivot)
  5  the zone is near, or extended below, EMA 20 of the daily chart
  6  the opposing LTF zone (need not be fresh or strong) leaves at least 3:1 from proximal to proximal;
     with no LTF zone ahead, the opposing zone's proximal line is used (Daily, Weekly and Monthly zones for
     1h-12h LTFs; Weekly and Monthly for a Daily LTF)
  7  anticipated ITF trend at the zone: up = go, sideways = reversal at an extreme only, down = no trade
  8  entry at the proximal line of the LTF zone
  9  stop beyond the distal line (beyond the weekly/monthly zone when the LTF zone sits at its extreme)
 10  target 2:1 must come before the opposing LTF/HTF zone or EMA 20 (D) when price is extended

Level-on-level LTF zones: nearby ones are merged (deeper entry, stop beyond the lowest); far ones: the
zone nearest EMA 20 (D) is used.
"""
from __future__ import annotations

from .context import Ctx
from .indicators import atr
from .params import BARS_PER_DAY, FTF_COMBOS, ZONE_RECENT_DAYS
from .setups import Card, Setup, _zone_items, finish_setup, pa_confluence
from .trend import anticipated_trend, trend_of
from .zones import Zone, detect_zones, ema, reclass


def _favourable(z: Zone) -> bool:
    return z.ema_pos in (("near", "below") if z.kind == "demand" else ("near", "above"))


def eval_ftf(ctx: Ctx, ltf: str, itf: str, side: str) -> Setup | None:
    df, itf_df = ctx.frames.get(ltf), ctx.frames.get(itf)
    if df is None or itf_df is None or len(df) < 120 or len(itf_df) < 40:
        return None
    p = ctx.p
    long = side == "long"
    kind, opp = ("demand", "supply") if long else ("supply", "demand")
    want, bad = ("up", "down") if long else ("down", "up")
    win = df.iloc[-p.ftf_window:]
    atr_l = float(atr(df).iloc[-1])
    price = float(df["close"].iloc[-1])
    rejects: list[str] = []
    notes: list[str] = []

    # ---- rules 3, 4, 5: the LTF zone --------------------------------------------------
    ema_d = ema(ctx.frames["D"]["close"])
    max_age = ZONE_RECENT_DAYS[ltf] * BARS_PER_DAY[ltf]
    cands = []
    for z in detect_zones(win, kind, ltf):
        reclass(z, float(ema_d.asof(z.leg_out)), ctx.atr_d)
        near = (z.proximal <= price <= z.proximal + p.ftf_near_atr * atr_l) if long else \
               (z.proximal - p.ftf_near_atr * atr_l <= price <= z.proximal)
        if (z.strength == "strong" and z.tests == 0 and z.achievement >= 1 and z.age <= max_age
                and _favourable(z) and near):
            cands.append(z)
    if not cands:
        return None

    itf_trend = trend_of(itf_df, k=2)
    atr_itf = float(atr(itf_df).iloc[-1])
    ext = float(itf_df["low"].iloc[-20:].min()) if long else float(itf_df["high"].iloc[-20:].max())

    def at_itf_extreme(zz: Zone) -> bool:
        return (zz.distal <= ext + 0.5 * atr_itf) if long else (zz.distal >= ext - 0.5 * atr_itf)

    if itf_trend == "sideways":     # rule 2: reversal zone at the extreme of a pivot only
        cands = [z for z in cands if z.pattern == "reversal" and at_itf_extreme(z)]
        if not cands:
            return None

    # ---- level on level -------------------------------------------------------------------
    pick = min(cands, key=lambda z: abs((z.proximal + z.distal) / 2 - ctx.ema_d))
    group = [z for z in cands if abs(z.proximal - pick.proximal) <= p.ftf_merge_atr * atr_l]
    if len(group) > 1:
        deep = min(group, key=lambda z: z.proximal) if long else max(group, key=lambda z: z.proximal)
        entry = deep.proximal
        far = min(z.distal for z in group) if long else max(z.distal for z in group)
        notes.append(f"{len(group)} nearby level-on-level zones merged: entry at the deepest proximal line, "
                     f"stop beyond the lowest zone (upper zone entry would be {pick.proximal:.5g})")
    else:
        entry, far = pick.proximal, pick.distal
    z = pick
    buf = (p.stop_buffer_atr + p.stop_extra_atr) * atr_l       # beyond the zone's far line, plus extra room
    stop = far - buf if long else far + buf

    # ---- rule 1: HTF context -----------------------------------------------------------------
    zone = ctx.pick_zone(side, entry)
    htf_trends = {ctx.trend["M"], ctx.trend["W"]}
    if zone is None and want not in htf_trends:
        rejects.append(f"no best/average weekly/monthly {'DZ' if long else 'SZ'} to react from and weekly/monthly trend is not {want}")
    for oz in ctx.opposing_inside(side, price) + ctx.reacting(opp, price, good_only=False):
        rejects.append(f"price is coming from the opposing weekly/monthly zone {oz.label()}")
        break
    if zone is not None and ((z.distal - zone.distal) <= 0.33 * zone.height if long else (zone.distal - z.distal) <= 0.33 * zone.height):
        beyond = zone.distal - buf if long else zone.distal + buf
        if (long and beyond < stop) or (not long and beyond > stop):
            stop = beyond
            notes.append("LTF zone is at the extreme of the weekly/monthly zone: stop placed beyond it (deck rule)")

    # ---- rule 2 / 7: ITF trend -------------------------------------------------------------
    if itf_trend == bad:
        rejects.append(f"{itf} trend is {bad}: FTF trade not possible")
    anticipated = anticipated_trend(itf_df, entry, side)
    if anticipated == bad:
        rejects.append(f"anticipated {itf} trend at the zone is {bad}: FTF trade not possible")
    elif anticipated == "sideways" and not (z.pattern == "reversal" and at_itf_extreme(z)):
        rejects.append(f"anticipated {itf} trend is sideways: only a reversal zone at the extreme of a pivot qualifies")

    # ---- rules 6 / 10: room ------------------------------------------------------------------
    risk = abs(entry - stop)
    sign = 1 if long else -1
    ltf_opp = [o for o in detect_zones(win, opp, ltf) if (o.proximal > entry if long else o.proximal < entry)]
    ltf_block = (min(ltf_opp, key=lambda o: o.proximal) if long else max(ltf_opp, key=lambda o: o.proximal)) if ltf_opp else None
    # intraday LTFs (1h-12h) must also clear opposing Daily zones; a Daily LTF clears Weekly/Monthly only
    htf_block = ctx.blocking_level(side, entry, ltf != "D", True)
    cands_blk = []
    if ltf_block is not None:
        cands_blk.append((ltf_block.proximal, f"{ltf} {'SZ' if long else 'DZ'} {ltf_block.lo:.5g}-{ltf_block.hi:.5g}", p.ftf_rr))
    if htf_block is not None:
        cands_blk.append((htf_block[0], htf_block[1], p.min_rr))
    status, room, label, target = "open", None, "no opposing zone ahead", entry + sign * p.min_rr * risk
    if risk <= 0:
        rejects.append("zero-size risk")
    elif cands_blk:
        lvl, label, need = min(cands_blk, key=lambda c: c[0]) if long else max(cands_blk, key=lambda c: c[0])
        room = sign * (lvl - entry) / risk
        status = "ok"
        if room < need:
            rejects.append(f"only {max(room, 0):.1f}R to {label} (deck needs {need:.0f}:1 here)")
        else:
            target = entry + sign * p.min_rr * risk

    # ---- scoring: HTF quality + deck's 8 best-quality markers ----------------------------------
    card = Card()
    _zone_items(ctx, card, zone)
    card.add("weekly/monthly trend and ITF trend both in the trade direction", 1,
             want in htf_trends and itf_trend == want)
    card.add("anticipated ITF trend at the zone is still " + want, 1, anticipated == want)
    card.add("best-quality FTF: price arrives early after the zone formed", 1, z.age <= max_age / 2)
    card.add("best-quality FTF: leg-out broke 2+ pivots", 1, z.achievement >= 2)
    card.add("best-quality FTF: explosive leg-out with follow-through", 1,
             "explosive leg-out" in z.reasons and "follow-through" in z.reasons)
    card.add("best-quality FTF: no opposing LTF zone ahead", 1, ltf_block is None)
    card.add("best-quality FTF: 2-4 base candles", 1, 2 <= z.base_len <= 4)
    card.add("best-quality FTF: EMA20(D) support (zone near it)", 1, z.ema_pos == "near")
    card.add("best-quality FTF: weekly/monthly zone nearby", 1,
             zone is not None and z.lo - ctx.atr_d <= zone.hi and z.hi + ctx.atr_d >= zone.lo)
    card.add("best-quality FTF: continuation-pattern zone", 1, z.pattern == "continuation")
    conf = pa_confluence(win, side, entry, atr_l)
    card.add("price-action confluence (" + (", ".join(conf) if conf else "none") + ")", 2, min(len(conf), 2) / 2)
    notes.append(f"{ltf} zone {z.lo:.5g}-{z.hi:.5g}: {z.pattern}, base {z.base_len}, age {z.age} bars, "
                 f"achievement {z.achievement}; {itf} trend {itf_trend}")
    notes.append("resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way down" if long
                 else "resting limit order at the zone's proximal line; confirm no opposing LTF zone forms on the way up")
    if not rejects and ltf_block is not None:
        notes.append(f"nearest opposing LTF zone gives {room:.1f}R (3:1 required)")
    return finish_setup(ctx, ltf, "ftf", side, entry, stop, "limit", card, rejects, zone, notes, status,
                        room, label, None, target, df.index[-1])


def evaluate_ftf(ctx: Ctx, ltfs: list[str]) -> list[Setup]:
    out: list[Setup] = []
    for side in ("long", "short"):
        for ltf in ltfs:
            itf = "W" if ltf == "D" else "D"
            s = eval_ftf(ctx, ltf, itf, side)
            if s is not None:
                out.append(s)
    return out


def deck_combo(mtype: str, ltf: str) -> bool:
    return any(ltf in ltfs for _, ltfs in FTF_COMBOS[mtype])
