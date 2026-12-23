"""Time-frame comparison: one screen with every market against every entry time frame.

For each market and time frame the cell shows the best valid setup (highest tier, then score). A scoreboard counts
those best setups per time frame. Two renderings are produced from the same data:
  - comparison_md   a markdown table (opens inside GitHub, works in any repo)
  - comparison_html a self-contained dark page for GitHub Pages (docs/index.html)
Which columns appear, and how they are grouped, comes from profile.py (each repo variant has its own).
The deck's own entry time frames for each market type are marked (diamond in markdown, yellow outline in HTML);
in a deck-only repo, time frames the deck does not use for a market are shown as n/a (not scanned).
This is a count of setups, not a measure of how they perform: only a backtest can say which time frame works best.
"""
from __future__ import annotations

import html

from .markets import MARKETS, OPTIONAL_MARKETS
from .params import DECK_ENTRY_TFS
from .profile import PROFILE

GROUPS = PROFILE["groups"]
TF_ORDER = [tf for _, tfs, _ in GROUPS for tf in tfs]
FIRST_OF_GROUP = {tfs[0] for _, tfs, _ in GROUPS[1:]}
TIER_RANK = {"A+": 0, "A": 1, "B": 2}
SHORT = {"inside_candle": "Inside", "engulf": "Engulf", "rectangle_breakout": "Rectangle",
         "trendline_breakout": "Trendline", "ema_8_20": "EMA 8/20", "pro_gap": "Pro Gap", "ftf": "FTF"}
EMOJI = {"A+": "🟢", "A": "🔵", "B": "⚪"}


class use_profile:
    """Render the comparison with another profile (columns, groups, titles) for the duration of a `with` block.

    The suite repo scans all time frames once and shows several tabs; each tab is this renderer under its own profile.
    """

    def __init__(self, profile: dict):
        self.profile = profile

    def __enter__(self):
        global PROFILE, GROUPS, TF_ORDER, FIRST_OF_GROUP
        self._saved = (PROFILE, GROUPS, TF_ORDER, FIRST_OF_GROUP)
        PROFILE = self.profile
        GROUPS = PROFILE["groups"]
        TF_ORDER = [tf for _, tfs, _ in GROUPS for tf in tfs]
        FIRST_OF_GROUP = {tfs[0] for _, tfs, _ in GROUPS[1:]}
        return self

    def __exit__(self, *exc):
        global PROFILE, GROUPS, TF_ORDER, FIRST_OF_GROUP
        PROFILE, GROUPS, TF_ORDER, FIRST_OF_GROUP = self._saved
        return False


def _p(x) -> str:
    return "-" if x is None else f"{x:.5g}"


def _market_type(r: dict) -> str:
    if r.get("type"):
        return r["type"]
    return next((m["type"] for m in MARKETS + OPTIONAL_MARKETS if m["name"] == r["market"]), "forex")


def applicable(mtype: str, tf: str) -> bool:
    """False only in a deck-only repo, for a time frame the deck does not use for this market type."""
    return (not PROFILE["deck_only"]) or tf in DECK_ENTRY_TFS.get(mtype, set())


def best_cells(results: list[dict]) -> dict[tuple[str, str], dict]:
    """{(market, tf): best live setup}. Rejected setups are ignored."""
    cells: dict[tuple[str, str], dict] = {}
    for r in results:
        for s in r.get("setups", []):
            if s["tier"] not in TIER_RANK:
                continue
            key = (r["market"], s["tf"])
            cur = cells.get(key)
            if cur is None or (TIER_RANK[s["tier"]], -s["score"]) < (TIER_RANK[cur["tier"]], -cur["score"]):
                cells[key] = s
    return cells


def scoreboard(cells: dict) -> list[dict]:
    rows = []
    for tf in TF_ORDER:
        cs = [s for (m, t), s in cells.items() if t == tf]
        rows.append({"tf": tf, "a_plus": sum(s["tier"] == "A+" for s in cs), "a": sum(s["tier"] == "A" for s in cs),
                     "b": sum(s["tier"] == "B" for s in cs), "all": len(cs),
                     "avg": round(sum(s["score"] for s in cs) / len(cs)) if cs else 0})
    return rows


def _tip(s: dict) -> str:
    fill = s["deeper_entry"] if s.get("deeper_entry") is not None else s["entry"]
    word = ("Buy" if s["side"] == "long" else "Sell") + (" limit" if s["order"] == "limit" or s.get("deeper_entry") is not None else " stop")
    txt = f"{word} {_p(fill)}, stop {_p(s['stop'])}, target {_p(s['target'])}, room {_p(s['room_rr'])}R"
    return txt + (" - TRIGGERED" if s["state"] == "triggered" else "")


def _cell_md(s: dict | None) -> str:
    if s is None:
        return "·"
    arrow = "▲" if s["side"] == "long" else "▼"
    return f"{EMOJI[s['tier']]} {s['tier']} **{s['score']}** {arrow} {SHORT[s['strategy']]}" + (" ⚡" if s["state"] == "triggered" else "")


