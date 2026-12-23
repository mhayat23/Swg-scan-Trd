"""Results page and overview table for the stocks repo: one row per stock, grouped by market (US, UAE, PSX).

Each row shows the stock's best live setup (highest tier, then score) with the order to place, plus every other live
setup in one line. Two renderings come from the same data: a markdown overview (opens inside GitHub) and a dark
self-contained page for GitHub Pages (docs/index.html). Scores order setups; they are not win rates.
"""
from __future__ import annotations

import html

TITLE = "Stocks zone scanner"
SUBTITLE = "US, UAE (DFM, ADX) and PSX stocks · Daily entry · Weekly intermediate · Monthly higher time frame"
REGIONS = [("US", "US stocks"), ("UAE", "UAE stocks (DFM and ADX)"), ("PSX", "PSX stocks (KMI)")]
TIER_RANK = {"A+": 0, "A": 1, "B": 2}
SHORT = {"inside_candle": "Inside Candle", "engulf": "Engulf", "rectangle_breakout": "Rectangle Breakout",
         "trendline_breakout": "Trendline Breakout", "ema_8_20": "EMA 8/20", "pro_gap": "Pro Gap", "ftf": "Follow the Footprints"}
FLAG_TEXT = {"green": "reacting from a Weekly/Monthly demand zone", "red": "reacting from a Weekly/Monthly supply zone",
             "cyan": "approaching a Weekly/Monthly zone"}


def _p(x) -> str:
    return "-" if x is None else f"{x:.5g}"


def _live(r: dict) -> list[dict]:
    return sorted((s for s in r.get("setups", []) if s["tier"] in TIER_RANK), key=lambda s: (TIER_RANK[s["tier"]], -s["score"]))


def _order(s: dict) -> str:
    fill = s["deeper_entry"] if s.get("deeper_entry") is not None else s["entry"]
    limit = s["order"] == "limit" or s.get("deeper_entry") is not None
    word = ("Buy" if s["side"] == "long" else "Sell") + (" limit" if limit else " stop")
    txt = f"{word} {_p(fill)}" + (" (deeper entry)" if s.get("deeper_entry") is not None else "")
    return txt + (" - TRIGGERED" if s["state"] == "triggered" else "")


def _region(r: dict) -> str:
    return r.get("region") or "US"


def summary(results: list[dict]) -> dict[str, dict]:
    out = {}
    for code, _ in REGIONS:
        rs = [r for r in results if _region(r) == code]
        best = [(_live(r) or [None])[0] for r in rs if "error" not in r]
        out[code] = {"stocks": len(rs), "a_plus": sum(1 for s in best if s and s["tier"] == "A+"),
                     "a": sum(1 for s in best if s and s["tier"] == "A"), "b": sum(1 for s in best if s and s["tier"] == "B"),
                     "none": sum(1 for s in best if s is None), "nodata": sum(1 for r in rs if "error" in r)}
    return out


def _sorted_rows(results: list[dict], code: str) -> list[dict]:
    rs = [r for r in results if _region(r) == code and "error" not in r]
    def key(r):
        live = _live(r)
        return (TIER_RANK[live[0]["tier"]], -live[0]["score"], r["market"]) if live else (9, 0, r["market"])
    return sorted(rs, key=key)


