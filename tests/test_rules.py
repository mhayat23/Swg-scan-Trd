"""Deck-rule tests. Contexts are built by hand (zones and trends injected) so each rule is tested on its own."""
import numpy as np
import pandas as pd
import pytest

from zoneswing.context import Ctx
from zoneswing.ftf import eval_ftf
from zoneswing.params import Params
from zoneswing.scan import apply_lifecycle, shortlist
from zoneswing.setups import Setup, eval_ema820, eval_inside
from zoneswing.trend import (anticipated_trend, efficiency_ratio, find_trendline, pivot_idx, round_level_near,
                             trend_of)
from zoneswing.patterns import trendline_breakout
from zoneswing.zones import Zone, detect_zones

TS = pd.Timestamp("2026-01-01")


def Z(kind, tf, prox, dist, quality="best", tests=0, strength="strong", **kw):
    return Zone(kind=kind, timeframe=tf, base_start=TS, leg_out=TS, proximal=prox, distal=dist, base_len=2,
                strength=strength, quality=quality, tests=tests, fresh=tests == 0, active=True,
                achievement=kw.get("achievement", 1), pattern=kw.get("pattern", "reversal"),
                leg_idx=kw.get("leg_idx", 10), base_idx=5, age=3)


def mk_ctx(frames, price, atr_d=2.0, ema_d=100.0, wm=(), d=(), trend=None, controlling=(), mtype="forex", p=None):
    zones = {"M": [z for z in wm if z.timeframe == "M"], "W": [z for z in wm if z.timeframe == "W"], "D": list(d)}
    kw = {"p": p} if p is not None else {}
    return Ctx("T", mtype, frames, price, atr_d, ema_d, zones, trend or {"M": "up", "W": "up", "D": "up"},
               {id(z) for z in controlling}, **kw)


def ohlc_from_close(c, start="2026-01-01", freq="D", wick=0.2):
    c = np.asarray(c, float)
    o = np.r_[c[0], c[:-1]]
    idx = pd.date_range(start, periods=len(c), freq=freq)
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + wick, "low": np.minimum(o, c) - wick,
                         "close": c, "volume": 100.0}, index=idx)


# ------------------------------------------------------------------ structure helpers
def test_trend_and_anticipated_trend():
    i = np.arange(200)
    up = ohlc_from_close(100 + 0.3 * i + 3 * np.sin(2 * np.pi * i / 25))
    down = ohlc_from_close(200 - 0.3 * i + 3 * np.sin(2 * np.pi * i / 25))
    flat = ohlc_from_close(100 + 3 * np.sin(2 * np.pi * i / 25))
    assert trend_of(up) == "up" and trend_of(down) == "down" and trend_of(flat) == "sideways"
    pl = pivot_idx(up, "low", 2)
    l1, l0 = up["low"].iloc[pl[-1]], up["low"].iloc[pl[-2]]
    assert anticipated_trend(up, l1 + 1, "long") == "up"
    assert anticipated_trend(up, (l1 + l0) / 2, "long") == "sideways"
    assert anticipated_trend(up, l0 - 1, "long") == "down"
    assert anticipated_trend(down, 1e9, "short") == "up"


def test_efficiency_ratio_and_round_level():
    assert efficiency_ratio(pd.Series(np.arange(30.0))) == pytest.approx(1.0)
    assert efficiency_ratio(pd.Series([1.0, 2.0] * 15)) < 0.1
    assert round_level_near(2650.0, 5.0) and not round_level_near(2637.0, 5.0)
    assert round_level_near(1.0500, 0.004) and round_level_near(100000.0, 800.0)


def _descending_line_frame():
    x = np.arange(100)
    line = 120 - 0.1 * x
    highs = line - 1.0
    for p in (10, 25, 40, 55, 70):
        highs[p] = line[p]
    close = highs - 0.8
    df = pd.DataFrame({"open": close, "high": highs, "low": close - 0.5, "close": close, "volume": 100.0},
                      index=pd.date_range("2026-01-01", periods=100, freq="4h"))
    return df, line