def comparison_md(results: list[dict], stamp: str, shortlist_rows: list[dict]) -> str:
    cells = best_cells(results)
    na = " n/a = the deck does not use this time frame for that market, so it is not scanned. " if PROFILE["deck_only"] else " "
    lines = [f"# {PROFILE['title']} - {stamp} UTC", "",
             "Best valid setup for each market and time frame. 🟢 A+ (70+) · 🔵 A (50-69) · ⚪ B · ▲ long · ▼ short · "
             "number = score 0-100 · ⚡ entry already reached · · = nothing valid right now · "
             "◆ = the deck's own entry time frame for that market (forex and crypto 2h, 4h, D; commodities and indices 1h, 2h, D)."
             + na + "Counts are setups, not results: the score is not a win rate and nothing here is backtested.", "",
             "| Market | " + " | ".join(TF_ORDER) + " |", "|---|" + "---|" * len(TF_ORDER)]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['market']} | no data: {r['error']} |" + " |" * len(TF_ORDER))
            continue
        t = _market_type(r)
        deck = DECK_ENTRY_TFS.get(t, set())
        cols = []
        for tf in TF_ORDER:
            if not applicable(t, tf):
                cols.append("n/a")
                continue
            cols.append(_cell_md(cells.get((r["market"], tf))) + (" ◆" if tf in deck else ""))
        lines.append(f"| **{r['market']}** | " + " | ".join(cols) + " |")
    if len(GROUPS) > 1:
        lines += ["", "The first four columns are the deck-style time frames (1h, 2h, 4h, D), the last four the alternatives "
                  "(3h, 6h, 8h, 12h). Daily belongs to both and is shown once."]
    lines += ["", "## Time-frame scoreboard", "", "Best setup per market, counted by time frame.", "",
              "| TF | A+ | A | B | All | Avg score |", "|---|---|---|---|---|---|"]
    for row in scoreboard(cells):
        lines.append(f"| {row['tf']} | {row['a_plus']} | {row['a']} | {row['b']} | {row['all']} | {row['avg']} |")
    lines += ["", "## Shortlist (at most 2 per side)", ""]
    if shortlist_rows:
        lines += ["| Market | TF | Strategy | Side | Tier | Order |", "|---|---|---|---|---|---|"]
        lines += [f"| {s['market']} | {s['tf']} | {SHORT[s['strategy']]} | {s['side']} | {s['tier']} {s['score']} | {_tip(s)} |"
                  for s in shortlist_rows]
    else:
        lines.append("_None right now._")
    lines += ["", "_Technical screen only, not investment advice._"]
    return "\n".join(lines) + "\n"


_CSS = """
:root{color-scheme:dark;--bg:#0f1419;--panel:#171d24;--line:#2a323c;--tx:#e6ebf0;--mut:#8a97a6;--deck:#f5b942}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.4 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;padding:26px 30px}
.wrap{max-width:1560px;margin:0 auto}h1{font-size:21px;margin:0 0 4px}.sub{color:var(--mut);margin-bottom:14px}
.warn{background:#3a2a10;border:1px solid #8a6417;color:#f5c969;padding:8px 12px;border-radius:8px;margin-bottom:16px;font-weight:600;font-size:13px}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:18px;align-items:start}@media (max-width:1100px){.grid{grid-template-columns:1fr}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:18px}
.panel h2{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--mut);margin:0 0 10px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{padding:6px 5px;text-align:center;border-bottom:1px solid var(--line)}
th{font-size:12px;color:var(--mut);font-weight:600}td.mk{text-align:left;font-weight:700;min-width:92px}td.mk small{display:block;color:var(--mut);font-weight:400;font-size:11px}
.grp th{border-bottom:none;padding-bottom:2px;color:var(--tx);font-size:12px}.g1{background:#1d2530}.g2{background:#1d2a28}
.sepL{border-left:2px solid var(--line)}td.cell{min-width:104px}td.deck{box-shadow:inset 0 0 0 1.5px var(--deck);border-radius:6px}
.chip{display:flex;flex-direction:column;align-items:center;border-radius:7px;padding:3px 4px;line-height:1.2}.chip b{font-size:12px}.chip .sc{font-size:15px;font-weight:700}.chip .st{font-size:11px;opacity:.9}
.Ap{background:rgba(31,169,113,.20);color:#5fe3a8}.A{background:rgba(59,130,246,.18);color:#8db8ff}.B{background:rgba(107,118,132,.18);color:#aab4c0}
.none{color:#46505c}.na{color:#46505c;font-size:11px;background:repeating-linear-gradient(135deg,transparent 0 6px,rgba(255,255,255,.03) 6px 12px)}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px;color:var(--mut);font-size:12px;align-items:center}.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.long{color:#5fe3a8}.short{color:#ff8b8b}td.bar{width:80px}td.bar i{display:block;height:7px;border-radius:4px;background:#3b82f6}tr.sepRow td{border-top:2px solid var(--line)}
.note{color:var(--mut);font-size:12px;margin-top:10px}td.left,th.left{text-align:left}
"""


