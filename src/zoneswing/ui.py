"""Shared look for the Swing Setup pages: a clean light 'portfolio' style, the shortlist first, numbers in tabular figures.

compare.py (the 17-market tabs) and stocks/page.py (the stocks tab) both build their pages from these pieces, so the
five tabs look the same.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta

BASE_CSS = """
:root{--bg:#f3f5f9;--card:#fff;--line:#e2e8f0;--line2:#edf1f6;--tx:#0f1b2d;--mut:#64748b;--navy:#0b1f3a;--blue:#1d4ed8;
--up:#0f8a4b;--upbg:#e3f6ec;--dn:#c62828;--dnbg:#fdeaea;--amber:#b45309;--amberbg:#fff6e0}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 Inter,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
padding:22px 28px 30px;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
.wrap{max-width:1500px;margin:0 auto}
.bar{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.bar h1{font-size:18px;margin:0;font-weight:700;letter-spacing:-.01em}.bar .sub{color:var(--mut);font-size:12.5px}
.bar .when{color:var(--mut);font-size:12.5px;white-space:nowrap}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;box-shadow:0 1px 2px rgba(15,27,45,.04);margin-bottom:18px;overflow:hidden}
.card>header{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:14px 18px 10px;flex-wrap:wrap}
.card>header h2{margin:0;font-size:15px;font-weight:700;letter-spacing:-.005em}.card>header .hint{color:var(--mut);font-size:12.5px}
.card .body{padding:0 18px 16px}.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%}
th{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--mut);font-weight:600;text-align:right;padding:9px 12px;
background:#f8fafc;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
td{padding:11px 12px;border-bottom:1px solid var(--line2);text-align:right;white-space:nowrap}
th.l,td.l{text-align:left}tr:last-child td{border-bottom:none}tbody tr:hover td{background:#fafbfd}
td.mk{text-align:left;font-weight:700}td.mk small{display:block;color:var(--mut);font-weight:500;font-size:11.5px}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:11.5px;font-weight:700;letter-spacing:.02em}
.t-Ap{background:#0f8a4b;color:#fff}.t-A{background:#1d4ed8;color:#fff}.t-B{background:#e2e8f0;color:#475569}
.side-long{background:var(--upbg);color:var(--up)}.side-short{background:var(--dnbg);color:var(--dn)}
.long{color:var(--up)}.short{color:var(--dn)}.mut{color:var(--mut)}.num{font-weight:600}
.score{font-weight:700;margin-left:6px}.trig{background:var(--amberbg);color:var(--amber);margin-left:6px}
.empty{padding:26px 18px 30px;text-align:center;color:var(--mut)}.empty b{display:block;color:var(--tx);font-size:14px;margin-bottom:3px}
.note{color:var(--mut);font-size:12px;margin-top:10px}
.foot{color:var(--mut);font-size:12px;margin-top:6px;line-height:1.5}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:18px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 16px}
.kpi span{display:block;color:var(--mut);font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;font-weight:600}
.kpi b{font-size:24px;font-weight:700;letter-spacing:-.02em}
.demo{background:#fdeaea;border:1px solid #f3b8b8;color:#8f1d1d;padding:9px 14px;border-radius:10px;margin-bottom:14px;font-weight:600;font-size:13px}
@media (max-width:720px){body{padding:14px 12px 24px}.card .body{padding:0 10px 12px}}
"""


def dubai(stamp: str) -> str:
    """'2026-12-24 02:56' (UTC, as the scans stamp it) -> '24 Dec 2026, 06:56 Dubai time'."""
    try:
        t = datetime.strptime(stamp.strip()[:16], "%Y-%m-%d %H:%M") + timedelta(hours=4)
        return f"{t.day} {t:%b %Y}, {t:%H:%M} Dubai time"
    except ValueError:
        return f"{stamp} UTC"


def dubai_ts(ts) -> str:
    """Timestamp (naive UTC) -> '2026-12-24 06:56 Dubai'."""
    return f"{ts + timedelta(hours=4):%Y-%m-%d %H:%M} Dubai"


def stamp_html(stamp: str) -> str:
    return html.escape(dubai(stamp))


def badge(tier: str, score: int | None = None, triggered: bool = False) -> str:
    cls = "t-" + tier.replace("+", "p")
    out = f'<span class="badge {cls}">{html.escape(tier)}</span>'
    if score is not None:
        out += f'<span class="score">{score}</span>'
    if triggered:
        out += '<span class="badge trig" title="the entry price has already been reached">TRIGGERED</span>'
    return out


def side_badge(side: str) -> str:
    return f'<span class="badge side-{side}">{"▲ LONG" if side == "long" else "▼ SHORT"}</span>'


def shortlist_card(rows: list[dict], strategy_names: dict, order_text, p, show_tf: bool, label: str,
                   note: str = "") -> str:
    """The shortlisted trades as a card with one full row per trade (entry, stop, target, room)."""
    head = (f'<header><h2>Shortlisted trades</h2><span class="hint">Best setup per {label}, at most 2 positions per side'
            f'{(" &middot; " + note) if note else ""}</span></header>')
    if not rows:
        return (f'<section class="card">{head}<div class="empty"><b>No shortlisted trade right now</b>'
                'Nothing passes every rule at the moment. The scan refreshes automatically.</div></section>')
    th = (f'<tr><th class="l">{label.title()}</th>{"<th>TF</th>" if show_tf else ""}<th class="l">Strategy</th><th>Side</th>'
          '<th>Quality</th><th class="l">Order</th><th>Stop</th><th>Target (2R)</th><th>Room</th></tr>')
    body = ""
    for s in rows:
        room = "-" if s.get("room_rr") is None else f'{s["room_rr"]:.2f}R'
        tf_cell = f'<td>{html.escape(s["tf"])}</td>' if show_tf else ""
        body += (f'<tr><td class="mk">{html.escape(s["market"])}{s.get("tag_html", "")}</td>{tf_cell}'
                 f'<td class="l">{html.escape(strategy_names[s["strategy"]])}</td><td>{side_badge(s["side"])}</td>'
                 f'<td>{badge(s["tier"], s["score"], s["state"] == "triggered")}</td>'
                 f'<td class="l num {s["side"]}">{html.escape(order_text(s))}</td><td class="num">{p(s["stop"])}</td>'
                 f'<td class="num">{p(s["target"])}</td><td>{room}</td></tr>')
    return f'<section class="card">{head}<div class="scroll"><table><thead>{th}</thead><tbody>{body}</tbody></table></div></section>'