def test_trendline_and_breakout():
    df, line = _descending_line_frame()
    ln = find_trendline(df, "resistance", 1.0)
    assert ln is not None and len(ln.touches) >= 3 and ln.slope == pytest.approx(-0.1, abs=0.02)
    # breakout candle one bar after the pivots end: line is at 110 there
    br = pd.DataFrame([(110.2, 111.7, 110.1, 111.5, 200.0)], columns=df.columns,
                      index=[df.index[-1] + pd.Timedelta(hours=4)])
    sig = trendline_breakout(pd.concat([df, br]), "long")
    assert sig and sig["entry"] == 111.5 and sig["stop"] == 110.1 and sig["touches"] >= 3
    weak = br.copy()
    weak["volume"] = 50.0
    assert trendline_breakout(pd.concat([df, weak]), "long") is None            # no volume increase
    wick = br.copy()
    wick["high"] = 118.0
    assert trendline_breakout(pd.concat([df, wick]), "long") is None            # opposite reaction


# ------------------------------------------------------------------ context helpers
def test_reacting_priority_and_room():
    dz = Z("demand", "W", 100, 95)
    low = Z("demand", "W", 100, 95, quality="low")
    tested = Z("demand", "M", 100, 95, tests=2)
    sz_w, sz_d = Z("supply", "W", 120, 125), Z("supply", "D", 110, 112, quality="low")
    ctx = mk_ctx({}, 101.0, atr_d=2.0, ema_d=100.0, wm=[dz, low, tested, sz_w], d=[sz_d], controlling=[dz])
    assert ctx.reacting("demand") == [dz]                                   # low quality and twice-tested are out
    assert len(ctx.reacting("demand", good_only=False)) == 2
    assert ctx.reacting("demand", 105.0) == []                              # more than 2 daily ATR above the zone
    assert ctx.priority(dz) == ("A", 0)                                     # controlling, no confluence = A
    assert ctx.blocking_level("long", 101, intraday=True)[0] == 110          # daily zone counts for intraday entries
    assert ctx.blocking_level("long", 101, intraday=False)[0] == 120         # but not for daily entries
    assert ctx.blocking_level("long", 101, intraday=False, use_ema=True)[0] == 120
    far = mk_ctx({}, 101.0, atr_d=2.0, ema_d=110.0, wm=[sz_w])
    assert far.extended("long", 101) and far.blocking_level("long", 101, False)[1] == "EMA20(D)"


# ------------------------------------------------------------------ inside candle
def _inside_frame(trending=True, seed=0):
    rng = np.random.default_rng(seed)
    n = 80
    c = (np.linspace(80, 100, n) if trending else 100 + rng.normal(0, 0.05, n)) + rng.normal(0, 0.15, n)
    df = ohlc_from_close(c, start="2026-12-10", freq="4h", wick=0.25)
    df.iloc[-1, df.columns.get_loc("close")] = 100.0
    rows = [(100.0, 104.0, 99.8, 103.5, 100.0), (103.0, 103.2, 101.5, 102.8, 100.0)]   # mother, inside
    idx = pd.date_range(df.index[-1] + pd.Timedelta(hours=4), periods=2, freq="4h")
    return pd.concat([df, pd.DataFrame(rows, columns=df.columns, index=idx)])


def test_inside_candle_valid_and_rejections():
    df = _inside_frame()
    dz = Z("demand", "W", 100, 96)
    ctx = mk_ctx({"4h": df}, 103.2, wm=[dz, Z("supply", "W", 120, 125)])
    s = eval_inside(ctx, "4h", "long")
    assert s and s.tier != "rejected" and s.status == "ok" and s.order == "stop"
    assert s.entry == pytest.approx(103.2) and s.stop == pytest.approx(101.5) and s.room_rr > 5
    assert s.target == pytest.approx(103.2 + 2 * 1.7)
    assert "weekly/monthly zone" in " ".join(s.why + s.missing)

    none = eval_inside(mk_ctx({"4h": df}, 103.2), "4h", "long")                       # no zone to react from
    assert none.tier == "rejected" and any("not reacting from" in r for r in none.rejects)

    inside_opp = eval_inside(mk_ctx({"4h": df}, 103.2, wm=[dz, Z("supply", "W", 102, 104)]), "4h", "long")
    assert inside_opp.tier == "rejected" and any("inside the opposing" in r for r in inside_opp.rejects)

    short = eval_inside(mk_ctx({"4h": df}, 103.2, wm=[dz]), "4h", "short")           # green mother candle: no short
    assert short is None

    flat = eval_inside(ctx_flat := mk_ctx({"4h": _inside_frame(trending=False)}, 103.2, wm=[dz]), "4h", "long")
    assert flat is not None and any("sideways" in r for r in flat.rejects)


def test_inside_candle_deeper_entry_when_room_is_short():
    df = _inside_frame()
    ctx = mk_ctx({"4h": df}, 103.2, wm=[Z("demand", "W", 100, 96), Z("supply", "W", 106, 110)])
    s = eval_inside(ctx, "4h", "long")
    assert s.status == "deeper" and s.tier != "rejected"
    assert s.stop < s.deeper_entry < s.entry
    assert (s.target - s.deeper_entry) / (s.deeper_entry - s.stop) == pytest.approx(2.0)


