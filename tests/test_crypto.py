import pandas as pd
import pytest

from zoneswing.crypto import BINANCE_URL, CryptoClient, CryptoError, load_frames

NOW = pd.Timestamp("2026-12-18 12:30")
NOW_TS = int(NOW.timestamp())


class Resp:
    def __init__(self, status, payload):
        self.status_code, self._p = status, payload

    def json(self):
        return self._p


class FakeBitstamp:
    """Serves candles for every step-aligned time from `first` up to now, honouring start/end/limit."""

    def __init__(self, first=pd.Timestamp("2020-01-01"), fail=False):
        self.first, self.calls, self.fail = int(first.timestamp()), [], fail

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params)))
        if self.fail and "bitstamp" in url:
            return Resp(500, {})
        if "bitstamp" in url:
            step, lo, hi = params["step"], params["start"], params["end"]
            t0 = max(lo - lo % step, self.first - self.first % step)
            ts = [t for t in range(t0, hi + 1, step) if lo <= t <= hi and t <= NOW_TS][-params["limit"]:]
            ohlc = [{"timestamp": str(t), "open": "100", "high": "102", "low": "99", "close": "101", "volume": "5"} for t in ts]
            return Resp(200, {"data": {"pair": "BTC/USD", "ohlc": ohlc}})
        step = {"1h": 3600, "2h": 7200, "4h": 14400, "6h": 21600, "12h": 43200, "1d": 86400}[params["interval"]]
        end = params["endTime"] // 1000
        ts = [t for t in range(end - end % step - step * (params["limit"] - 1), end + 1, step) if self.first <= t <= NOW_TS]
        return Resp(200, [[t * 1000, "100", "102", "99", "101", "5", 0, 0, 0, 0, 0, 0] for t in ts])


def test_bitstamp_pagination_columns_and_params():
    fake = FakeBitstamp()
    df = CryptoClient(fake, now=NOW_TS).bitstamp("btcusd", "1h", 2500)
    assert len(df) >= 2500 and df.index.is_monotonic_increasing and not df.index.duplicated().any()
    assert list(df.columns) == ["open", "high", "low", "close", "volume"] and df.index.tz is None
    url, params = fake.calls[0]
    assert url == "https://www.bitstamp.net/api/v2/ohlc/btcusd/"
    assert params["step"] == 3600 and params["limit"] == 1000 and params["end"] == NOW_TS
    assert len(fake.calls) == 3


def test_young_pair_stops_after_empty_windows():
    fake = FakeBitstamp(first=pd.Timestamp("2026-12-10"))
    df = CryptoClient(fake, now=NOW_TS).bitstamp("ethusd", "D", 5000)
    assert 0 < len(df) < 20 and len(fake.calls) <= 5          # no endless walk back through time


def test_falls_back_to_binance_when_bitstamp_fails():
    fake = FakeBitstamp(fail=True)
    df = CryptoClient(fake, now=NOW_TS).candles("btcusd", "BTCUSDT", "4h", 1500)
    assert len(df) >= 1500 and any(c[0] == BINANCE_URL for c in fake.calls)
    with pytest.raises(CryptoError):
        CryptoClient(FakeBitstamp(fail=True), now=NOW_TS).candles("btcusd", None, "4h", 100)


def test_load_frames_builds_closed_candles_for_every_time_frame():
    client = CryptoClient(FakeBitstamp(first=pd.Timestamp("2022-01-01")), now=NOW_TS)
    fr = load_frames(client, "btcusd", "BTCUSDT", now=NOW, bars={"1h": 3000, "2h": 1200, "4h": 1200, "6h": 1200, "12h": 1200, "D": 1500})
    assert set(fr) == {"1h", "2h", "3h", "4h", "6h", "8h", "12h", "D", "W", "M"}
    assert fr["1h"].index[-1] == pd.Timestamp("2026-12-18 11:00")            # the 12:00 candle is still forming
    assert fr["2h"].index[-1] == pd.Timestamp("2026-12-18 10:00")            # native: the 12:00 candle is forming
    assert fr["4h"].index[-1] == pd.Timestamp("2026-12-18 08:00")
    assert fr["3h"].index[-1] == pd.Timestamp("2026-12-18 09:00")            # built from 1h, UTC-aligned
    assert fr["6h"].index[-1] == pd.Timestamp("2026-12-18 06:00")
    assert fr["8h"].index[-1] == pd.Timestamp("2026-12-18 00:00")            # the 08:00-16:00 candle is unfinished
    assert fr["12h"].index[-1] == pd.Timestamp("2026-12-18 00:00")
    assert fr["D"].index[-1] == pd.Timestamp("2026-12-17")                   # today's daily candle is unfinished
    assert len(fr["3h"]) > 900 and len(fr["8h"]) > 300
    for tf, hours in (("2h", 2), ("3h", 3), ("4h", 4), ("6h", 6), ("8h", 8), ("12h", 12)):
        assert all(t.hour % hours == 0 for t in fr[tf].index)


class FakeBinanceOnly(FakeBitstamp):
    hosts: set = set()

    def get(self, url, params=None, timeout=None):
        FakeBinanceOnly.hosts.add(url.split("/")[2])
        return super().get(url, params, timeout)


def test_binance_only_market_and_time_frame_selection():
    FakeBinanceOnly.hosts = set()
    client = CryptoClient(FakeBinanceOnly(), now=NOW_TS)
    fr = load_frames(client, None, "BNBUSDT", now=NOW, bars={"1h": 1500, "6h": 600, "12h": 600, "D": 1000}, tfs=["6h", "12h", "D"])
    assert set(fr) == {"1h", "6h", "12h", "D", "W", "M"}                    # nothing else was fetched or built
    assert fr["6h"].index[-1] == pd.Timestamp("2026-12-18 06:00")
    assert FakeBinanceOnly.hosts == {"data-api.binance.vision"}              # Bitstamp was never asked
