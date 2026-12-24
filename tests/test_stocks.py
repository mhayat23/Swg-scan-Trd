"""Stocks repo: list, data loading, frames, the short-selling filter, the breakout stop and a full demo run."""
import json
import numpy as np
import pandas as pd
import pytest

from zoneswing.stocks import data as sd
from zoneswing.stocks.demo import make_demo
from zoneswing.stocks.universe import LTFS, MARKETS, region_of, tfs_for
from zoneswing.params import DECK_ENTRY_TFS, FTF_COMBOS, P, Params, ZONE_RECENT_DAYS
from zoneswing.scan import scan_market
from zoneswing.setups import _breakout_common
from zoneswing.stocks.scan import P_STOCK, main
from test_rules import Z, mk_ctx, ohlc_from_close


def test_stock_list_is_30_us_30_uae_30_psx():
    assert len(MARKETS) == 90
    names = [m["name"] for m in MARKETS]
    assert len(set(names)) == 90
    by = {r: [m for m in MARKETS if m["region"] == r] for r in ("US", "UAE", "PSX")}
    assert {r: len(v) for r, v in by.items()} == {"US": 30, "UAE": 30, "PSX": 30}
    assert all(m["name"].endswith(".KA") for m in by["PSX"]) and all(m["name"].endswith(".AE") for m in by["UAE"])
    assert all(m["type"] == "stock" and m["source"] == "stocks" for m in MARKETS)
    assert {"GOOG", "GOOGL", "MSFT", "AMZN", "META"} <= set(names)


def test_region_and_time_frames():
    assert (region_of("HUBC.KA"), region_of("EMAAR.AE"), region_of("AAPL")) == ("PSX", "UAE", "US")
    assert LTFS == ["D"] and tfs_for("stock") == ["D"]
    assert DECK_ENTRY_TFS["stock"] == {"D"} and FTF_COMBOS["stock"] == [("W", ["D"])]
    assert ZONE_RECENT_DAYS["D"] == 15


def test_breakout_stop_is_the_breakout_candle_for_stocks_only():
    assert P_STOCK.breakout_stop_beyond_zone is False and P.breakout_stop_beyond_zone is True   # markets tabs unchanged
    df = ohlc_from_close(np.linspace(95, 100, 60))
    raw = {"entry": 100.5, "stop": 99.8, "volume_checked": False}

    def stop_for(flag):
        ctx = mk_ctx({"D": df}, 100.5, atr_d=2.0, ema_d=100.0, wm=[Z("demand", "W", 101.0, 99.5)],
                     p=Params(breakout_stop_beyond_zone=flag, stop_extra_atr=0.0))
        return _breakout_common(ctx, df, "D", "long", raw, "rectangle_breakout", lambda card: None).stop

    assert stop_for(False) == pytest.approx(99.8)           # exactly the breakout candle's low
    assert stop_for(True) < 99.5                            # the markets repos move it beyond the zone


def test_manual_csv_investing_format(tmp_path):
    f = tmp_path / "SPACE42.AE.csv"
    f.write_text('"Date","Price","Open","High","Low","Vol.","Change %"\n'
                 '"12/17/2026","1.50","1.48","1.52","1.47","1.2M","1%"\n"12/16/2026","1.48","1.46","1.50","1.45","350K","0%"\n')
    df = sd.read_manual_csv(f)
    assert list(df.index) == [pd.Timestamp("2026-12-16"), pd.Timestamp("2026-12-17")]
    assert df["volume"].iloc[-1] == pytest.approx(1.2e6) and df["close"].iloc[-1] == pytest.approx(1.5)


def test_load_history_order_merge_and_failure(tmp_path, monkeypatch):
    cfg = {"history_years": 15}
    auto = make_demo("X", pd.Timestamp("2026-12-18"), years=2)
    monkeypatch.setattr(sd, "fetch_yahoo", lambda t, y: auto)
    monkeypatch.setattr(sd, "fetch_psx", lambda t: None)
    df, src, note = sd.load_history("AAPL", cfg, tmp_path)
    assert src == "Yahoo" and df.equals(auto) and note == ""
    df, src, _ = sd.load_history("HUBC.KA", cfg, tmp_path)           # PSX portal first, then Yahoo
    assert src == "Yahoo"
    monkeypatch.setattr(sd, "fetch_yahoo", lambda t, y: None)
    df, src, note = sd.load_history("HUBC.KA", cfg, tmp_path)
    assert df is None and src == "none" and "data/HUBC.KA.csv" in note
    manual = auto.iloc[:200]
    manual.assign(close=manual["close"]).rename_axis("Date").reset_index().to_csv(tmp_path / "HUBC.KA.csv", index=False)
    df, src, note = sd.load_history("HUBC.KA", cfg, tmp_path)
    assert src == "CSV" and len(df) == 200 and "CSV only" in note


def test_build_stock_frames_drops_forming_week_and_month():
    d = make_demo("Y", pd.Timestamp("2026-12-17"), years=4)             # last candle: Wed 2026-12-16
    fr = sd.build_stock_frames(d, now=pd.Timestamp("2026-12-17 02:30"))
    assert set(fr) == {"D", "W", "M"}
    assert fr["D"].index[-1] == pd.Timestamp("2026-12-16")
    assert fr["W"].index[-1] < pd.Timestamp("2026-12-16") and fr["W"].index[-1].dayofweek == 4   # last completed Friday
    assert fr["M"].index[-1] == pd.Timestamp("2026-11-01")              # December still forming
    assert fr["W"]["high"].iloc[-1] >= fr["D"]["high"].loc[fr["W"].index[-1] - pd.Timedelta(days=4):fr["W"].index[-1]].max() - 1e-9


