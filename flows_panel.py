"""Flow · 機構資金面板（重建 @mmonis Institutional Flow 三步；自建近似，非原供應商指標）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "flows.json")


def _m(v):
    if v is None:
        return "—"
    if v >= 1e9:
        return f"${v/1e9:.2f}B"
    if v >= 1e6:
        return f"${v/1e6:.2f}M"
    if v >= 1e3:
        return f"${v/1e3:.0f}K"
    return f"${v:.0f}"


def html_block() -> str:
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<div class="nxt-block"><h3>Flow · 機構資金</h3><p>未載入：{type(e).__name__}</p></div>'

    rows = []
    for r in d.get("rows", []):
        b = r.get("best") or {}
        tags = []
        if r.get("whale"):
            tags.append('<i class="fl-t w">WHALE</i>')
        if "對沖成分" in (r.get("note") or []):
            tags.append('<i class="fl-t h">對沖</i>')
        if "可能組合" in (r.get("note") or []):
            tags.append('<i class="fl-t s">組合</i>')
        if r.get("days", 1) >= 3:
            tags.append(f'<i class="fl-t c">連續{r["days"]}日</i>')
        dircls = "c" if r.get("dir") == "CALL" else ("p" if r.get("dir") == "PUT" else "n")
        agg = r.get("agg_med")
        agg_s = "—" if agg is None else f"{agg*100:.0f}%"
        rows.append(
            f'<tr><td class="sy"><a href="https://www.tradingview.com/chart/?symbol={r["t"]}" '
            f'target="_blank" rel="noopener">{html.escape(r["t"])}</a></td>'
            f'<td class="d {dircls}">{r.get("dir","—")}</td>'
            f'<td class="num">{_m(r.get("prem"))}</td>'
            f'<td class="num">{r.get("clusters",0)}｜{r.get("whale",0)}</td>'
            f'<td class="num">{b.get("dte","—")}d ${b.get("strike","—"):g}</td>'
            f'<td class="num">{agg_s}</td>'
            f'<td class="sc">{r.get("score",0)}</td>'
            f'<td class="tg">{"".join(tags) or "—"}</td></tr>')

    return f"""<style>
.fl-wrap{{margin-top:8px}}
.fl-sum{{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px;font-size:10.5px}}
.fl-k{{border:1px solid rgba(148,163,184,.28);border-radius:6px;padding:2px 7px}}
.fl-k b{{font-variant-numeric:tabular-nums}}
.fl-scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
.fl-tbl{{width:100%;min-width:560px;border-collapse:collapse;font-size:10.5px}}
.fl-tbl th{{font-size:9.5px;text-align:right;font-weight:600;opacity:.6;padding:3px 5px;
 border-bottom:1px solid rgba(148,163,184,.25);white-space:nowrap}}
.fl-tbl th:first-child,.fl-tbl th:last-child{{text-align:left}}
.fl-tbl td{{padding:3px 5px;text-align:right;font-variant-numeric:tabular-nums;
 border-bottom:1px solid rgba(148,163,184,.12);white-space:nowrap}}
.fl-tbl td.sy{{text-align:left;font-weight:600}}
.fl-tbl td.sy a{{color:inherit;text-decoration:none}}
.fl-tbl td.d.c{{color:#22c55e}} .fl-tbl td.d.p{{color:#ef4444}} .fl-tbl td.d.n{{opacity:.5}}
.fl-tbl td.sc{{font-weight:700}}
.fl-tbl td.tg{{text-align:left}}
.fl-t{{font-style:normal;font-size:8.6px;border-radius:3px;padding:0 4px;margin-right:3px;
 border:1px solid currentColor;opacity:.9}}
.fl-t.w{{color:#f59e0b}} .fl-t.h{{color:#94a3b8}} .fl-t.s{{color:#a78bfa}} .fl-t.c{{color:#38bdf8}}
.fl-note{{font-size:9.5px;opacity:.62;line-height:1.45;margin:7px 0 0}}
html[data-theme="light"] .fl-tbl td.d.c{{color:#15803d}}
html[data-theme="light"] .fl-tbl td.d.p{{color:#b91c1c}}
html[data-theme="light"] .fl-t.w{{color:#b45309}}
html[data-theme="light"] .fl-t.s{{color:#6d28d9}}
html[data-theme="light"] .fl-t.c{{color:#0369a1}}
.fl-t{{margin-left:3px}}
@media(max-width:760px){{
 .fl-tbl{{min-width:340px;font-size:10px}}
 .fl-tbl th:nth-child(6),.fl-tbl td:nth-child(6),
 .fl-tbl th:nth-child(7),.fl-tbl td:nth-child(7){{display:none}}
 .fl-tbl th:nth-child(4),.fl-tbl td:nth-child(4),
 .fl-tbl th:nth-child(5),.fl-tbl td:nth-child(5){{display:none}}
 .fl-tbl th:nth-child(3),.fl-tbl td:nth-child(3){{white-space:nowrap}}
 .fl-tbl td.tg{{white-space:normal;max-width:64px}}
 .fl-tbl th,.fl-tbl td{{padding:3px 4px}}
}}
</style>
<div class="nxt-block fl-wrap"><h3>Flow · 機構資金 <span style="font-size:9.5px;opacity:.55">@mmonis 三步重建</span></h3>
<div class="fl-sum">
 <span class="fl-k">掃 <b>{d.get('pool',0)}</b> 隻</span>
 <span class="fl-k">有成交 <b>{d.get('scanned',0)}</b></span>
 <span class="fl-k">機構級 <b>{d.get('inst',0)}</b></span>
 <span class="fl-k">WHALE <b>{d.get('whales',0)}</b></span>
 <span class="fl-k">總 premium <b>{_m(d.get('total_prem',0))}</b></span>
</div>
<div class="fl-scroll" data-ownscroll="1"><table class="fl-tbl">
<thead><tr><th>代號</th><th>方向</th><th>總 Premium</th><th>集群｜Whale</th><th>最大合約</th>
<th>掃 Ask</th><th>分</th><th>標籤</th></tr></thead>
<tbody>{''.join(rows) or '<tr><td colspan="8" style="text-align:left;opacity:.5">今日冇達門檻嘅期權成交。</td></tr>'}</tbody>
</table></div>
<p class="fl-note">{d.get('as_of','')} 收市數據 · 三步邏輯：① 係唔係機構（≥$250K 集群、≥$1M whale、掃 ask）② 係唔係真注（剔除長年期深度價外 put 同 call/put 同時大額＝組合）③ 上下文（連續出現日數）。<br>
自建近似，非 LevelFields／原供應商指標；premium＝lastPrice×volume×100，冇逐筆 tape，所以「掃 ask」用 bid/ask 位置代替。</p>
</div>"""
