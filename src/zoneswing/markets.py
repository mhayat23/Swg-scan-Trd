"""Markets to scan. Edit this list to add or remove instruments.

`source` is where the candles come from:
  oanda     - OANDA v20 REST (needs OANDA_API_TOKEN); `oanda` is the instrument name (forex, metals, oil, indices)
  (`yahoo` / `yahoo_alt` are the Yahoo Finance tickers used instead of OANDA when no OANDA token is set; see yahoo.py)
  bitstamp  - public Bitstamp API (no key), Binance market-data host as fallback; used for BTC and ETH
              because they have long history and no regional restriction

Run `python -m zoneswing.scan --list-instruments` (needs OANDA_ACCOUNT_ID) to see which names your OANDA
account offers. A market whose data cannot be loaded is reported as an error and does not stop the scan.
"""
from __future__ import annotations

MARKETS = [
    {"name": "EURUSD", "source": "oanda", "oanda": "EUR_USD",   "yahoo": "EURUSD=X", "type": "forex"},
    {"name": "GBPUSD", "source": "oanda", "oanda": "GBP_USD",   "yahoo": "GBPUSD=X", "type": "forex"},
    {"name": "USDJPY", "source": "oanda", "oanda": "USD_JPY",   "yahoo": "USDJPY=X", "type": "forex"},
    {"name": "USDCHF", "source": "oanda", "oanda": "USD_CHF",   "yahoo": "USDCHF=X", "type": "forex"},
    {"name": "AUDUSD", "source": "oanda", "oanda": "AUD_USD",   "yahoo": "AUDUSD=X", "type": "forex"},
    {"name": "USDCAD", "source": "oanda", "oanda": "USD_CAD",   "yahoo": "USDCAD=X", "type": "forex"},
    {"name": "NZDUSD", "source": "oanda", "oanda": "NZD_USD",   "yahoo": "NZDUSD=X", "type": "forex"},
    {"name": "XAUUSD", "source": "oanda", "oanda": "XAU_USD",   "yahoo": "XAUUSD=X", "yahoo_alt": "GC=F", "type": "commodity"},
    {"name": "XAGUSD", "source": "oanda", "oanda": "XAG_USD",   "yahoo": "XAGUSD=X", "yahoo_alt": "SI=F", "type": "commodity"},
    {"name": "WTI",    "source": "oanda", "oanda": "WTICO_USD", "yahoo": "CL=F", "type": "commodity"},
    # Index CFDs. The deck has no index time frames; they are treated like the deck's stock/commodity set (1h, 2h, daily).
    # OANDA offers index CFDs only to some account regions: check with --list-instruments.
    {"name": "SP500",  "source": "oanda", "oanda": "SPX500_USD", "yahoo": "^GSPC", "type": "index"},
    {"name": "UK100",  "source": "oanda", "oanda": "UK100_GBP",  "yahoo": "^FTSE", "type": "index"},
    {"name": "JP225",  "source": "oanda", "oanda": "JP225_USD",  "yahoo": "^N225", "type": "index"},
    {"name": "BTCUSD", "source": "bitstamp", "pair": "btcusd", "binance": "BTCUSDT", "type": "crypto"},
    {"name": "ETHUSD", "source": "bitstamp", "pair": "ethusd", "binance": "ETHUSDT", "type": "crypto"},
    # Not listed on Bitstamp as far as I know, so these come from Binance's market-data host (USDT-quoted, about USD).
    {"name": "BNBUSD", "source": "binance", "pair": None, "binance": "BNBUSDT", "type": "crypto"},
    {"name": "ZECUSD", "source": "binance", "pair": None, "binance": "ZECUSDT", "type": "crypto"},
]

# Not scanned by default; select with --markets NATGAS. The OANDA name is the usual one but has not been
# checked against your account.
OPTIONAL_MARKETS = [
    {"name": "NATGAS", "source": "oanda", "oanda": "NATGAS_USD", "type": "commodity"},
]

# The deck uses 75/125-minute candles for entries. The time frames actually scanned are set in profile.py
# (the repo variant); tfs_for() gives the list for one market type.
from .params import DECK_ENTRY_TFS
from .profile import PROFILE

LTFS = list(PROFILE["ltfs"])


def tfs_for(mtype: str) -> list[str]:
    """Entry time frames scanned for a market of this type: all of LTFS, or (deck-only repos) the deck's own."""
    if PROFILE["deck_only"]:
        return [tf for tf in LTFS if tf in DECK_ENTRY_TFS.get(mtype, set())]
    return list(LTFS)
