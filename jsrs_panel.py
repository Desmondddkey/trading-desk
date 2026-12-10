"""主題 › JS RS：相對強度總表（深色，對照 JanviewTT RS Table 版面）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "jsrs.json")


def _pct_cell(v, dark=True):
    if v is None:
        return '<td class="n">—</td>'
    a = min(abs(v) / 8, 1)
    if v >= 0:
        bg = f"rgba(34,197,94,{0.10 + a * 0.45:.2f})"
        col = "#dcfce7" if dark else "#14532d"
    else:
        bg = f"rgba(239,68,68,{0.10 + a * 0.45:.2f})"
        col = "#fee2e2" if dark else "#7f1d1d"
    return f'<td style="background:{bg};color:{col}">{v:+.1f}%</td>'


def _score_cell(v):
    if v is None:
        return '<td class="n">—</td>'
    col = "#22c55e" if v >= 60 else ("#ef4444" if v < 40 else "#94a3b8")
    return f'<td style="color:{col};font-weight:600">{v:.1f}%</td>'


def _hist(vals):
    if not vals:
        return '<td class="n">—</td>'
    bars = []
    for v in vals:
        h = min(abs(v) * 14, 11)
        col = "#22c55e" if v > 0 else "#ef4444"
        bars.append(f'<i style="height:{max(1.2,h):.1f}px;background:{col};'
                    f'align-self:{"flex-end" if v>0 else "flex-start"}"></i>')
    return f'<td class="hc"><span class="hh">{"".join(bars)}</span></td>'


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="jrs-note">JS RS 未載入：{type(e).__name__}</p>'
    body = []
    for g in d["groups"]:
        body.append(f'<tr class="grp"><td colspan="9">{html.escape(g["group"])}</td></tr>')
        for r in g["rows"]:
            if r.get("na"):
                body.append(f'<tr><td class="nm">{html.escape(r["name"])} <b>{r["t"]}</b></td>'
                            f'<td class="n" colspan="8">—</td></tr>')
                continue
            body.append(
                f'<tr><td class="nm"><a href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
                f' target="_blank" rel="noopener">{html.escape(r["name"])}</a> <b>{r["t"]}</b></td>'
                + _score_cell(r.get("thrust")) + _score_cell(r.get("rs_pct")) + _hist(r.get("hist"))
                + _pct_cell(r.get("intra")) + _pct_cell(r.get("d1")) + _pct_cell(r.get("m1"))
                + _pct_cell(r.get("m3")) + _pct_cell(r.get("off")) + "</tr>")
    return f"""<style>
.jrs{{margin-top:10px;background:#0a0e14;border:1px solid #1c2430;border-radius:10px;padding:8px;color:#dbe4ef}}
.jrs h3{{font-size:12.5px;margin:0 0 2px;font-weight:700}}
.jrs .sub{{font-size:8.6px;color:#6b7b90;margin:0 0 7px}}
.jrs-scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
.jrs table{{width:100%;min-width:640px;border-collapse:collapse;font-size:9px}}
.jrs th{{font-size:7.6px;color:#7c8ba1;text-align:right;font-weight:600;padding:3px 4px;
 border-bottom:1px solid #1c2430;white-space:nowrap}}
.jrs th:first-child{{text-align:left}}
.jrs td{{padding:2.5px 4px;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;
 border-bottom:1px solid rgba(28,36,48,.7)}}
.jrs td.nm{{text-align:left;color:#c3cfdd}}
.jrs td.nm b{{color:#6b7b90;font-weight:600;font-size:7.6px;margin-left:3px}}
.jrs td.nm a{{color:inherit;text-decoration:none}}
.jrs tr.grp td{{background:#111823;color:#8fa1b6;font-size:7.8px;letter-spacing:.06em;
 text-align:left;padding:4px 5px;font-weight:700}}
.jrs td.n{{color:#3f4c5e}}
.jrs td.hc{{width:92px}}
.jrs .hh{{display:inline-flex;align-items:center;gap:.7px;height:12px}}
.jrs .hh i{{width:2.2px;border-radius:1px;display:block}}
.jrs-note{{font-size:10px;opacity:.6}}
html[data-theme="light"] .jrs{{background:#fff;border-color:#e3e8f0;color:#0f172a}}
html[data-theme="light"] .jrs th{{color:#94a3b8;border-color:#e8edf4}}
html[data-theme="light"] .jrs td{{border-color:#eef2f7}}
html[data-theme="light"] .jrs td.nm{{color:#1e293b}}
html[data-theme="light"] .jrs tr.grp td{{background:#f1f5f9;color:#475569}}
</style>
<div class="jrs">
<div class="jrs-h"><h3>JS RS · 相對強度總表</h3></div>
<p class="sub">{d['as_of']} · 基準 {d['bench']} · 自建定義：RS Thrust = 近 20 日跑贏大市日數 %；1M RS % = 1 個月相對回報嘅百分位</p>
<div class="jrs-scroll" data-ownscroll="1">
<table>
<thead><tr><th>名稱 / 代號</th><th>RS Thrust</th><th>1M RS %</th><th>1M Chart</th>
<th>Intraday</th><th>1D</th><th>1M</th><th>3M</th><th>Off 52W</th></tr></thead>
<tbody>{''.join(body)}</tbody></table>
</div>
</div>"""
