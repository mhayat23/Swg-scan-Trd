"""Tunable numbers in one place.

The deck gives rules in words ("good gap", "extended", "not too narrow"). Every
number below is MY translation of such a word, not a figure from the deck, and
none of it has been backtested. Change them here, nothing else needs touching.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # --- where price is relative to higher-time-frame (HTF) zones -----------
    react_atr: float = 2.0       # price within this many daily ATR of a zone's proximal line = "reacting from" it
    alert_atr: float = 5.0       # cyan list: approaching a zone within this many daily ATR
    # --- EMA 20 (daily) -------------------------------------------------------
    ext_atr: float = 2.0         # "extended": entry this many daily ATR beyond EMA 20 (then EMA 20 is a target)
    support_atr: float = 1.0     # "taking support at EMA 20": within this many daily ATR on the trade side
    # --- reward to risk -------------------------------------------------------
    min_rr: float = 2.0
    ftf_rr: float = 3.0          # FTF rule 6: 3:1 to the opposing LTF zone
    stop_buffer_atr: float = 0.1
    stop_extra_atr: float = 0.5  # extra room beyond the pattern's own stop, in ATR of the trade time frame (0 = the bare pattern stop)
    breakout_stop_beyond_zone: bool = True   # False = breakout stop is exactly the breakout candle's low/high
    # --- market structure ------------------------------------------------------
    sideways_er: float = 0.25    # efficiency ratio (20 bars) below this = sideways structure
    long_travel_atr: float = 6.0 # net move over 20 bars above this many ATR = "long distance travel"
    # --- candles ---------------------------------------------------------------
    mother_body_min: float = 0.70
    mother_big: float = 1.2      # mother candle body vs average body of the previous 20 candles
    engulf_cover: float = 0.70
    engulf_wick: float = 0.20
    # --- tiers (score is 0-100) ---------------------------------------------
    tier_a_plus: int = 70
    tier_a: int = 50
    # --- Follow the Footprints ----------------------------------------------
    ftf_near_atr: float = 8.0    # LTF zone must be within this many LTF ATR of the current price
    ftf_merge_atr: float = 1.5   # level-on-level zones closer than this many LTF ATR are merged
    ftf_window: int = 400        # LTF candles examined


P = Params()

# The deck's own entry time frames: forex/crypto 2h, 4h, Daily and commodities 1h, 2h, Daily. They are only used to
# label setups "(deck)" and to outline the cells in the comparison; they never change a score or a tier.
DECK_ENTRY_TFS = {
    "forex": {"2h", "4h", "D"},
    "crypto": {"2h", "4h", "D"},
    "commodity": {"1h", "2h", "D"},
    "index": {"1h", "2h", "D"},      # my assumption: the deck has no index table, so the stock/commodity set is used
    "stock": {"D"},                  # stocks repo: Daily entries, Weekly intermediate, Monthly higher time frame
}

# FTF combinations from the deck: (ITF, [LTFs]) per market type. The intermediate time frame is D for every
# intraday LTF and W for the Daily LTF (see ftf.evaluate_ftf). All intraday time frames are evaluated here.
FTF_COMBOS = {
    "forex": [("D", ["4h", "2h"]), ("W", ["D"])],
    "crypto": [("D", ["4h", "2h"]), ("W", ["D"])],
    "commodity": [("D", ["1h", "2h"]), ("W", ["D"])],
    "index": [("D", ["1h", "2h"]), ("W", ["D"])],
    "stock": [("W", ["D"])],
}

# Candles per trading day, used to turn the "recent zone" limit in days into bars. 
BARS_PER_DAY = {"1h": 24, "2h": 12, "3h": 8, "4h": 6, "6h": 4, "8h": 3, "12h": 2, "D": 1}


# FTF "recent zone" limit in trading days (set by you). 1h, 2h and 4h: 4-5 days (the deck's figure; the upper end is
# used). 3h, 6h, 8h and 12h: 8-10 days (the upper end is used). Daily keeps the deck's 10-15 days (15 used).
ZONE_RECENT_DAYS = {"1h": 5, "2h": 5, "4h": 5, "3h": 10, "6h": 10, "8h": 10, "12h": 10, "D": 15}
