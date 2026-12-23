"""Base profile of the Swing Setup suite: every market is scanned on all eight entry time frames.

The four markets tabs (deck, 1h-4h, 3h-12h, all) are views of this one scan; see suite.py.
"""
PROFILE = {
    "key": "suite",
    "repo": "swing-setup",
    "title": "Time-frame comparison",
    "subtitle": "Best setup per market and time frame, all eight entry time frames on one screen",
    "ltfs": ["1h", "2h", "3h", "4h", "6h", "8h", "12h", "D"],
    "deck_only": False,
    "groups": [("Deck-style time frames", ["1h", "2h", "4h", "D"], "g1"),
               ("Alternative time frames", ["3h", "6h", "8h", "12h"], "g2")],
    "grid_note": "Daily belongs to both sets and is shown once. A dash means no valid setup right now.",
}