def test_deck_time_frame_is_a_label_only(monkeypatch):
    from zoneswing.params import DECK_ENTRY_TFS
    monkeypatch.setitem(DECK_ENTRY_TFS, "forex", {"6h"})                  # (the deck's real forex set is 2h, 4h, D)
    df = _inside_frame()
    ctx = mk_ctx({"6h": df, "8h": df}, 103.2, wm=[Z("demand", "W", 100, 96)])
    on, off = eval_inside(ctx, "6h", "long"), eval_inside(ctx, "8h", "long")
    assert on.deck_tf and not off.deck_tf
    assert off.score == on.score and off.tier == on.tier


def test_deck_time_frames_per_market_type():
    from zoneswing.params import DECK_ENTRY_TFS
    assert DECK_ENTRY_TFS["forex"] == DECK_ENTRY_TFS["crypto"] == {"2h", "4h", "D"}
    assert DECK_ENTRY_TFS["commodity"] == {"1h", "2h", "D"}


# ------------------------------------------------------------------ EMA 8/20
def _ema_frame():
    c = list(100 + 0.5 * np.arange(80))
    c += [c[-1] - 1.0, c[-1] - 1.0 + 1.5]                 # pull-back day, then higher close
    df = ohlc_from_close(c, wick=0.3)
    df.iloc[-2, df.columns.get_loc("low")] = c[-2] - 8    # day 1 dips through EMA 20
    df.iloc[-2, df.columns.get_loc("open")] = c[-3] + 0.2
    df.iloc[-2, df.columns.get_loc("high")] = c[-3] + 0.4
    return df


def test_ema_8_20_rules():
    df = _ema_frame()
    ctx = mk_ctx({"D": df}, float(df["close"].iloc[-1]), trend={"M": "up", "W": "up", "D": "up"})
    s = eval_ema820(ctx, "long")
    assert s and s.tier != "rejected" and s.tf == "D" and s.deck_tf
    wrong_trend = eval_ema820(mk_ctx({"D": df}, float(df["close"].iloc[-1]), trend={"M": "up", "W": "up", "D": "sideways"}), "long")
    assert wrong_trend.tier == "rejected" and any("daily trend" in r for r in wrong_trend.rejects)
    px = float(df["close"].iloc[-1])
    opposed = eval_ema820(mk_ctx({"D": df}, px, wm=[Z("supply", "W", px - 1, px + 3)]), "long")
    assert opposed.tier == "rejected" and any("opposing weekly/monthly zone" in r for r in opposed.rejects)
    in_dz = eval_ema820(mk_ctx({"D": df}, px, wm=[Z("demand", "W", px + 1, px - 4)]), "long")
    assert in_dz.score > s.score                                                      # inside a weekly DZ scores higher


# ------------------------------------------------------------------ Follow the Footprints
def _zigzag_daily(points, end="2026-12-17"):
    xs = np.arange(points[-1][0] + 1)
    c = np.interp(xs, [p[0] for p in points], [p[1] for p in points])
    return ohlc_from_close(c, start=pd.Timestamp(end) - pd.Timedelta(days=len(c) - 1), wick=0.3)


UP_D = [(0, 82), (15, 92), (30, 86), (45, 100), (60, 93), (75, 108), (90, 97), (104, 109)]


def _ltf_demand_frame():
    rows, c = [], 101.0
    for i in range(100):                                                   # range with pivot highs near 102.6
        c2 = 101 + 1.5 * np.sin(2 * np.pi * i / 16)
        rows.append((c, max(c, c2) + 0.1, min(c, c2) - 0.1, c2))
        c = c2
    for _ in range(10):                                                    # fall into the base
        rows.append((c, c + 0.05, c - 0.40, c - 0.35))
        c -= 0.35
    rows.append((99.0, 99.5, 98.6, 99.1))                                  # two base candles
    rows.append((99.1, 99.4, 98.7, 99.0))
    rows.append((99.0, 105.1, 98.9, 105.0))                                # explosive leg-out
    rows.append((105.0, 106.0, 104.9, 105.9))                              # follow-through
    for _ in range(8):                                                     # stays far above the zone
        rows.append((105.9, 106.1, 105.7, 105.9))
    idx = pd.date_range(end="2026-12-18 12:00", periods=len(rows), freq="4h")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx).assign(volume=100.0)


