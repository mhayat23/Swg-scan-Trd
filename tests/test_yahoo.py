"""Yahoo Finance source: candle building on the New York 17:00 day clock, ticker fallback, source choice."""
import numpy as np
import pandas as pd
import pytest

from zoneswing import scan, yahoo
from zoneswing.markets import MARKETS
from zoneswing.oanda import NY
from zoneswing.scan import Sources, scan_market
from zoneswing.yahoo import YahooClient, YahooError, build_frames, describe, load_frames

NOW = pd.Timestamp("2026-12-18 15:20")          # Friday afternoon, UTC
FX = {"name": "EURUSD", "yahoo": "EURUSD=X", "type": "forex"}


def _hourly(seed=1, days=720, session=None):
    """Forex-like hourly candles, Sun 22:00 UTC - Fri 22:00 UTC, titled like yfinance, index in London time."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=NOW.floor("h"), periods=days * 24, freq="h")
    wd, hr = idx.dayofweek, idx.hour
    closed = (wd == 5) | ((wd == 4) & (hr >= 22)) | ((wd == 6) & (hr < 22))
    idx = idx[~closed]
    c = 1.1 * np.exp(np.cumsum(rng.normal(0, 0.0008, len(idx))))
    o = np.r_[c[0], c[:-1]]
    df = pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.0004, "Low": np.minimum(o, c) * 0.9996,
                       "Close": c, "Volume": 0.0}, index=idx)
    df.index = df.index.tz_localize("UTC").tz_convert("Europe/London")
    return df


def _daily(seed=2, years=12):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(end="2026-12-18", periods=years * 260)
    c = 1.1 * np.exp(np.cumsum(rng.normal(0, 0.005, len(idx))))
    o = np.r_[c[0], c[:-1]]
    df = pd.DataFrame({"Open": o, "High": np.maximum(o, c) * 1.002, "Low": np.minimum(o, c) * 0.998,
                       "Close": c, "Volume": 0.0}, index=idx)
    df.index = df.index.tz_localize("Europe/London")
    return df


def fake_fetch(calls=None, fail=()):
    h, d = _hourly(), _daily()

    def fetch(ticker, interval, start):
        if calls is not None:
            calls.append((ticker, interval, start))
        if ticker in fail:
            raise RuntimeError("rate limited")
        df = h if interval == "1h" else d
        return df[df.index >= pd.Timestamp(start).tz_localize("UTC")]
    return fetch


def client(**kw):
    return YahooClient(fetch=kw.pop("fetch", None) or fake_fetch(), pause=0, sleep=lambda s: None, **kw)


def test_frames_have_everything_the_scanner_needs():
    frames, ticker = load_frames(client(), FX, now=NOW)
    assert ticker == "EURUSD=X"
    assert set(frames) == {"1h", "2h", "3h", "4h", "6h", "8h", "12h", "D", "W", "M"}
    assert len(frames["D"]) >= 120 and len(frames["W"]) >= 40 and len(frames["M"]) >= 24
    for tf, df in frames.items():
        assert list(df.columns) == ["open", "high", "low", "close", "volume"], tf
        assert df.index.tz is None and df.index.is_monotonic_increasing and df.index.is_unique, tf
        assert not df.isna().any().any(), tf


def test_recent_daily_candles_start_at_new_york_17h():
    frames, _ = load_frames(client(), FX, now=NOW)
    d = frames["D"].loc["2026-06-01":]
    local = d.index.tz_localize("UTC").tz_convert(NY)
    assert set(local.hour) == {17}                       # 22:00 UTC in winter, 21:00 UTC in summer
    assert d.index[-1] + pd.Timedelta(days=1) <= NOW + pd.Timedelta(days=1)
    # Friday 18 Dec 15:20 UTC is before the NY close (22:00 UTC): that day's candle is still forming and is dropped
    assert d.index[-1] == pd.Timestamp("2026-12-16 22:00")


def test_intraday_candles_follow_the_new_york_clock_and_drop_the_forming_one():
    frames, _ = load_frames(client(), FX, now=NOW)
    for tf in ("4h", "12h"):
        f = frames[tf].loc["2026-12-01":]
        step = int(tf[:-1])
        ny = f.index.tz_localize("UTC").tz_convert(NY)
        assert all(((ny.hour - 17) % step) == 0), tf
    assert frames["1h"].index[-1] + pd.Timedelta(hours=1) <= NOW
    assert frames["12h"].index[-1] + pd.Timedelta(hours=12) <= NOW


def test_weekly_and_monthly_hold_only_finished_periods():
    frames, _ = load_frames(client(), FX, now=NOW)
    assert frames["W"].index[-1] == pd.Timestamp("2026-12-11")        # week of 18 Dec is not over
    assert frames["M"].index[-1] == pd.Timestamp("2026-11-01")
    w, m = frames["W"], frames["M"]
    assert (w.index.dayofweek == 4).all() and (m.index.day == 1).all()
    assert (w["high"] >= w["low"]).all()


def test_trading_day_belongs_to_the_week_and_month_it_opens_in():
    # Sunday 17:00 NY opens Monday's trading day; 30 Nov 17:00 NY opens 1 Dec's
    starts = pd.DatetimeIndex(["2026-11-29 22:00", "2026-11-30 22:00", "2026-12-03 22:00"])
    assert list(yahoo._trading_dates(starts)) == [pd.Timestamp("2026-11-30"), pd.Timestamp("2026-12-01"),
                                                   pd.Timestamp("2026-12-04")]


def test_hourly_request_stays_inside_yahoo_limit_and_daily_goes_back_years():
    calls = []
    load_frames(client(fetch=fake_fetch(calls)), FX, now=NOW)
    start_h = next(pd.Timestamp(s) for t, i, s in calls if i == "1h")
    start_d = next(pd.Timestamp(s) for t, i, s in calls if i == "1d")
    assert (NOW - start_h).days < 730 and (NOW - start_d).days > 365 * 10


def test_second_ticker_is_used_when_the_first_fails():
    m = {"name": "XAUUSD", "yahoo": "XAUUSD=X", "yahoo_alt": "GC=F", "type": "commodity"}
    frames, ticker = load_frames(client(fetch=fake_fetch(fail=("XAUUSD=X",))), m, now=NOW)
    assert ticker == "GC=F" and "D" in frames


def test_failure_names_the_reason():
    with pytest.raises(YahooError, match="rate limited"):
        load_frames(client(fetch=fake_fetch(fail=("EURUSD=X",))), FX, now=NOW)
    with pytest.raises(YahooError, match="no Yahoo ticker"):
        load_frames(client(), {"name": "X", "type": "forex"}, now=NOW)


def test_too_little_history_is_rejected():
    def short(ticker, interval, start):
        return fake_fetch()(ticker, interval, start).iloc[-100:]
    with pytest.raises(YahooError, match="too little history"):
        load_frames(client(fetch=short), FX, now=NOW)


def test_retries_before_giving_up():
    n = {"calls": 0}

    def flaky(ticker, interval, start):
        n["calls"] += 1
        if n["calls"] < 3:
            raise RuntimeError("429")
        return fake_fetch()(ticker, interval, start)
    assert len(client(fetch=flaky).hourly("EURUSD=X", NOW)) > 1000 and n["calls"] == 3


def test_index_daily_is_the_session_candle_labelled_by_date():
    m = {"name": "SP500", "yahoo": "^GSPC", "type": "index"}
    frames, _ = load_frames(client(), m, now=NOW)
    assert (frames["D"].index == frames["D"].index.normalize()).all()
    assert frames["D"].index[-1] == pd.Timestamp("2026-12-17")        # 18 Dec is still forming
    assert len(frames["W"]) >= 40 and len(frames["M"]) >= 24


def test_scanner_runs_on_yahoo_frames():
    frames, _ = load_frames(client(), FX, now=NOW)
    r = scan_market("EURUSD", frames, "forex")
    assert "error" not in r and r["market"] == "EURUSD"
    assert (frames["D"]["volume"] == 0).all()           # Yahoo forex has no volume; the breakout rules then skip the check


def test_describe_line_shows_what_to_compare_with_a_chart():
    frames, ticker = load_frames(client(), FX, now=NOW)
    line = describe(FX, frames, ticker)
    assert "EURUSD" in line and "EURUSD=X" in line and "last close" in line


def test_all_oanda_markets_have_a_yahoo_ticker():
    for m in MARKETS:
        if m["source"] == "oanda":
            assert m["yahoo"], m["name"]


@pytest.fixture
def patched_yahoo(monkeypatch):
    monkeypatch.setattr(yahoo, "_yf_fetch", fake_fetch())
    monkeypatch.setattr(yahoo.time, "sleep", lambda s: None)
    monkeypatch.setattr(yahoo, "load_frames", lambda c, m, tfs=None, now=None: load_frames_real(c, m, tfs, NOW))


load_frames_real = yahoo.load_frames


def test_without_token_oanda_markets_use_yahoo(monkeypatch, patched_yahoo):
    monkeypatch.delenv("OANDA_API_TOKEN", raising=False)
    monkeypatch.delenv("MARKET_DATA", raising=False)
    s = Sources()
    frames = s.frames(FX | {"source": "oanda", "oanda": "EUR_USD"}, ["4h", "D"])
    assert "D" in frames and s.used["EURUSD"].startswith("EURUSD") and "Yahoo" in s.used["EURUSD"]


def test_token_present_uses_oanda_and_falls_back_to_yahoo_in_auto(monkeypatch, patched_yahoo):
    monkeypatch.setenv("OANDA_API_TOKEN", "tok")
    monkeypatch.delenv("MARKET_DATA", raising=False)
    from zoneswing import oanda
    monkeypatch.setattr(oanda, "load_frames", lambda *a, **k: (_ for _ in ()).throw(oanda.OandaError("HTTP 400")))
    m = FX | {"source": "oanda", "oanda": "EUR_USD"}
    s = Sources()
    assert "Yahoo" in (s.frames(m, ["D"]) and s.used["EURUSD"])
    monkeypatch.setenv("MARKET_DATA", "oanda")
    with pytest.raises(oanda.OandaError):
        Sources().frames(m, ["D"])


def test_bad_market_data_value_is_reported(monkeypatch):
    monkeypatch.setenv("MARKET_DATA", "icmarkets")
    with pytest.raises(ValueError, match="MARKET_DATA"):
        Sources().frames(FX | {"source": "oanda", "oanda": "EUR_USD"})
