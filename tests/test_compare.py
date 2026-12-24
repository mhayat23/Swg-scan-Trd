"""Comparison screen: best setup per market x time frame, scoreboard, markdown and HTML output.
Written so that it passes in every repo variant (the columns come from profile.py)."""
import html

from zoneswing import scan
from zoneswing.compare import PROFILE, TF_ORDER, applicable, best_cells, comparison_html, comparison_md, scoreboard
from zoneswing.params import DECK_ENTRY_TFS
from zoneswing.scan import shortlist
import test_scan as ts


def pick(mtype, k):
    """The k-th scanned time frame (other than D) for a market type in this repo variant."""
    return [tf for tf in TF_ORDER if tf != "D" and applicable(mtype, tf)][k]


def S(market, tf, tier, score, strategy="inside_candle", side="long", state="pending"):
    return {"market": market, "tf": tf, "tier": tier, "score": score, "strategy": strategy, "side": side, "state": state,
            "entry": 1.1, "stop": 1.09, "target": 1.12, "order": "stop", "deeper_entry": None, "room_rr": 2.5}


F0, F1, C0 = pick("forex", 0), pick("forex", 1), pick("commodity", 0)
RESULTS = [
    {"market": "EURUSD", "type": "forex", "setups": [S("EURUSD", F0, "A+", 78, "ftf"), S("EURUSD", F0, "B", 40),
                                                       S("EURUSD", F1, "A", 61), S("EURUSD", "D", "rejected", 90)]},
    {"market": "XAUUSD", "type": "commodity", "setups": [S("XAUUSD", C0, "A", 56, side="short", state="triggered")]},
    {"market": "BTCUSD", "error": "HTTP 500 from bitstamp.net"},
]


def test_best_cell_prefers_tier_then_score_and_ignores_rejected():
    cells = best_cells(RESULTS)
    assert cells[("EURUSD", F0)]["tier"] == "A+" and cells[("EURUSD", F0)]["score"] == 78
    assert ("EURUSD", "D") not in cells                                   # the only D setup was rejected
    assert ("XAUUSD", C0) in cells and ("BTCUSD", F0) not in cells


def test_scoreboard_counts_per_time_frame():
    rows = {r["tf"]: r for r in scoreboard(best_cells(RESULTS))}
    assert list(rows) == TF_ORDER
    assert (rows[F0]["a_plus"], rows[F0]["avg"]) == (1, 78 if F0 != C0 else 67)
    assert rows[F1]["a"] == 1 and rows["D"]["all"] == 0


def test_markdown_and_html_show_every_market_time_frame_and_deck_marks():
    sl = shortlist([s for r in RESULTS for s in r.get("setups", []) if s["tier"] != "rejected"])
    md = comparison_md(RESULTS, "2026-12-19 10:00", sl)
    for tf in TF_ORDER:
        assert f" {tf} " in md
    assert "**EURUSD**" in md and "no data: HTTP 500" in md and "⚡" in md
    assert ("🟢 A+ **78** ▲ FTF" + (" ◆" if F0 in DECK_ENTRY_TFS["forex"] else " |")) in md
    page = comparison_html(RESULTS, "2026-12-19 10:00", sl)
    assert page.startswith("<!doctype html>") and html.escape(PROFILE["title"]) in page
    for label, _, _ in PROFILE["groups"]:
        assert html.escape(label) in page
    want = sum(tf in DECK_ENTRY_TFS[t] and applicable(t, tf) for t in ("forex", "commodity") for tf in TF_ORDER)
    assert page.count('class="cell deck') == want                           # outlines only on the deck's own time frames
    assert "Sell stop 1.1" in page and "TRIGGERED" in page                  # hover text
    assert "<script" not in page and "color-scheme:dark" not in page        # static light page, nothing to run


def test_deck_only_marks_other_time_frames_not_applicable(monkeypatch):
    monkeypatch.setitem(PROFILE, "deck_only", True)
    assert not applicable("forex", "1h") and applicable("forex", "2h") and applicable("commodity", "1h")
    assert not applicable("index", "4h") and applicable("index", "D")
    monkeypatch.setitem(PROFILE, "deck_only", False)
    assert applicable("forex", "1h") and applicable("crypto", "12h")


def test_html_escapes_error_text():
    bad = [{"market": "X<Y>", "error": "<b>boom</b>"}]
    page = comparison_html(bad, "now", [])
    assert "<b>boom</b>" not in page and "&lt;b&gt;boom&lt;/b&gt;" in page


def test_cli_writes_comparison_files(tmp_path, monkeypatch):
    monkeypatch.setattr(scan.Sources, "frames", lambda self, m, tfs=None: ts.synth(3, hours=3000, days=2500))
    monkeypatch.setattr(scan, "MARKETS", scan.MARKETS[:2])
    assert scan.main(["--out", str(tmp_path / "results"), "--site", str(tmp_path / "docs")]) == 0
    assert (tmp_path / "results" / "comparison.md").read_text().startswith(f"# {PROFILE['title']}")
    assert "<table>" in (tmp_path / "docs" / "index.html").read_text()
    assert scan.main(["--out", str(tmp_path / "r2")]) == 0 and not (tmp_path / "r2" / "docs").exists()


def test_shortlist_comes_first_and_times_are_dubai_time():
    sl = shortlist([s for r in RESULTS for s in r.get("setups", []) if s["tier"] != "rejected"])
    page = comparison_html(RESULTS, "2026-12-19 10:00", sl)
    assert page.index("Shortlisted trades") < page.index("Best setup per market &times;")        # shortlist right under the tabs
    assert "19 Dec 2026, 14:00 Dubai time" in page and "10:00 UTC" not in page
    assert "Sell stop 1.1" in page and "Target (2R)" in page
    md = comparison_md(RESULTS, "2026-12-19 10:00", sl)
    assert "19 Dec 2026, 14:00 Dubai time" in md
    empty = comparison_html(RESULTS, "2026-12-19 10:00", [])
    assert "No shortlisted trade right now" in empty
