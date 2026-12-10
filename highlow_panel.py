"""主題 › Highs/Lows：52 週貼高／貼低，按行業分組（對照 DeepVue 版面）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "highlow.json")

GREEN, RED = "#22c55e", "#ef4444"


def _col(items, colour, empty):
    if not items:
        return f'<div class="hl-e">{empty}</div>'
    out = []
    for g in items[:14]:
        chips = "".join(
            f'<a class="hl-b" style="--c:{colour}" href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
            f' target="_blank" rel="noopener">{html.escape(r["t"])}'
            f'<i>{int(r["rs"]) if r["rs"] is not None else "—"}</i></a>' for r in g["t"])
        out.append(f'<div class="hl-g"><div class="hl-gh"><span>{html.escape(g["ind"])}</span>'
                   f'<b>{g["n"]}</b></div><div class="hl-cs">{chips}</div></div>')
    return "".join(out)


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="hl-note">Highs/Lows 未載入：{type(e).__name__}</p>'
    tot = (d["nh"] + d["nl"]) or 1
    gw = d["nh"] / tot * 100
    return f"""<style>
.hl{{margin-top:10px}}
.hl-top{{display:flex;gap:8px;margin-bottom:8px}}
.hl-h{{flex:1 1 0;background:{GREEN};color:#04170b;border-radius:6px 6px 0 0;padding:4px 8px;
 font-size:9.5px;font-weight:700;display:flex;justify-content:space-between}}
.hl-h.red{{background:{RED};color:#1c0606}}
.hl-bar{{display:flex;height:4px;border-radius:2px;overflow:hidden;margin-bottom:8px}}
.hl-bar i{{background:{GREEN};display:block}}
.hl-bar b{{background:{RED};display:block}}
.hl-two{{display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:start}}
.hl-col{{border:1px solid rgba(148,163,184,.18);border-radius:8px;padding:6px;min-width:0}}
.hl-g{{margin:0 0 7px}}
.hl-gh{{display:flex;justify-content:space-between;font-size:8.6px;opacity:.85;margin-bottom:3px}}
.hl-gh b{{font-variant-numeric:tabular-nums;opacity:.6;font-weight:600}}
.hl-cs{{display:flex;flex-wrap:wrap;gap:3px}}
.hl-b{{display:inline-flex;align-items:center;gap:3px;border:1px solid color-mix(in srgb, var(--c) 45%, transparent);
 background:color-mix(in srgb, var(--c) 12%, transparent);color:var(--c);border-radius:3px;
 padding:1px 4px;font-size:7.6px;text-decoration:none;white-space:nowrap}}
.hl-b i{{font-style:normal;font-size:6.8px;opacity:.75}}
.hl-e{{font-size:9px;opacity:.5}}
.hl-note{{font-size:10px;opacity:.55}}
@media(max-width:760px){{
 .hl-two{{grid-template-columns:1fr}}
}}
</style>
<div class="hl">
<div class="hl-top">
 <div class="hl-h"><span>New Highs</span><span>{d['nh']}（{d['nh_pct']}%）</span></div>
 <div class="hl-h red"><span>New Lows</span><span>{d['nl']}（{d['nl_pct']}%）</span></div>
</div>
<div class="hl-bar"><i style="width:{gw:.1f}%"></i><b style="width:{100-gw:.1f}%"></b></div>
<div class="hl-two">
 <div class="hl-col">{_col(d['highs'], GREEN, '今日冇貼 52 週高嘅股票。')}</div>
 <div class="hl-col">{_col(d['lows'], RED, '今日冇貼 52 週低嘅股票。')}</div>
</div>
<p class="hl-note" style="margin:6px 0 0">{d['as_of']} · 樣本 {d['n']} 隻 · 新高＝今日創 52 週新高或距 52 週高 ≤2%；新低＝距 52 週低 ≤2%</p>
</div>"""
