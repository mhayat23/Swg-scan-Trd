"""Markets, indices, crypto sources and per-variant time frames."""
import pytest

from zoneswing.markets import LTFS, MARKETS, tfs_for
from zoneswing.params import BARS_PER_DAY, DECK_ENTRY_TFS, FTF_COMBOS, ZONE_RECENT_DAYS
from zoneswing.profile import PROFILE


def test_every_market_type_has_deck_and_ftf_settings():
    for m in MARKETS:
        assert m["type"] in DECK_ENTRY_TFS and m["type"] in FTF_COMBOS


def test_markets_include_indices_and_new_crypto():
    by = {m["name"]: m for m in MARKETS}
    assert len(MARKETS) == 17
    assert {k: by[k]["oanda"] for k in ("SP500", "UK100", "JP225")} == {
        "SP500": "SPX500_USD", "UK100": "UK100_GBP", "JP225": "JP225_USD"}
    assert all(by[k]["type"] == "index" and by[k]["source"] == "oanda" for k in ("SP500", "UK100", "JP225"))
    for k, sym in (("BNBUSD", "BNBUSDT"), ("ZECUSD", "ZECUSDT")):
        assert by[k]["source"] == "binance" and by[k]["pair"] is None and by[k]["binance"] == sym and by[k]["type"] == "crypto"
    assert by["BTCUSD"]["source"] == "bitstamp"


def test_time_frames_follow_the_variant():
    assert "D" in LTFS and set(LTFS) <= set(BARS_PER_DAY)
    for t in ("forex", "crypto", "commodity", "index"):
        got = tfs_for(t)
        assert "D" in got
        if PROFILE["deck_only"]:
            assert set(got) == set(LTFS) & DECK_ENTRY_TFS[t]
        else:
            assert got == LTFS
    assert {tf for _, tfs, _ in PROFILE["groups"] for tf in tfs} == set(LTFS)


def test_zone_age_limits_cover_every_scanned_time_frame():
    assert all(tf in ZONE_RECENT_DAYS for tf in LTFS)
    assert all(ZONE_RECENT_DAYS[tf] == 5 for tf in LTFS if tf in ("1h", "2h", "4h"))
    assert all(ZONE_RECENT_DAYS[tf] == 10 for tf in LTFS if tf in ("3h", "6h", "8h", "12h"))
