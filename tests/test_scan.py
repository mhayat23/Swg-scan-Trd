import numpy as np
import pandas as pd
import pytest

from zoneswing.patterns import pro_gap, rectangle_breakout
from zoneswing.markets import LTFS
from zoneswing.scan import all_setups_md, high_probability_md, scan_market


def frame(rows, start="2026-01-01", freq="D"):
    idx = pd.date_range(start, periods=len(rows), freq=freq)
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def test_pro_gap_long():
    rows = [(100, 101, 99, 100)] * 40
    p = 100.0
    for _ in range(6):                                           # six falling days
        rows.append((p, p + 0.3, p - 2.3, p - 2.0))
        p -= 2.0
    prev_high = rows[-1][1]
    gap_open = prev_high + 1.0                                   # real gap up
    rows.append((gap_open, gap_open + 3.0, gap_open - 0.2, gap_open + 2.6))   # strong reaction
    rows += [(gap_open + 2.6, gap_open + 4, gap_open + 2.0, gap_open + 3.0)] * 2   # stays above the gap
    sigs = pro_gap(frame(rows), "long")
    assert len(sigs) == 1
    assert sigs[0]["entry"] == pytest.approx(gap_open) and sigs[0]["stop"] < gap_open
    assert pro_gap(frame(rows), "short") == []
    tested = rows + [(gap_open + 3, gap_open + 3, gap_open - 0.5, gap_open + 1)]
    assert pro_gap(frame(tested), "long") == []                  # price came back, zone tested


def _range_rows(breakout):
    rows = []
    for i in range(80):
        c = 102.5 + 2.2 * np.sin(2 * np.pi * i / 12)
        rows.append((c, c + 0.5, c - 0.5, c))
    rows.append(breakout)
    return rows


def test_rectangle_breakout_long_and_rejections():
    good = rectangle_breakout(frame(_range_rows((105.0, 108.2, 104.9, 108.0))), "long")
    assert good and good["entry"] == 108.0 and good["stop"] == 104.9 and not good["volume_checked"]
    assert good["touches_res"] >= 2 and good["touches_sup"] >= 2 and good["span"] >= 10
    assert rectangle_breakout(frame(_range_rows((105.0, 112.0, 104.9, 108.0))), "long") is None   # long upper wick
    assert rectangle_breakout(frame(_range_rows((105.0, 105.2, 104.0, 104.4))), "long") is None    # no breakout


def synth(seed, hours=4000, days=3000):
    rng = np.random.default_rng(seed)
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    hidx = pd.date_range(end="2026-12-18 12:00", periods=hours, freq="h")
    hc = 100 * np.exp(np.cumsum(rng.normal(0, 0.003, hours)))
    ho = np.r_[hc[0], hc[:-1]]
    h = pd.DataFrame({"open": ho, "high": np.maximum(ho, hc) * 1.001, "low": np.minimum(ho, hc) * 0.999,
                      "close": hc, "volume": rng.integers(10, 100, hours).astype(float)}, index=hidx)
    didx = pd.date_range(end="2026-12-17", periods=days, freq="D")
    dc = 100 * np.exp(np.cumsum(rng.normal(0, 0.012, days)))
    do = np.r_[dc[0], dc[:-1]]
    d = pd.DataFrame({"open": do, "high": np.maximum(do, dc) * 1.004, "low": np.minimum(do, dc) * 0.996,
                      "close": dc, "volume": 1e6}, index=didx)
    return {"1h": h, **{tf: h.resample(tf).agg(agg).dropna() for tf in ("2h", "3h", "4h", "6h", "8h", "12h")}, "D": d,
            "W": d.resample("W-FRI").agg(agg).dropna(), "M": d.resample("MS").agg(agg).dropna()}


def test_scan_market_runs_and_writes_reports():
    results = []
    for seed in range(6):
        r = scan_market(f"SYN{seed}", synth(seed), "forex")
        assert r["flag"] in {"green", "red", "cyan", "mixed", "none"}
        for s in r["setups"]:
            assert s["tier"] in {"A+", "A", "B", "rejected"} and s["tf"] in set(LTFS)
            if s["tier"] != "rejected":
                assert not s["rejects"] and 0 <= s["score"] <= 100
        results.append(r)
    hp = high_probability_md(results, "test")
    assert "Shortlist" in hp and "A+" in hp
    assert "Rejected by the deck's rules" in all_setups_md(results, "test")


def test_scan_market_reports_missing_history():
    assert "error" in scan_market("X", {"D": synth(0)["D"].iloc[:50], "W": synth(0)["W"], "M": synth(0)["M"]})