def _mirror(df):
    m = pd.DataFrame({"open": 200 - df["open"], "high": 200 - df["low"], "low": 200 - df["high"],
                      "close": 200 - df["close"]}, index=df.index)
    m["volume"] = 100.0
    return m


def test_zone_facts_achievement_tests_pattern():
    df = _ltf_demand_frame()
    z = detect_zones(df, "demand", "4h")
    zone = max(z, key=lambda q: q.leg_idx)
    assert zone.proximal == pytest.approx(99.1) and zone.distal == pytest.approx(98.6)
    assert zone.strength == "strong" and zone.achievement >= 1 and zone.tests == 0 and zone.pattern == "reversal"
    assert "follow-through" in zone.reasons
    retest = pd.concat([df, pd.DataFrame([(105.9, 106.0, 99.0, 99.5, 100.0), (99.5, 105.0, 99.4, 104.9, 100.0),
                                          (104.9, 105.0, 99.05, 99.5, 100.0)], columns=df.columns,
                                         index=pd.date_range(df.index[-1] + pd.Timedelta(hours=4), periods=3, freq="4h"))])
    again = max(detect_zones(retest, "demand", "4h"), key=lambda q: q.leg_idx)
    assert again.tests == 2 and not again.fresh


def _ftf_ctx(side="long", up_d=UP_D, htf=None, extra_wm=()):
    p = Params(ftf_near_atr=12.0)
    ltf, d = _ltf_demand_frame(), _zigzag_daily(up_d)
    if side == "short":
        ltf, d = _mirror(ltf), _mirror(d)
    htf = htf or (Z("demand", "W", 100, 96) if side == "long" else Z("supply", "W", 100, 104))
    tr = "up" if side == "long" else "down"
    return mk_ctx({"4h": ltf, "D": d}, float(ltf["close"].iloc[-1]), atr_d=2.0, ema_d=104.0 if side == "long" else 96.0,
                  wm=[htf, *extra_wm], trend={"M": tr, "W": tr, "D": tr}, p=p)


def test_ftf_long_follows_the_ten_rules():
    s = eval_ftf(_ftf_ctx("long"), "4h", "D", "long")
    assert s and s.tier != "rejected" and s.order == "limit" and s.strategy == "ftf"
    assert s.entry == pytest.approx(99.1) and s.stop < 98.6
    assert s.room_rr > 3 and s.target == pytest.approx(s.entry + 2 * (s.entry - s.stop))
    assert any("best-quality FTF" in w for w in s.why)


def test_ftf_short_is_the_mirror_image():
    s = eval_ftf(_ftf_ctx("short"), "4h", "D", "short")
    assert s and s.tier != "rejected" and s.side == "short"
    assert s.entry == pytest.approx(100.9) and s.stop > 101.4


def test_ftf_rejections():
    down_d = [(0, 130), (15, 120), (30, 126), (45, 112), (60, 119), (75, 104), (90, 115), (104, 103)]
    r = eval_ftf(_ftf_ctx("long", up_d=down_d), "4h", "D", "long")
    assert r.tier == "rejected" and any("trend is down" in x for x in r.rejects)
    near_sz = _ftf_ctx("long", extra_wm=[Z("supply", "W", 100.2, 104)])        # only ~1.8R to a weekly supply zone
    r2 = eval_ftf(near_sz, "4h", "D", "long")
    assert r2.tier == "rejected" and any("deck needs 2:1" in x for x in r2.rejects)
    coming = _ftf_ctx("long", extra_wm=[Z("supply", "M", 100.0, 108)])          # price sits inside a monthly supply zone
    r3 = eval_ftf(coming, "4h", "D", "long")
    assert r3.tier == "rejected" and any("opposing weekly/monthly zone" in x for x in r3.rejects)
    no_htf = _ftf_ctx("long", htf=Z("demand", "W", 80, 76))
    no_htf.trend = {"M": "sideways", "W": "sideways", "D": "up"}
    r4 = eval_ftf(no_htf, "4h", "D", "long")
    assert r4.tier == "rejected" and any("no best/average weekly/monthly" in x for x in r4.rejects)


def test_ftf_intraday_room_check_includes_daily_zones():
    ctx = _ftf_ctx("long")
    ctx.zones["D"] = [Z("supply", "D", 100.2, 104)]                             # only ~1.8R to an opposing Daily zone
    r = eval_ftf(ctx, "4h", "D", "long")
    assert r.tier == "rejected" and any("R to" in x and "D SZ" in x for x in r.rejects)
    free = eval_ftf(_ftf_ctx("long"), "4h", "D", "long")                        # same market without the Daily zone
    assert free.tier != "rejected"


