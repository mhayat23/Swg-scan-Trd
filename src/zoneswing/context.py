"""Per-market context: higher-time-frame zones, trends, flags, priority and "room" helpers."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .indicators import atr
from .params import P, Params
from .trend import prior_level_in_zone, trend_of, trendline_through_zone
from .zones import Zone, detect_zones, ema

PRIO_RANK = {"": 0, "A": 1, "AA": 2, "AAA": 3}
QUAL_RANK = {"low": 0, "average": 1, "best": 2}


@dataclass
class Ctx:
    name: str
    mtype: str
    frames: dict
    price: float
    atr_d: float
    ema_d: float
    zones: dict                       # "M" | "W" | "D" -> active zones of both kinds
    trend: dict                       # "M" | "W" | "D" -> "up" | "down" | "sideways"
    controlling: set = field(default_factory=set)   # ids of zones treated as controlling
    p: Params = P
    cache: dict = field(default_factory=dict)

    # ---- zone sets ---------------------------------------------------------
    @property
    def wm(self) -> list[Zone]:
        return [z for tf in ("W", "M") for z in self.zones.get(tf, []) if z.active]

    @property
    def buf(self) -> float:
        return self.p.react_atr * self.atr_d

    def in_band(self, z: Zone, price: float) -> bool:
        """Price inside the zone, or up to `react_atr` daily ATR on the open side of its proximal line."""
        if z.kind == "demand":
            return z.distal <= price <= z.proximal + self.buf
        return z.proximal - self.buf <= price <= z.distal

    @staticmethod
    def inside(z: Zone, price: float) -> bool:
        return z.lo <= price <= z.hi

    def reacting(self, kind: str, price: float | None = None, good_only: bool = True) -> list[Zone]:
        """Weekly/monthly zones of `kind` that price is at or reacting from (first or second touch)."""
        pr = self.price if price is None else price
        out = [z for z in self.wm if z.kind == kind and z.tests <= 1 and self.in_band(z, pr)]
        if good_only:
            out = [z for z in out if z.quality in ("best", "average")]
        return out

    def pick_zone(self, side: str, price: float | None = None) -> Zone | None:
        kind = "demand" if side == "long" else "supply"
        zs = self.reacting(kind, price)
        if not zs:
            return None
        return max(zs, key=lambda z: (QUAL_RANK[z.quality], PRIO_RANK[self.priority(z)[0]], z.leg_idx))

    def opposing_inside(self, side: str, price: float) -> list[Zone]:
        opp = "supply" if side == "long" else "demand"
        return [z for z in self.wm if z.kind == opp and self.inside(z, price)]

    # ---- priority (deck: A / AA / AAA) ---------------------------------------
    def confluence(self, z: Zone) -> int:
        """Number of price-action concepts (0-2) that line up with a weekly/monthly zone:
        previous resistance/support inside it, and a trendline through it."""
        key = ("conf", id(z))
        if key in self.cache:
            return self.cache[key]
        n = 0
        df = self.frames.get(z.timeframe)
        if df is not None and len(df) > 30:
            if prior_level_in_zone(df, z.kind, z.proximal, z.distal, z.base_idx):
                n += 1
            if trendline_through_zone(df, z.kind, z.proximal, z.distal, float(atr(df).iloc[-1])):
                n += 1
        self.cache[key] = n
        return n

    def priority(self, z: Zone) -> tuple[str, int]:
        """('', 'A', 'AA' or 'AAA', confluence count). Best-quality zone: 1 concept = A, 2 = AA.
        Controlling zone: none = A, 1 = AA, 2 = AAA."""
        n = self.confluence(z)
        lab = ""
        if z.quality == "best":
            lab = {0: "", 1: "A"}.get(n, "AA")
        if id(z) in self.controlling:
            c = {0: "A", 1: "AA"}.get(n, "AAA")
            if PRIO_RANK[c] > PRIO_RANK[lab]:
                lab = c
        return lab, n

    # ---- EMA 20 (daily) ----------------------------------------------------
    def extended(self, side: str, price: float) -> bool:
        gap = (self.ema_d - price) if side == "long" else (price - self.ema_d)
        return gap >= self.p.ext_atr * self.atr_d

    def ema_support_or_extended(self, side: str, price: float) -> bool:
        if self.extended(side, price):
            return True
        gap = (price - self.ema_d) if side == "long" else (self.ema_d - price)
        return -0.5 * self.atr_d <= gap <= self.p.support_atr * self.atr_d

    # ---- room to the opposing level ------------------------------------------
    def blocking_level(self, side: str, entry: float, intraday: bool, use_ema: bool = True):
        """Nearest opposing zone proximal line (or EMA 20 daily if price is extended) in the trade
        direction. Deck: intraday entries (here 1h to 12h) must exit before daily/weekly/monthly zones, daily entries
        before weekly/monthly zones. Returns (price, label) or None."""
        tfs = ("D", "W", "M") if intraday else ("W", "M")
        opp = "supply" if side == "long" else "demand"
        cands = []
        for tf in tfs:
            for z in self.zones.get(tf, []):
                if not z.active or z.kind != opp:
                    continue
                if side == "long" and z.hi > entry:
                    cands.append((z.proximal, z.label()))
                if side == "short" and z.lo < entry:
                    cands.append((z.proximal, z.label()))
        if use_ema and self.extended(side, entry):
            if (side == "long" and self.ema_d > entry) or (side == "short" and self.ema_d < entry):
                cands.append((self.ema_d, "EMA20(D)"))
        if not cands:
            return None
        return min(cands) if side == "long" else max(cands)


def _controlling(zones: dict) -> set:
    """Heuristic (the deck slides do not define 'controlling zone'): per weekly/monthly timeframe and kind, the
    latest active strong zone whose leg-out broke at least one swing pivot and that has been tested at most once."""
    out = set()
    for tf in ("W", "M"):
        for kind in ("demand", "supply"):
            cands = [z for z in zones.get(tf, []) if z.kind == kind and z.active and z.strength == "strong"
                     and z.achievement >= 1 and z.tests <= 1]
            if cands:
                out.add(id(max(cands, key=lambda z: z.leg_idx)))
    return out


def build_ctx(name: str, mtype: str, frames: dict, p: Params = P) -> Ctx:
    d, w, m = frames.get("D"), frames.get("W"), frames.get("M")
    if d is None or w is None or m is None or len(d) < 120 or len(w) < 40 or len(m) < 24:
        raise ValueError("not enough daily/weekly/monthly history")
    fine = frames.get("1h")
    src = fine if fine is not None and len(fine) else d
    price = float(src["close"].iloc[-1])
    zones = {}
    for tf in ("M", "W", "D"):
        zs: list[Zone] = []
        for kind in ("demand", "supply"):
            zs += detect_zones(frames[tf], kind, tf, ema_tol_atr=1.0)
        zones[tf] = zs
    trend = {"M": trend_of(m, k=1), "W": trend_of(w, k=2), "D": trend_of(d, k=2)}
    return Ctx(name, mtype, frames, price, float(atr(d).iloc[-1]), float(ema(d["close"]).iloc[-1]),
               zones, trend, _controlling(zones), p)


def flag_for(ctx: Ctx) -> tuple[str, list[Zone]]:
    """Deck flags: green = reacting from a best/average weekly/monthly demand zone, red = supply zone,
    cyan = approaching one (alert distance)."""
    dz = ctx.reacting("demand")
    sz = ctx.reacting("supply")
    if dz and sz:
        return "mixed", dz + sz
    if dz:
        return "green", dz
    if sz:
        return "red", sz
    near = []
    for z in ctx.wm:
        if z.quality not in ("best", "average") or z.tests > 1:
            continue
        gap = (ctx.price - z.proximal) if z.kind == "demand" else (z.proximal - ctx.price)
        if 0 < gap <= ctx.p.alert_atr * ctx.atr_d:
            near.append(z)
    return ("cyan", near) if near else ("none", [])
