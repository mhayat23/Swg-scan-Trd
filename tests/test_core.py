import numpy as np
import pandas as pd
import pytest

from zoneswing import detect_zones, is_controlling, reward_risk, deeper_entry, position_size
from zoneswing.patterns import inside_candle, engulfing


def make_df(rows, start="2020-01-01", freq="D"):
    idx = pd.date_range(start, periods=len(rows), freq=freq)
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def drift(n, start=100.0, step=0.0):
    rows, p = [], start
    for _ in range(n):
        rows.append((p, p + 1.7, p - 0.3, p + 1.4))  # body is 70% of range, so not a base candle
        p += step
    return rows, p


def test_demand_zone_detected_and_strong():
    rows, p = drift(25)
    rows += [(p, p + 0.6, p - 0.6, p + 0.1), (p + 0.1, p + 0.7, p - 0.5, p)]  # 2-candle base
    rows += [(p, p + 9.2, p - 0.2, p + 9.0)]                                 # explosive leg-out
    rows += [(p + 9, p + 13, p + 8.8, p + 12)]                               # follow-through
    rows += [(p + 12, p + 13, p + 11, p + 12.5)] * 3
    z = detect_zones(make_df(rows), "demand")
    assert z, "expected a zone"
    best = z[0]
    assert best.base_len == 2 and best.strength == "strong"
    assert best.distal == pytest.approx(p - 0.6)
    assert best.fresh and best.active


def test_zone_violated_when_close_below_distal():
    rows, p = drift(25)
    rows += [(p, p + 0.6, p - 0.6, p + 0.1), (p, p + 9.2, p - 0.2, p + 9.0)]
    rows += [(p + 9, p + 9.5, p - 3, p - 2)] + [(p - 2, p - 1, p - 3, p - 2)] * 3
    assert detect_zones(make_df(rows), "demand") == []


def test_supply_zone_mirror():
    rows, p = drift(25)
    rows += [(p, p + 0.6, p - 0.6, p - 0.1), (p, p + 0.2, p - 9.2, p - 9.0)]
    rows += [(p - 9, p - 8.8, p - 13, p - 12)] + [(p - 12, p - 11, p - 13, p - 12)] * 3
    z = detect_zones(make_df(rows), "supply")
    assert z and z[0].kind == "supply" and z[0].strength == "strong"


def test_controlling():
    rows, p = drift(25)
    rows += [(p, p + 0.6, p - 0.6, p + 0.1), (p, p + 9.2, p - 0.2, p + 9.0)] + [(p + 9, p + 10, p + 8, p + 9)] * 3
    z = detect_zones(make_df(rows), "demand")[0]
    assert is_controlling(z.proximal, z)
    assert is_controlling(z.proximal * 1.02, z)
    assert not is_controlling(z.proximal * 1.10, z)
    assert not is_controlling(z.distal * 0.99, z)


def test_risk_math():
    assert reward_risk(100, 95, 110) == pytest.approx(2.0)
    e = deeper_entry(stop=95, target=110, rr=2.0)
    assert reward_risk(e, 95, 110) == pytest.approx(2.0)
    assert deeper_entry(stop=105, target=90, rr=2.0) == pytest.approx(100.0)  # short
    assert position_size(10_000, 0.75, 100, 95) == 15


def test_inside_candle_long():
    df = make_df([(100, 111, 99, 110), (105, 108, 102, 106)])
    sig = inside_candle(df, "long")
    assert sig and sig["entry"] == 108 and sig["stop"] == 102
    assert inside_candle(make_df([(100, 111, 99, 110), (105, 112, 102, 106)]), "long") is None


def test_bullish_engulf():
    df = make_df([(110, 111, 100, 101), (100, 112, 99, 111.5)])
    sig = engulfing(df, "long")
    assert sig and sig["stop"] == 99
    wick = make_df([(110, 111, 100, 101), (100, 120, 99, 111)])
    assert engulfing(wick, "long") is None
