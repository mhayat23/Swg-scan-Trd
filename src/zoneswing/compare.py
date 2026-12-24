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
from .ui import BASE_CSS, dubai, shortlist_card, stamp_html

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
    lines = [f"# {PROFILE['title']} - {dubai(stamp)}", "",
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
.grid{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:18px;align-items:start}@media (max-width:1150px){.grid{grid-template-columns:1fr}}
.mx th,.mx td{text-align:center;padding:8px 6px}.mx th.l,.mx td.mk{text-align:left;padding-left:14px}
.mx tr.grp th{background:#fff;border-top:none;border-bottom:none;padding:10px 6px 4px;font-size:11.5px;color:var(--navy);letter-spacing:.03em}
.mx tr.grp th.g1{box-shadow:inset 0 -2px 0 #1d4ed8}.mx tr.grp th.g2{box-shadow:inset 0 -2px 0 #0f8a4b}.mx tr.grp th.g0{box-shadow:inset 0 -2px 0 #94a3b8}
.sepL{border-left:1px solid var(--line)}td.cell{min-width:96px}
td.deck .chip,td.deck.empty1{outline:1.5px solid #f2a93b;outline-offset:1px}
.chip{display:inline-flex;flex-direction:column;align-items:center;border-radius:8px;padding:3px 8px;line-height:1.2;min-width:80px}
.chip b{font-size:11px;letter-spacing:.03em}.chip .sc{font-size:15px;font-weight:700}.chip .st{font-size:11px;opacity:.85}
.Ap{background:#dff5e8;color:#0b6b3a}.A{background:#e0eaff;color:#1a40a8}.B{background:#eef1f5;color:#4a5667}
.none{color:#b4bdc9}.na{color:#b4bdc9;font-size:11px;background:repeating-linear-gradient(135deg,transparent 0 6px,rgba(15,27,45,.035) 6px 12px)}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px;color:var(--mut);font-size:12px;align-items:center}
.dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:-1px}
td.bar{width:90px}td.bar{vertical-align:middle}td.bar i{display:inline-block;vertical-align:middle;height:7px;border-radius:4px;background:#1d4ed8}tr.sepRow td{border-top:2px solid var(--line)}
"""


def _chip(s: dict) -> str:
    arrow = "▲" if s["side"] == "long" else "▼"
    cls = s["tier"].replace("+", "p")
    on = " ⚡" if s["state"] == "triggered" else ""
    return (f'<div class="chip {cls}" title="{html.escape(_tip(s))}"><b>{html.escape(s["tier"])}</b>'
            f'<span class="sc">{s["score"]}</span><span class="st">{arrow} {html.escape(SHORT[s["strategy"]])}{on}</span></div>')


def _order_text(s: dict) -> str:
    fill = s["deeper_entry"] if s.get("deeper_entry") is not None else s["entry"]
    limit = s["order"] == "limit" or s.get("deeper_entry") is not None
    return ("Buy" if s["side"] == "long" else "Sell") + (" limit " if limit else " stop ") + _p(fill)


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
        board += (f'<tr class="{"sepRow" if row["tf"] in FIRST_OF_GROUP else ""}"><td class="l"><b>{row["tf"]}</b></td><td>{row["a_plus"]}</td>'
                  f'<td>{row["a"]}</td><td>{row["b"]}</td><td>{row["all"]}</td><td>{row["avg"]}</td>'
                  f'<td class="bar"><i style="width:{row["avg"]}%"></i></td></tr>')
    short = shortlist_card(shortlist_rows, SHORT, _order_text, _p, True, "market")
    na_legend = ("<span>n/a = the deck does not use this time frame for that market (not scanned)</span>"
                 if PROFILE["deck_only"] else "")
    title = html.escape(PROFILE["title"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{BASE_CSS}{_CSS}</style></head><body><div class="wrap">
<div class="bar"><div><h1>{title}</h1><div class="sub">{html.escape(PROFILE["subtitle"])}</div></div>
<div class="when">Updated {stamp_html(stamp)}</div></div>
{short}
<div class="grid"><div><section class="card"><header><h2>Best setup per market &times; time frame</h2><span class="hint">hover a cell for entry, stop and target</span></header>
<div class="body"><div class="scroll"><table class="mx">
<tr class="grp"><th></th>{groups}</tr>
<tr><th class="l">Market</th>{head}</tr>{body}</table></div>
<div class="legend"><span><span class="dot" style="background:#0f8a4b"></span>A+ (70+)</span><span><span class="dot" style="background:#1d4ed8"></span>A (50&ndash;69)</span><span><span class="dot" style="background:#cbd5e1"></span>B</span>
<span><span class="dot" style="outline:1.5px solid #f2a93b"></span>the deck's own time frame (forex/crypto 2h, 4h, D &middot; commodities and indices 1h, 2h, D)</span>
<span>&#9650; long &nbsp;&#9660; short &nbsp;&middot;&nbsp; number = score 0&ndash;100 &nbsp;&middot;&nbsp; &#9889; entry already reached</span>{na_legend}</div>
<div class="note">{html.escape(PROFILE["grid_note"])}</div></div></section></div>
<div><section class="card"><header><h2>Time-frame scoreboard</h2></header><div class="scroll"><table><thead><tr><th class="l">TF</th><th>A+</th><th>A</th><th>B</th><th>All</th><th>Avg</th><th></th></tr></thead><tbody>{board}</tbody></table></div>
<div class="body"><div class="note">Best setup per market, counted by time frame. This counts setups, not results; a backtest is needed to say which time frame performs best.</div></div></section></div></div>
<div class="foot">Technical screen only, not investment advice. Scores order setups; they are not win rates and nothing here is backtested. Forex, metals, oil and indices: day starts 17:00 New York (02:00 Dubai in winter); crypto: 00:00 UTC (04:00 Dubai). All times on this page are Dubai time.</div>
</div></body></html>
"""