def _chip(s: dict) -> str:
    arrow = "▲" if s["side"] == "long" else "▼"
    cls = s["tier"].replace("+", "p")
    on = " ⚡" if s["state"] == "triggered" else ""
    return (f'<div class="chip {cls}" title="{html.escape(_tip(s))}"><b>{html.escape(s["tier"])}</b>'
            f'<span class="sc">{s["score"]}</span><span class="st">{arrow} {html.escape(SHORT[s["strategy"]])}{on}</span></div>')


def comparison_html(results: list[dict], stamp: str, shortlist_rows: list[dict]) -> str:
    cells = best_cells(results)
    groups = "".join(f'<th colspan="{len(tfs)}" class="{cls}{" sepL" if g else ""}">{html.escape(label)}</th>'
                     for g, (label, tfs, cls) in enumerate(GROUPS))
    head = "".join(f'<th class="{"sepL" if tf in FIRST_OF_GROUP else ""}">{tf}</th>' for tf in TF_ORDER)
    body = ""
    for r in results:
        if "error" in r:
            body += (f'<tr><td class="mk">{html.escape(r["market"])}<small>no data</small></td>'
                     f'<td colspan="{len(TF_ORDER)}" class="none">{html.escape(r["error"])}</td></tr>')
            continue
        t = _market_type(r)
        deck = DECK_ENTRY_TFS.get(t, set())
        tds = f'<td class="mk">{html.escape(r["market"])}<small>{t}</small></td>'
        for tf in TF_ORDER:
            sep = " sepL" if tf in FIRST_OF_GROUP else ""
            if not applicable(t, tf):
                tds += f'<td class="cell na{sep}" title="not a deck time frame for this market, not scanned">n/a</td>'
                continue
            s = cells.get((r["market"], tf))
            tds += f'<td class="cell{" deck" if tf in deck else ""}{sep}">{_chip(s) if s else "<span class=none>–</span>"}</td>'
        body += f"<tr>{tds}</tr>"
    board = ""
    for row in scoreboard(cells):
        board += (f'<tr class="{"sepRow" if row["tf"] in FIRST_OF_GROUP else ""}"><td>{row["tf"]}</td><td>{row["a_plus"]}</td>'
                  f'<td>{row["a"]}</td><td>{row["b"]}</td><td>{row["all"]}</td><td>{row["avg"]}</td>'
                  f'<td class="bar"><i style="width:{row["avg"]}%"></i></td></tr>')
    if shortlist_rows:
        short = "".join(
            f'<tr><td class="left"><b>{html.escape(s["market"])}</b></td><td>{s["tf"]}</td><td>{SHORT[s["strategy"]]}</td>'
            f'<td class="{s["side"]}">{s["side"].title()}</td><td>{s["tier"]} {s["score"]}</td></tr>' for s in shortlist_rows)
        short = ('<table><tr><th class="left">Market</th><th>TF</th><th>Strategy</th><th>Side</th><th>Tier</th></tr>'
                 + short + "</table>")
    else:
        short = '<div class="note">None right now.</div>'
    na_legend = ("<span>n/a = the deck does not use this time frame for that market (not scanned)</span>"
                 if PROFILE["deck_only"] else "")
    title = html.escape(PROFILE["title"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{_CSS}</style></head><body><div class="wrap">
<h1>{title}</h1>
<div class="sub">{html.escape(PROFILE["subtitle"])} &middot; updated {html.escape(stamp)} UTC &middot; forex, metals, oil and indices: day starts 17:00 New York; crypto: 00:00 UTC</div>
<div class="warn">Technical screen only, not investment advice. Scores order setups; they are not win rates and nothing here is backtested. Hover a cell for entry, stop and target.</div>
<div class="grid"><div><div class="panel"><h2>Best setup per market &times; time frame</h2><div class="scroll"><table>
<tr class="grp"><th></th>{groups}</tr>
<tr><th></th>{head}</tr>{body}</table></div>
<div class="legend"><span><span class="dot" style="background:rgba(31,169,113,.5)"></span>A+ (70+)</span><span><span class="dot" style="background:rgba(59,130,246,.5)"></span>A (50&ndash;69)</span><span><span class="dot" style="background:rgba(107,118,132,.5)"></span>B</span>
<span><span class="dot" style="box-shadow:inset 0 0 0 1.5px var(--deck)"></span>the deck's own time frame for that market (forex/crypto 2h, 4h, D &middot; commodities and indices 1h, 2h, D)</span>
<span>&#9650; long &nbsp;&#9660; short &nbsp;&middot;&nbsp; number = score 0&ndash;100 &nbsp;&middot;&nbsp; &#9889; entry already reached</span>{na_legend}</div>
<div class="note">{html.escape(PROFILE["grid_note"])}</div></div></div>
<div><div class="panel"><h2>Time-frame scoreboard</h2><table><tr><th>TF</th><th>A+</th><th>A</th><th>B</th><th>All</th><th>Avg</th><th></th></tr>{board}</table>
<div class="note">Best setup per market, counted by time frame. This counts setups, not results; a backtest is needed to say which time frame performs best.</div></div>
<div class="panel"><h2>Shortlist &middot; max 2 per side</h2>{short}</div></div></div></div></body></html>
"""
