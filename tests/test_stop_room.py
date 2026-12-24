"""stop_extra_atr: every stop sits that many ATR further from the entry than the pattern's own stop."""
import numpy as np
import pytest

from zoneswing.indicators import atr
from zoneswing.params import Params
from zoneswing.setups import _breakout_common, _wider
from test_rules import Z, mk_ctx, ohlc_from_close


def test_wider_moves_the_stop_away_from_the_entry_on_both_sides():
    p = Params(stop_extra_atr=0.5)
    assert _wider("long", 99.0, 2.0, p) == pytest.approx(98.0)
    assert _wider("short", 101.0, 2.0, p) == pytest.approx(102.0)
    assert _wider("long", 99.0, 2.0, Params(stop_extra_atr=0.0)) == 99.0


def test_default_is_half_an_atr_and_a_breakout_stop_gets_it():
    assert Params().stop_extra_atr == 0.5
    df = ohlc_from_close(np.linspace(95, 100, 60))
    raw = {"entry": 100.5, "stop": 99.8, "volume_checked": False}
    a = float(atr(df).iloc[-1])

    def stop(extra):
        ctx = mk_ctx({"D": df}, 100.5, atr_d=2.0, ema_d=100.0, wm=[Z("demand", "W", 101.0, 99.5)],
                     p=Params(breakout_stop_beyond_zone=False, stop_extra_atr=extra))
        return _breakout_common(ctx, df, "D", "long", raw, "rectangle_breakout", lambda card: None)

    bare, wide = stop(0.0), stop(0.5)
    assert bare.stop == pytest.approx(99.8) and wide.stop == pytest.approx(99.8 - 0.5 * a)
    assert wide.stop < bare.stop
    # the 2R target is measured from the wider stop, so it moves further away too
    if bare.target and wide.target:
        assert wide.target - wide.entry > bare.target - bare.entry
