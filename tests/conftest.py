"""The rule tests assert exact stop prices, so they run with the bare pattern stop (no extra room).

The default for real scans is `stop_extra_atr = 0.5`; tests/test_stop_room.py checks that setting on its own.
"""
from zoneswing.params import P

object.__setattr__(P, "stop_extra_atr", 0.0)      # P is a frozen dataclass; set before other modules copy it (P_STOCK)