def comparison_md(results: list[dict], stamp: str, shortlist_rows: list[dict], demo: bool = False) -> str:
    lines = [f"# {TITLE} - {stamp} UTC" + (" (SAMPLE DATA)" if demo else ""), "",
             "Best valid setup per stock. 🟢 A+ (70+) · 🔵 A (50-69) · ⚪ B · ▲ long · ▼ short · score 0-100 (not a win rate, "
             "nothing here is backtested). Shorts are shown for US stocks only.", ""]
    emoji = {"A+": "🟢", "A": "🔵", "B": "⚪"}
    for code, title in REGIONS:
        lines += [f"## {title}", "", "| Stock | Flag | Best setup | Order | Stop | Target | Room (R) | Other setups |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in _sorted_rows(results, code):
            live = _live(r)
            if live:
                b = live[0]
                arrow = "▲" if b["side"] == "long" else "▼"
                others = "; ".join(f"{SHORT[s['strategy']]} {s['tier']} {s['score']}" for s in live[1:5]) or "-"
                lines.append(f"| **{r['market']}** {r['label']} | {r['flag']} | {emoji[b['tier']]} {b['tier']} **{b['score']}** {arrow} "
                             f"{SHORT[b['strategy']]} | {_order(b)} | {_p(b['stop'])} | {_p(b['target'])} | {_p(b['room_rr'])} | {others} |")
            else:
                lines.append(f"| **{r['market']}** {r['label']} | {r['flag']} | · | | | | | |")
        lines.append("")
    lines += ["## Shortlist (at most 2 per side)", ""]
    if shortlist_rows:
        lines += ["| Stock | Strategy | Side | Tier | Order | Stop | Target |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {s['market']} | {SHORT[s['strategy']]} | {s['side']} | {s['tier']} {s['score']} | {_order(s)} | "
                  f"{_p(s['stop'])} | {_p(s['target'])} |" for s in shortlist_rows]
    else:
        lines.append("_None right now._")
    bad = [r for r in results if "error" in r]
    if bad:
        lines += ["", "## Data status", ""] + [f"- **{r['market']}** ({r.get('label', '')}): {r['error']}" for r in bad]
    lines += ["", "_Technical screen only, not investment advice._"]
    return "\n".join(lines) + "\n"


_CSS = """
:root{color-scheme:dark;--bg:#0f1419;--panel:#171d24;--line:#2a323c;--tx:#e6ebf0;--mut:#8a97a6}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.4 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;padding:26px 30px}
.wrap{max-width:1560px;margin:0 auto}h1{font-size:21px;margin:0 0 4px}.sub{color:var(--mut);margin-bottom:14px}
.warn{background:#3a2a10;border:1px solid #8a6417;color:#f5c969;padding:8px 12px;border-radius:8px;margin-bottom:16px;font-weight:600;font-size:13px}
.demo{background:#3a1d1d;border-color:#8a3030;color:#ff9d9d}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:18px;align-items:start}@media (max-width:1100px){.grid{grid-template-columns:1fr}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:18px}
.panel h2{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--mut);margin:0 0 10px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{padding:6px 6px;text-align:center;border-bottom:1px solid var(--line)}
th{font-size:12px;color:var(--mut);font-weight:600}td.l,th.l{text-align:left}td.mk{text-align:left;font-weight:700;min-width:150px}td.mk small{display:block;color:var(--mut);font-weight:400;font-size:11px}
.chip{display:inline-flex;flex-direction:column;align-items:center;border-radius:7px;padding:3px 8px;line-height:1.2;min-width:92px}.chip b{font-size:12px}.chip .sc{font-size:15px;font-weight:700}.chip .st{font-size:11px;opacity:.9}
.Ap{background:rgba(31,169,113,.20);color:#5fe3a8}.A{background:rgba(59,130,246,.18);color:#8db8ff}.B{background:rgba(107,118,132,.18);color:#aab4c0}
.none{color:#46505c}.long{color:#5fe3a8}.short{color:#ff8b8b}.mut{color:var(--mut);font-size:12px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%}.green{background:#1fa971}.red{background:#e5534b}.cyan{background:#39c5cf}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:6px;color:var(--mut);font-size:12px;align-items:center}
.note{color:var(--mut);font-size:12px;margin-top:10px}.stale{color:#f5c969;font-size:11px}
"""


def _chip(s: dict) -> str:
    arrow = "▲" if s["side"] == "long" else "▼"
    on = " ⚡" if s["state"] == "triggered" else ""
    return (f'<div class="chip {s["tier"].replace("+", "p")}"><b>{html.escape(s["tier"])}</b><span class="sc">{s["score"]}</span>'
            f'<span class="st">{arrow} {html.escape(SHORT[s["strategy"]])}{on}</span></div>')


def _rows_html(results: list[dict], code: str) -> str:
    out = ""
    for r in _sorted_rows(results, code):
        live = _live(r)
        flag = r.get("flag") or ""
        dot = f'<span class="dot {flag}" title="{html.escape(FLAG_TEXT.get(flag, ""))}"></span>' if flag in FLAG_TEXT else '<span class="none">–</span>'
        stale = ' <span class="stale">old data</span>' if r.get("stale") else ""
        name = f'<td class="mk">{html.escape(r["market"])}{stale}<small>{html.escape(r.get("label", ""))}</small></td>'
        if live:
            b = live[0]
            others = "<br>".join(f'{html.escape(SHORT[s["strategy"]])} {s["tier"]} {s["score"]} {"▲" if s["side"] == "long" else "▼"}' for s in live[1:5]) or "–"
            out += (f'<tr>{name}<td>{dot}</td><td>{_chip(b)}</td><td class="l {b["side"]}">{html.escape(_order(b))}</td>'
                    f'<td>{_p(b["stop"])}</td><td>{_p(b["target"])}</td><td>{_p(b["room_rr"])}</td><td class="l mut">{others}</td></tr>')
        else:
            out += f'{"<tr>"}{name}<td>{dot}</td><td colspan="6" class="none">no valid setup right now</td></tr>'
    return out


def comparison_html(results: list[dict], stamp: str, shortlist_rows: list[dict], demo: bool = False) -> str:
    title = html.escape(TITLE)
    sections = ""
    for code, name in REGIONS:
        n = sum(1 for r in results if _region(r) == code)
        sections += (f'<div class="panel"><h2>{html.escape(name)} &middot; {n}</h2><div class="scroll"><table>'
                     '<tr><th class="l">Stock</th><th>Flag</th><th>Best setup</th><th class="l">Order</th><th>Stop</th><th>Target</th>'
                     f'<th>Room (R)</th><th class="l">Other setups</th></tr>{_rows_html(results, code)}</table></div></div>')
    rows = ""
    for code, name in REGIONS:
        s = summary(results)[code]
        rows += (f'<tr><td class="l">{code}</td><td>{s["a_plus"]}</td><td>{s["a"]}</td><td>{s["b"]}</td><td>{s["none"]}</td>'
                 f'<td>{s["nodata"]}</td></tr>')
    if shortlist_rows:
        short = "".join(f'<tr><td class="l"><b>{html.escape(s["market"])}</b></td><td>{html.escape(SHORT[s["strategy"]])}</td>'
                        f'<td class="{s["side"]}">{s["side"].title()}</td><td>{s["tier"]} {s["score"]}</td></tr>' for s in shortlist_rows)
        short = '<table><tr><th class="l">Stock</th><th>Strategy</th><th>Side</th><th>Tier</th></tr>' + short + "</table>"
    else:
        short = '<div class="note">None right now.</div>'
    bad = [r for r in results if "error" in r]
    status = ("<br>".join(f'<b>{html.escape(r["market"])}</b>: {html.escape(r["error"])}' for r in bad)
              if bad else "Every stock loaded.")
    demo_bar = '<div class="warn demo">SAMPLE DATA: random prices to test the layout. These are not real setups.</div>' if demo else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{_CSS}</style></head><body><div class="wrap">
<h1>{title}</h1>
<div class="sub">{html.escape(SUBTITLE)} &middot; updated {html.escape(stamp)} UTC</div>
{demo_bar}<div class="warn">Technical screen only, not investment advice. Scores order setups; they are not win rates and nothing here is backtested. Shorts are shown for US stocks only.</div>
<div class="grid"><div>{sections}
<div class="legend"><span>Flag: <span class="dot green"></span> reacting from a demand zone &nbsp;<span class="dot red"></span> from a supply zone &nbsp;<span class="dot cyan"></span> approaching a zone</span>
<span>Tier: A+ (70+) &middot; A (50&ndash;69) &middot; B &nbsp;&middot;&nbsp; &#9650; long &nbsp;&#9660; short &nbsp;&middot;&nbsp; &#9889; entry already reached</span></div></div>
<div><div class="panel"><h2>Best setup per stock, by market</h2><table><tr><th class="l">Market</th><th>A+</th><th>A</th><th>B</th><th>None</th><th>No data</th></tr>{rows}</table></div>
<div class="panel"><h2>Shortlist &middot; max 2 per side</h2>{short}</div>
<div class="panel"><h2>Data status</h2><div class="note" style="margin-top:0">{status}</div></div></div></div></div></body></html>
"""