def test_non_us_stocks_get_no_short_setups():
    longs_only_seen = shorts_seen = 0
    for t in ("AAPL", "MSFT", "NVDA", "KO", "XOM", "HD", "UNH", "V"):
        fr = sd.build_stock_frames(make_demo(t, pd.Timestamp("2026-12-18"), years=15), now=pd.Timestamp("2026-12-18 02:30"))
        both = scan_market(t, fr, "stock", ltfs=["D"])
        only_long = scan_market(t, fr, "stock", ltfs=["D"], allow_short=False)
        shorts_seen += sum(s["side"] == "short" for s in both.get("setups", []))
        assert all(s["side"] == "long" for s in only_long.get("setups", []))
        longs_only_seen += len(only_long.get("setups", []))
    assert longs_only_seen > 0


def test_short_history_is_reported_not_crashed():
    fr = sd.build_stock_frames(make_demo("Z", pd.Timestamp("2026-12-18"), years=1), now=pd.Timestamp("2026-12-18 02:30"))
    r = scan_market("NEW.AE", fr, "stock", ltfs=["D"], extra={"label": "New", "region": "UAE"})
    assert "history" in r["error"] and r["label"] == "New" and r["region"] == "UAE"


def test_full_demo_run_writes_every_file(tmp_path):
    out, site = tmp_path / "results", tmp_path / "docs"
    assert main(["--demo", "--only", "AAPL,MSFT,HUBC.KA,LUCK.KA,EMAAR.AE,DEWA.AE", "--out", str(out), "--site", str(site)]) == 0
    for f in ("markets_latest.json", "high_probability.md", "all_setups.md", "overview.md", "setups.csv"):
        assert (out / f).exists()
    page = (site / "stocks.html").read_text()
    assert "SAMPLE DATA" in page and "US stocks" in page and "UAE stocks" in page and "PSX stocks" in page
    data = json.loads((out / "markets_latest.json").read_text())
    rows = {r["market"]: r for r in data["results"]}
    assert set(rows) == {"AAPL", "MSFT", "HUBC.KA", "LUCK.KA", "EMAAR.AE", "DEWA.AE"}
    for t in ("HUBC.KA", "LUCK.KA", "EMAAR.AE", "DEWA.AE"):
        assert all(s["side"] == "long" for s in rows[t].get("setups", []))
    assert "No stocks" not in page


def test_uae_stock_tries_the_other_exchange_suffix_and_a_csv_override(tmp_path, monkeypatch):
    assert sd.yahoo_symbols("ADIB.AE") == ["ADIB.AE", "ADIB.AD"]
    assert sd.yahoo_symbols("AAPL") == ["AAPL"]
    assert sd.yahoo_symbols("X.AE", "X1.AD; X2.AD") == ["X1.AD", "X2.AD", "X.AE", "X.AD"]
    auto = make_demo("X", pd.Timestamp("2026-12-18"), years=2)
    tried = []

    def fake(sym, years):
        tried.append(sym)
        return auto if sym == "ADIB.AD" else None
    monkeypatch.setattr(sd, "fetch_yahoo", fake)
    df, src, note = sd.load_history("ADIB.AE", {"history_years": 15}, tmp_path)
    assert tried == ["ADIB.AE", "ADIB.AD"] and src == "Yahoo ADIB.AD" and df.equals(auto)
    monkeypatch.setattr(sd, "fetch_yahoo", lambda s, y: None)
    df, src, note = sd.load_history("ADIB.AE", {"history_years": 15}, tmp_path)
    assert df is None and "tried ADIB.AE, ADIB.AD" in note and "data/ADIB.AE.csv" in note


def test_twelvedata_fallback_for_uae_stocks(tmp_path, monkeypatch):
    monkeypatch.setattr(sd.time, "sleep", lambda s: None)
    rows = [{"datetime": f"2026-0{m}-{d:02d}", "open": "1.0", "high": "1.2", "low": "0.9", "close": "1.1", "volume": "1000"}
            for m in (1, 2) for d in (5, 6, 7)]

    class R:
        def __init__(self, body): self.body = body
        def json(self): return self.body
    calls = []

    def getter(url, params, timeout):
        calls.append(params["exchange"])
        return R({"values": rows} if params["exchange"] == "ADX" else {"status": "error", "message": "not found"})
    df = sd.fetch_twelvedata("ADIB.AE", "key", getter=getter)
    assert calls == ["ADX"] and len(df) == 6 and df.index.is_monotonic_increasing and df["close"].iloc[-1] == 1.1
    assert sd.fetch_twelvedata("X.AE", "key", getter=lambda u, params, timeout: R({"status": "error", "message": "bad key"})) is None
    # wired into load_history only for UAE stocks and only when a key exists
    monkeypatch.setattr(sd, "fetch_yahoo", lambda s, y: None)
    monkeypatch.setattr(sd, "fetch_twelvedata", lambda t, k: df)
    monkeypatch.delenv("TWELVEDATA_API_KEY", raising=False)
    assert sd.load_history("ADIB.AE", {"history_years": 15}, tmp_path)[0] is None
    monkeypatch.setenv("TWELVEDATA_API_KEY", "key")
    got, src, _ = sd.load_history("ADIB.AE", {"history_years": 15}, tmp_path)
    assert src == "Twelve Data" and got is df
    assert sd.load_history("AAPL", {"history_years": 15}, tmp_path)[0] is None
