import pandas as pd
import pytest

from zoneswing.oanda import OandaClient, OandaError, derive, load_frames


class FakeResponse:
    def __init__(self, status=200, payload=None):
        self.status_code, self._payload = status, payload or {}

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, status=200):
        self.calls, self.status = [], status

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append({"url": url, "headers": headers, "params": params})
        if self.status != 200:
            return FakeResponse(self.status, {"errorMessage": "Invalid value specified for 'instrument'"})
        if "/accounts/" in url:
            return FakeResponse(200, {"instruments": [{"name": "XAU_USD"}, {"name": "EUR_USD"}]})
        return FakeResponse(200, {"candles": [
            {"complete": True, "volume": 10, "time": "2026-12-16T22:00:00.000000000Z",
             "mid": {"o": "1.1000", "h": "1.1050", "l": "1.0990", "c": "1.1040"}},
            {"complete": True, "volume": 12, "time": "2026-12-17T22:00:00.000000000Z",
             "mid": {"o": "1.1040", "h": "1.1100", "l": "1.1030", "c": "1.1090"}},
            {"complete": False, "volume": 3, "time": "2026-12-18T22:00:00.000000000Z",
             "mid": {"o": "1.1090", "h": "1.1095", "l": "1.1080", "c": "1.1085"}},
        ]})


def test_candles_request_and_parsing():
    s = FakeSession()
    df = OandaClient("tok", "practice", session=s).candles("EUR_USD", "4h")
    call = s.calls[0]
    assert call["url"] == "https://api-fxpractice.oanda.com/v3/instruments/EUR_USD/candles"
    assert call["headers"]["Authorization"] == "Bearer tok"
    assert call["params"]["granularity"] == "H4" and call["params"]["count"] == 5000
    assert call["params"]["price"] == "M"
    assert call["params"]["dailyAlignment"] == 17 and call["params"]["alignmentTimezone"] == "America/New_York"
    assert call["params"]["weeklyAlignment"] == "Friday"                             # forex day: 17:00 New York
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert len(df) == 2                                   # incomplete candle dropped
    assert df.index.tz is None and df["close"].iloc[-1] == 1.1090


def test_live_host_and_bad_args():
    s = FakeSession()
    OandaClient("tok", "live", session=s).candles("EUR_USD", "D")
    assert s.calls[0]["url"].startswith("https://api-fxtrade.oanda.com/")
    with pytest.raises(ValueError):
        OandaClient("tok", "demo", session=s)
    with pytest.raises(ValueError):
        OandaClient("tok", price="X", session=s)


def test_error_is_raised_with_message():
    with pytest.raises(OandaError, match="400"):
        OandaClient("tok", session=FakeSession(status=400)).candles("NOPE_USD", "D")


def test_load_frames_fetches_h1_d_w_m_and_builds_the_rest():
    s = FakeSession()
    frames = load_frames(OandaClient("tok", session=s), "XAU_USD", now=pd.Timestamp("2026-12-19"))
    assert set(frames) == {"1h", "2h", "3h", "4h", "6h", "8h", "12h", "D", "W", "M"}
    assert {c["params"]["granularity"] for c in s.calls} == {"H1", "D", "W", "M"}     # 2h..12h are not requested


def _hourly(*weeks):
    """Hourly forex candles for the given trading weeks: Sunday reopen (17:00 New York) to Friday close (17:00)."""
    parts = []
    for opens in weeks:                                          # opens = UTC timestamp of the Sunday reopen
        parts.append(pd.date_range(opens, periods=120, freq="h"))
    idx = parts[0]
    for q in parts[1:]:
        idx = idx.append(q)
    close = pd.Series(range(len(idx)), index=idx, dtype=float) + 100
    return pd.DataFrame({"open": close - 0.5, "high": close + 1, "low": close - 1, "close": close, "volume": 1.0}, index=idx)


NOW = pd.Timestamp("2027-01-01")


def test_derived_candles_follow_the_new_york_day_in_winter():
    h = _hourly("2026-11-29 22:00", "2026-12-06 22:00")            # winter: 17:00 New York = 22:00 UTC = 02:00 Dubai
    f12 = derive(h, "12h", NOW)
    assert set(t.hour for t in f12.index) == {22, 10}              # 22:00 and 10:00 UTC (02:00 and 14:00 Dubai)
    assert not (f12.index.dayofweek.isin([5])).any()               # no Saturday candle
    mon = f12.loc["2026-12-06 22:00"]
    assert mon["open"] == h.loc["2026-12-06 22:00", "open"]        # the week's first candle opens at the Sunday reopen
    assert mon["high"] == h.loc["2026-12-06 22:00":"2026-12-07 09:00", "high"].max()
    assert set(t.hour for t in derive(h, "8h", NOW).index) == {22, 6, 14}
    assert set(t.hour for t in derive(h, "6h", NOW).index) == {22, 4, 10, 16}
    assert set(t.hour for t in derive(h, "3h", NOW).index) == {22, 1, 4, 7, 10, 13, 16, 19}
    assert set(t.hour for t in derive(h, "4h", NOW).index) == {22, 2, 6, 10, 14, 18}                 # OANDA-style H4 on the NY day
    assert set(t.hour for t in derive(h, "2h", NOW).index) == set(range(0, 24, 2))                      # even UTC hours


def test_derived_candles_follow_us_summer_time():
    h = _hourly("2026-06-07 21:00", "2026-06-14 21:00")            # summer: 17:00 New York = 21:00 UTC = 01:00 Dubai
    f12 = derive(h, "12h", NOW)
    assert set(t.hour for t in f12.index) == {21, 9}
    assert f12.loc["2026-06-14 21:00", "open"] == h.loc["2026-06-14 21:00", "open"]
    assert not (f12.index.dayofweek.isin([5])).any()


def test_derived_candle_that_has_not_finished_is_dropped():
    h = _hourly("2026-12-06 22:00", "2026-12-13 22:00")
    last_start = derive(h, "12h", pd.Timestamp("2027-01-01")).index[-1]
    cut = derive(h, "12h", last_start + pd.Timedelta(hours=5))
    assert cut.index[-1] < last_start


def test_list_instruments():
    assert OandaClient("tok", session=FakeSession()).list_instruments("101-001") == ["EUR_USD", "XAU_USD"]


def test_load_frames_can_limit_the_derived_time_frames():
    frames = load_frames(OandaClient("tok", session=FakeSession()), "EUR_USD", ["4h"], now=pd.Timestamp("2026-12-19"))
    assert set(frames) == {"1h", "4h", "D", "W", "M"}
