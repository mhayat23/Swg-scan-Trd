"""The suite: four markets tabs are views of ONE scan, and each equals a separate scan of just its time frames."""
import json
from pathlib import Path

import pytest

from test_scan import synth
from zoneswing import suite
from zoneswing.params import DECK_ENTRY_TFS
from zoneswing.scan import scan_market, shortlist, _all_setups

ALL8 = ["1h", "2h", "3h", "4h", "6h", "8h", "12h", "D"]
KEYS = ("tf", "strategy", "side", "tier", "score", "entry", "stop", "target", "state")


def sig(setups):
    return sorted(tuple(s[k] for k in KEYS) for s in setups)


def test_four_markets_tabs_and_their_time_frames():
    by = {v["key"]: v["profile"] for v in suite.VIEWS}
    assert list(by) == ["deck", "1h-4h", "3h-12h", "all"]
    assert by["deck"]["ltfs"] == by["1h-4h"]["ltfs"] == ["1h", "2h", "4h", "D"] and by["deck"]["deck_only"] and not by["1h-4h"]["deck_only"]
    assert by["3h-12h"]["ltfs"] == ["3h", "6h", "8h", "12h", "D"] and by["all"]["ltfs"] == ALL8
    for v in suite.VIEWS:
        cols = [tf for _, tfs, _ in v["profile"]["groups"] for tf in tfs]
        assert set(cols) == set(v["profile"]["ltfs"])


@pytest.mark.parametrize("mtype", ["forex", "commodity", "crypto"])
def test_each_view_equals_a_separate_scan_of_its_time_frames(mtype):
    seen = 0
    for seed in range(4):
        frames = synth(seed, hours=6000, days=3000)
        full = scan_market(f"S{seed}", frames, mtype, ltfs=ALL8)
        for v in suite.VIEWS:
            prof = v["profile"]
            tfs = [tf for tf in prof["ltfs"] if not prof["deck_only"] or tf in DECK_ENTRY_TFS[mtype]]
            separate = scan_market(f"S{seed}", frames, mtype, ltfs=tfs)
            viewed = suite.view_results([{**full, "type": mtype}], prof)[0]
            assert sig(viewed["setups"]) == sig(separate["setups"]), (v["key"], seed)
            assert viewed["flag"] == separate["flag"]
            seen += len(separate["setups"])
    assert seen > 0                                            # the comparison was not vacuous


def test_view_results_keeps_errors_and_filters_tf():
    ok = {"market": "A", "type": "forex", "setups": [{"tf": "1h", "tier": "A"}, {"tf": "2h", "tier": "B"}, {"tf": "3h", "tier": "B"}]}
    bad = {"market": "B", "error": "no data"}
    deck, h14, h312 = (next(v for v in suite.VIEWS if v["key"] == k)["profile"] for k in ("deck", "1h-4h", "3h-12h"))
    assert [s["tf"] for s in suite.view_results([ok, bad], deck)[0]["setups"]] == ["2h"]        # forex deck: 2h, 4h, D only
    assert [s["tf"] for s in suite.view_results([ok, bad], h14)[0]["setups"]] == ["1h", "2h"]
    assert [s["tf"] for s in suite.view_results([ok, bad], h312)[0]["setups"]] == ["3h"]
    assert suite.view_results([ok, bad], deck)[1] == bad


def test_write_views_writes_every_tab_and_restores_the_profile(tmp_path):
    from zoneswing import compare
    base = compare.PROFILE
    results = [scan_market(f"S{i}", synth(i, hours=6000, days=3000), "forex", ltfs=ALL8) for i in range(3)]
    suite.write_views(results, "2026-12-18 02:00", tmp_path / "results", tmp_path / "docs")
    assert compare.PROFILE is base                                   # the context manager restored the module state
    for v in suite.VIEWS:
        page = (tmp_path / "docs" / v["file"]).read_text()
        assert v["profile"]["title"].replace("'", "&#x27;") in page
        for f in ("high_probability.md", "all_setups.md", "comparison.md"):
            assert (tmp_path / "results" / v["key"] / f).exists()
    deck, h312 = ((tmp_path / "docs" / f).read_text() for f in ("deck.html", "3h-12h.html"))
    assert "n/a" in deck and "n/a" not in h312
    assert ">12h<" in h312 and ">12h<" not in deck


def test_main_runs_with_fake_sources_and_writes_everything(tmp_path, monkeypatch):
    from zoneswing import scan
    monkeypatch.setattr(scan.Sources, "frames", lambda self, m, tfs=None: synth(abs(hash(m["name"])) % 1000, hours=6000, days=3000))
    out, site = tmp_path / "results", tmp_path / "docs"
    assert suite.main(["--out", str(out), "--site", str(site)]) == 0
    data = json.loads((out / "markets_latest.json").read_text())
    assert len(data["results"]) == 17 and not any("error" in r for r in data["results"])
    assert {p.name for p in site.iterdir()} == {v["file"] for v in suite.VIEWS}
    assert suite.main(["--out", str(out), "--site", str(site), "--only-if-changed"]) == 0   # unchanged -> no rewrite


def test_shell_page_lists_every_tab():
    shell = (Path(__file__).resolve().parents[1] / "docs" / "index.html").read_text()
    for page in ("deck.html", "1h-4h.html", "3h-12h.html", "all.html", "stocks.html"):
        assert page in shell and (Path(__file__).resolve().parents[1] / "docs" / page).exists()


def test_markets_workflow_installs_yahoo_and_passes_market_data():
    from pathlib import Path
    wf = (Path(__file__).resolve().parent.parent / ".github/workflows/markets-scan.yml").read_text()
    assert '".[yahoo]"' in wf and "MARKET_DATA" in wf and "^Data " in wf
