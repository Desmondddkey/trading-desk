"""主題 › JS RS：相對強度總表（深色，對照 JanviewTT RS Table 版面）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "jsrs.json")


def _pct_cell(v):
    if v is None:
        return '<td class="n">—</td>'
    lvl = min(int(abs(v) / 8 * 5) + 1, 6)
    cls = f"p{'u' if v >= 0 else 'd'}{lvl}"
    return f'<td class="{cls}">{v:+.1f}%</td>'


def _score_cell(v):
    if v is None:
        return '<td class="n">—</td>'
    cls = "sc-hi" if v >= 60 else ("sc-lo" if v < 40 else "sc-mid")
    return f'<td class="{cls}">{v:.1f}%</td>'


def _hist(vals):
    """21 日相對回報，中線上下分叉柱（同原圖一致）。"""
    if not vals:
        return '<td class="n">—</td>'
    W, H, mid, step = 66, 16, 8.0, 3.1
    bars = []
    for i, v in enumerate(vals[-21:]):
        h = min(abs(v) * 2.4, 7.2)
        x = i * step + 0.6
        if v >= 0:
            bars.append(f'<rect x="{x:.1f}" y="{mid-h:.1f}" width="1.9" height="{h:.1f}" fill="#22c55e"/>')
        else:
            bars.append(f'<rect x="{x:.1f}" y="{mid:.1f}" width="1.9" height="{h:.1f}" fill="#ef4444"/>')
    return (f'<td class="hc"><svg class="jrsv" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<line x1="0" y1="{mid}" x2="{W}" y2="{mid}" stroke="currentColor" stroke-opacity=".25" '
            f'stroke-width=".6"/>{"".join(bars)}</svg></td>')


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
.jrs td.hc{{width:70px}}
.jrs svg.jrsv{{display:block;color:#94a3b8}}
.jrs td.sc-hi{{color:#22c55e;font-weight:600}}
.jrs td.sc-mid{{color:#94a3b8;font-weight:600}}
.jrs td.sc-lo{{color:#ef4444;font-weight:600}}
.jrs td.pu1{{background:rgba(34,197,94,0.17);color:#e8fbef}}
.jrs td.pu2{{background:rgba(34,197,94,0.25);color:#e8fbef}}
.jrs td.pu3{{background:rgba(34,197,94,0.32);color:#e8fbef}}
.jrs td.pu4{{background:rgba(34,197,94,0.40);color:#e8fbef}}
.jrs td.pu5{{background:rgba(34,197,94,0.47);color:#e8fbef}}
.jrs td.pu6{{background:rgba(34,197,94,0.55);color:#e8fbef}}
.jrs td.pd1{{background:rgba(239,68,68,0.17);color:#fdeaea}}
.jrs td.pd2{{background:rgba(239,68,68,0.25);color:#fdeaea}}
.jrs td.pd3{{background:rgba(239,68,68,0.32);color:#fdeaea}}
.jrs td.pd4{{background:rgba(239,68,68,0.40);color:#fdeaea}}
.jrs td.pd5{{background:rgba(239,68,68,0.47);color:#fdeaea}}
.jrs td.pd6{{background:rgba(239,68,68,0.55);color:#fdeaea}}
html[data-theme="light"] .jrs td.sc-hi{{color:#15803d}}
html[data-theme="light"] .jrs td.sc-mid{{color:#475569}}
html[data-theme="light"] .jrs td.sc-lo{{color:#b91c1c}}
html[data-theme="light"] .jrs td.n{{color:#94a3b8}}
html[data-theme="light"] .jrs td.pu1{{background:rgba(34,197,94,0.11);color:#14532d}}
html[data-theme="light"] .jrs td.pu2{{background:rgba(34,197,94,0.17);color:#14532d}}
html[data-theme="light"] .jrs td.pu3{{background:rgba(34,197,94,0.23);color:#14532d}}
html[data-theme="light"] .jrs td.pu4{{background:rgba(34,197,94,0.28);color:#14532d}}
html[data-theme="light"] .jrs td.pu5{{background:rgba(34,197,94,0.34);color:#14532d}}
html[data-theme="light"] .jrs td.pu6{{background:rgba(34,197,94,0.39);color:#14532d}}
html[data-theme="light"] .jrs td.pd1{{background:rgba(239,68,68,0.11);color:#7f1d1d}}
html[data-theme="light"] .jrs td.pd2{{background:rgba(239,68,68,0.17);color:#7f1d1d}}
html[data-theme="light"] .jrs td.pd3{{background:rgba(239,68,68,0.23);color:#7f1d1d}}
html[data-theme="light"] .jrs td.pd4{{background:rgba(239,68,68,0.28);color:#7f1d1d}}
html[data-theme="light"] .jrs td.pd5{{background:rgba(239,68,68,0.34);color:#7f1d1d}}
html[data-theme="light"] .jrs td.pd6{{background:rgba(239,68,68,0.39);color:#7f1d1d}}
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
