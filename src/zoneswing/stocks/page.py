"""Results page and overview table for the stocks repo: one row per stock, grouped by market (US, UAE, PSX).

Each row shows the stock's best live setup (highest tier, then score) with the order to place, plus every other live
setup in one line. Two renderings come from the same data: a markdown overview (opens inside GitHub) and a dark
self-contained page for GitHub Pages (docs/index.html). Scores order setups; they are not win rates.
"""
from __future__ import annotations

import html

from ..ui import BASE_CSS, dubai, shortlist_card, stamp_html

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


def _md_shariah(r: dict) -> str:
    return f" _({r['shariah']})_" if r.get("shariah") else ""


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
    lines = [f"# {TITLE} - {dubai(stamp)}" + (" (SAMPLE DATA)" if demo else ""), "",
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
                lines.append(f"| **{r['market']}** {r['label']}{_md_shariah(r)} | {r['flag']} | {emoji[b['tier']]} {b['tier']} **{b['score']}** {arrow} "
                             f"{SHORT[b['strategy']]} | {_order(b)} | {_p(b['stop'])} | {_p(b['target'])} | {_p(b['room_rr'])} | {others} |")
            else:
                lines.append(f"| **{r['market']}** {r['label']}{_md_shariah(r)} | {r['flag']} | · | | | | | |")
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
td.mk{min-width:150px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%}.green{background:#1fa971}.red{background:#e5534b}.cyan{background:#2aa7b5}
.chip{display:inline-flex;flex-direction:column;align-items:center;border-radius:8px;padding:3px 8px;line-height:1.2;min-width:92px}
.chip b{font-size:11px;letter-spacing:.03em}.chip .sc{font-size:15px;font-weight:700}.chip .st{font-size:11px;opacity:.85}
.Ap{background:#dff5e8;color:#0b6b3a}.A{background:#e0eaff;color:#1a40a8}.B{background:#eef1f5;color:#4a5667}
.none{color:#b4bdc9}.stale{color:var(--amber);font-size:11px;font-weight:600}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--mut);font-size:12px;align-items:center;margin:2px 0 14px}
td.c,th.c{text-align:center}
.warnbox{background:var(--amberbg);border:1px solid #f0d49a;color:#6b4506;border-radius:12px;padding:12px 16px;margin-bottom:18px;font-size:13px}
.warnbox code{background:#fff;border:1px solid #f0d49a;border-radius:5px;padding:0 5px}
.pills{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.pill{display:inline-flex;align-items:center;gap:5px;background:#f1f4f8;border:1px solid var(--line);border-radius:999px;padding:2px 9px;font-size:12px;font-weight:600;color:#334155}
tr.quiet td{white-space:normal;background:#fafbfd}
.shr{display:inline-block;margin-left:4px;padding:0 6px;border-radius:999px;font-size:10px;font-weight:700;letter-spacing:.02em;vertical-align:middle;border:1px solid}
.shr.ok{background:#e8f6ee;color:#17693a;border-color:#b6e0c6}.shr.no{background:#fdecec;color:#a12626;border-color:#f3c0c0}.shr.mix{background:#fff6e0;color:#8a5a00;border-color:#f0d49a}
"""


def _shariah_tag(value: str) -> str:
    """Small label next to a ticker: Shariah / Non-Shariah / Disputed (screeners disagree). Blank = no tag."""
    v = (value or "").strip()
    if not v:
        return ""
    cls = {"shariah": "ok", "non-shariah": "no"}.get(v.lower(), "mix")
    return f' <span class="shr {cls}">{html.escape(v)}</span>'


def _chip(s: dict) -> str:
    arrow = "▲" if s["side"] == "long" else "▼"
    on = " ⚡" if s["state"] == "triggered" else ""
    return (f'<div class="chip {s["tier"].replace("+", "p")}"><b>{html.escape(s["tier"])}</b><span class="sc">{s["score"]}</span>'
            f'<span class="st">{arrow} {html.escape(SHORT[s["strategy"]])}{on}</span></div>')


def _rows_html(results: list[dict], code: str) -> str:
    out, quiet = "", []
    for r in _sorted_rows(results, code):
        live = _live(r)
        flag = r.get("flag") or ""
        dot = f'<span class="dot {flag}" title="{html.escape(FLAG_TEXT.get(flag, ""))}"></span>' if flag in FLAG_TEXT else '<span class="none">–</span>'
        stale = ' <span class="stale">old data</span>' if r.get("stale") else ""
        if not live:
            quiet.append(f'<span class="pill" title="{html.escape(r.get("label", ""))}">{dot if flag in FLAG_TEXT else ""}{html.escape(r["market"])}{stale}{_shariah_tag(r.get("shariah", ""))}</span>')
            continue
        name = f'<td class="mk">{html.escape(r["market"])}{stale}{_shariah_tag(r.get("shariah", ""))}<small>{html.escape(r.get("label", ""))}</small></td>'
        b = live[0]
        others = "<br>".join(f'{html.escape(SHORT[s["strategy"]])} {s["tier"]} {s["score"]} {"▲" if s["side"] == "long" else "▼"}' for s in live[1:5]) or "–"
        out += (f'<tr>{name}<td class="c">{dot}</td><td class="c">{_chip(b)}</td><td class="l {b["side"]}">{html.escape(_order(b))}</td>'
                f'<td>{_p(b["stop"])}</td><td>{_p(b["target"])}</td><td>{_p(b["room_rr"])}</td><td class="l mut">{others}</td></tr>')
    if not out:
        out = '<tr><td colspan="8" class="none l">No stock in this market has a valid setup right now.</td></tr>'
    if quiet:
        out += (f'<tr class="quiet"><td colspan="8" class="l"><span class="mut">No valid setup right now ({len(quiet)}):</span>'
                f'<div class="pills">{"".join(quiet)}</div></td></tr>')
    return out


def _order_text(s: dict) -> str:
    return _order(s)


def comparison_html(results: list[dict], stamp: str, shortlist_rows: list[dict], demo: bool = False) -> str:
    title = html.escape(TITLE)
    summ = summary(results)
    tot = {k: sum(v[k] for v in summ.values()) for k in ("stocks", "a_plus", "a", "b", "none", "nodata")}
    kpis = "".join(f'<div class="kpi"><span>{html.escape(lab)}</span><b>{tot[k]}</b></div>'
                   for lab, k in (("Stocks scanned", "stocks"), ("A+ setups", "a_plus"), ("A setups", "a"), ("B setups", "b"),
                                  ("No setup", "none"), ("No data", "nodata")))
    sections = ""
    for code, name in REGIONS:
        s = summ[code]
        sections += (f'<section class="card"><header><h2>{html.escape(name)}</h2><span class="hint">{s["stocks"]} stocks &middot; '
                     f'A+ {s["a_plus"]} &middot; A {s["a"]} &middot; B {s["b"]}</span></header><div class="scroll"><table><thead>'
                     '<tr><th class="l">Stock</th><th class="c">Flag</th><th class="c">Best setup</th><th class="l">Order</th><th>Stop</th><th>Target</th>'
                     f'<th>Room (R)</th><th class="l">Other setups</th></tr></thead><tbody>{_rows_html(results, code)}</tbody></table></div></section>')
    tags = {r["market"]: r.get("shariah", "") for r in results}
    short = shortlist_card([{**s, "tag_html": _shariah_tag(tags.get(s["market"], ""))} for s in shortlist_rows],
                           SHORT, _order_text, _p, False, "stock")
    bad = [r for r in results if "error" in r]
    notice = ""
    if bad:
        pills = "".join(f'<span class="pill" title="{html.escape(r.get("label", ""))}">{html.escape(r["market"])}</span>' for r in bad)
        notice = (f'<div class="warnbox"><b>{len(bad)} of {len(results)} stocks could not be scanned.</b> No price history was found for '
                  'them, so no setup can be calculated and none is shown for them (the scanner does not guess). '
                  'Add a daily price file for each in the <code>data</code> folder, for example <code>data/ADIB.AE.csv</code>, '
                  f'and the next scan includes them.<div class="pills">{pills}</div></div>')
    demo_bar = '<div class="demo">SAMPLE DATA: random prices to test the layout. These are not real setups.</div>' if demo else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{BASE_CSS}{_CSS}</style></head><body><div class="wrap">
<div class="bar"><div><h1>{title}</h1><div class="sub">{html.escape(SUBTITLE)}</div></div><div class="when">Updated {stamp_html(stamp)}</div></div>
{demo_bar}{short}
<div class="kpis">{kpis}</div>
{notice}
{sections}
<div class="legend"><span>Flag: <span class="dot green"></span> reacting from a demand zone &nbsp;<span class="dot red"></span> from a supply zone &nbsp;<span class="dot cyan"></span> approaching a zone</span>
<span>Tier: A+ (70+) &middot; A (50&ndash;69) &middot; B &nbsp;&middot;&nbsp; &#9650; long &nbsp;&#9660; short &nbsp;&middot;&nbsp; &#9889; entry already reached</span></div>
<div class="foot">Technical screen only, not investment advice. Scores order setups; they are not win rates and nothing here is backtested. Shorts are shown for US stocks only. All times on this page are Dubai time.</div>
</div></body></html>
"""