def test_ftf_zone_must_be_recent_and_fresh():
    ctx = _ftf_ctx("long")
    df = ctx.frames["4h"]
    def aged(bars):                                   # price stays just above the zone, so only the age changes
        return pd.concat([df, pd.DataFrame([(99.6, 99.8, 99.4, 99.6, 100.0)] * bars, columns=df.columns,
                                           index=pd.date_range(df.index[-1] + pd.Timedelta(hours=4), periods=bars, freq="4h"))])
    ctx.frames["4h"] = aged(15)                       # zone is 24 four-hour bars (4 days) old: inside the 5-day limit (30 bars)
    assert eval_ftf(ctx, "4h", "D", "long") is not None
    ctx.frames["4h"] = aged(30)                       # 39 bars = 6.5 days old: past the 5-day limit, no candidate
    assert eval_ftf(ctx, "4h", "D", "long") is None


def test_recent_zone_limits_per_time_frame():
    from zoneswing.params import BARS_PER_DAY, ZONE_RECENT_DAYS
    assert {tf: ZONE_RECENT_DAYS[tf] for tf in ("1h", "2h", "4h")} == {"1h": 5, "2h": 5, "4h": 5}
    assert {tf: ZONE_RECENT_DAYS[tf] for tf in ("3h", "6h", "8h", "12h")} == {"3h": 10, "6h": 10, "8h": 10, "12h": 10}
    assert ZONE_RECENT_DAYS["D"] == 15
    limits = {tf: ZONE_RECENT_DAYS[tf] * BARS_PER_DAY[tf] for tf in ZONE_RECENT_DAYS}
    assert limits == {"1h": 120, "2h": 60, "4h": 30, "3h": 80, "6h": 40, "8h": 30, "12h": 20, "D": 15}


# ------------------------------------------------------------------ lifecycle and shortlist
def _setup(side="long", entry=103.0, stop=101.0, order="stop", **kw):
    return Setup(market="X", tf="4h", strategy="inside_candle", side=side, entry=entry, stop=stop, order=order,
                 tier="A", score=60, pattern_time="2026-12-18 08:00", **kw)


def _bars(rows, start="2026-12-18 12:00"):
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"],
                        index=pd.date_range(start, periods=len(rows), freq="h"))


def test_lifecycle_pending_triggered_and_invalid():
    pend, trig, dead = _setup(), _setup(), _setup()
    apply_lifecycle([pend], _bars([(102, 102.5, 101.5, 102)]))
    apply_lifecycle([trig], _bars([(102, 102.5, 101.5, 102), (102, 103.5, 102, 103.2)]))
    apply_lifecycle([dead], _bars([(102, 102.5, 100.9, 101), (101, 104, 101, 103.5)]))      # stop hit first
    assert pend.state == "pending" and pend.tier == "A"
    assert trig.state == "triggered"
    assert dead.state == "invalid" and dead.tier == "rejected" and any("before the entry" in r for r in dead.rejects)
    lim_ok, lim_dead = _setup(entry=99.1, stop=98.0, order="limit"), _setup(entry=99.1, stop=98.0, order="limit")
    apply_lifecycle([lim_ok], _bars([(100, 100.2, 99.0, 99.5)]))
    apply_lifecycle([lim_dead], _bars([(100, 100.2, 97.9, 98.5)]))
    assert lim_ok.state == "triggered" and lim_dead.state == "invalid"
    short = _setup(side="short", entry=99.0, stop=101.0)
    apply_lifecycle([short], _bars([(100, 100.5, 98.9, 99.2)]))
    assert short.state == "triggered"
    bars_before = _setup()
    apply_lifecycle([bars_before], _bars([(102, 90, 80, 85)], start="2026-12-18 09:00"))     # before the pattern closed
    assert bars_before.state == "pending"


def test_shortlist_max_two_per_side_one_per_market():
    def d(m, side, score, tier="A+", state="pending"):
        return {"market": m, "side": side, "score": score, "tier": tier, "state": state}
    rows = [d("A", "long", 90), d("A", "long", 80), d("B", "long", 75), d("C", "long", 70), d("D", "short", 60, "A"),
            d("E", "short", 55, "B"), d("F", "long", 99, "A+", "triggered")]
    out = shortlist(rows)
    assert [(s["market"], s["side"]) for s in out] == [("A", "long"), ("B", "long"), ("D", "short")]
