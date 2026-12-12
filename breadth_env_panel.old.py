"""Environment 面板：市場內部廣度（重建 NEL #environment 版面；自建數值）。"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "breadth_env.json")


def _line_svg(vals, dates, ref=50.0, w=320, h=90):
    if not vals:
        return ""
    lo, hi = 0.0, 100.0
    step = w / max(1, len(vals) - 1)
    pts = " ".join(f"{i*step:.1f},{h - (v-lo)/(hi-lo)*h:.1f}" for i, v in enumerate(vals))
    ry = h - (ref - lo) / (hi - lo) * h
    last = vals[-1]
    col = "#22c55e" if last >= ref else "#ef4444"
    return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" style="width:100%;height:{h}px;display:block">'
            f'<line x1="0" x2="{w}" y1="{ry:.1f}" y2="{ry:.1f}" stroke="#94a3b8" stroke-dasharray="4 3" stroke-width=".8" opacity=".7"/>'
            f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.6"/></svg>')


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<div class="nxt-block"><h3>Environment · 市場內部</h3><p>未載入：{type(e).__name__}</p></div>'
    L, S = d["latest"], d.get("series") or {}
    pool = d.get("pool") or 1

    def pc(v):
        return 0 if v is None else round(v / pool * 100, 1)

    up4p, dn4p = pc(L["up4"]), pc(L["dn4"])
    r5, r10 = L.get("ratio5") or 0, L.get("ratio10") or 0

    if (dn4p >= 30) or (r10 and r10 < 0.85) or (r5 and r5 < 0.70 and dn4p > up4p * 2):
        verdict, tone = "防守 · 精兵", "#ef4444"
        note = "賣壓仍然偏高；先處理風險，只留最強而收縮嘅候選，等參與度改善＋圖表觸發才加風險。"
    elif (r10 and r10 >= 1.25) and (r5 and r5 >= 1.10) and up4p >= 18 and dn4p < 15:
        verdict, tone = "擴張 · 可審視突破", "#22c55e"
        note = "日常參與度同滾動廣度同步改善；集中睇強勢組群中收縮、未延伸嘅領導股。"
    else:
        verdict, tone = "中性 · 選擇性", "#f59e0b"
        note = "兩邊都未極端；跟隨最強組群，倉位細，等確認。"

    def tile(label, up, dn, sub=""):
        return (f'<div class="env-m"><div class="env-l">{label}{sub}</div>'
                f'<div class="env-v"><b style="color:#22c55e">{up}</b>'
                f'<span>／</span><b style="color:#ef4444">{dn}</b></div></div>')

    a40 = L.get("above40")
    a40p = L.get("above40_prev")
    delta = "" if (a40 is None or a40p is None) else f"{a40 - a40p:+.2f} pp"
    net_chg = L.get("net_change")

    return f"""<style>
.env-w{{margin-top:8px}}
.env-vd{{border-left:3px solid {tone};padding:2px 0 2px 9px;margin:0 0 8px}}
.env-vd b{{display:block;font-size:15px;color:{tone};font-weight:800}}
.env-vd p{{margin:3px 0 0;font-size:10.5px;opacity:.75;line-height:1.45}}
.env-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:6px;margin:0 0 8px}}
.env-m{{border:1px solid rgba(148,163,184,.2);border-radius:7px;padding:5px 7px}}
.env-l{{font-size:9.5px;opacity:.62;margin-bottom:2px}}
.env-v{{font-size:13px;font-variant-numeric:tabular-nums}}
.env-v span{{opacity:.35;margin:0 3px}}
.env-chart{{border:1px solid rgba(148,163,184,.2);border-radius:7px;padding:6px 7px 2px;margin:0 0 6px}}
.env-ch-t{{display:flex;justify-content:space-between;font-size:10px;opacity:.7;margin-bottom:3px}}
.env-f{{display:flex;flex-wrap:wrap;gap:5px;font-size:10px;margin-top:4px}}
.env-f i{{font-style:normal;border:1px solid rgba(148,163,184,.28);border-radius:5px;padding:1px 6px}}
</style>
<div class="nxt-block env-w"><h3>Environment · 市場內部</h3>
<div class="env-vd"><b>{verdict}</b><p>{note}</p></div>
<div class="env-grid">
 {tile("Daily ±4%", L["up4"], L["dn4"], f'　淨 {L["net"]:+d}' + (f'（前日 {net_chg:+d}）' if net_chg is not None else ""))}
 {tile("Quarter ±25%", L["q_up"], L["q_dn"])}
 {tile("34 sessions ±13%", L["s34_up"], L["s34_dn"])}
 {tile("Month ±25%", L["m_up"], L["m_dn"])}
 {tile("Month ±50%", L["m50_up"], L["m50_dn"])}
</div>
<div class="env-chart">
 <div class="env-ch-t"><span>Above 40-day average</span><span><b>{a40}%</b> {delta}</span></div>
 {_line_svg(S.get("above40") or [], S.get("dates") or [])}
</div>
<div class="env-f">
 <i>5D pressure {r5:.2f}×</i><i>10D pressure {r10:.2f}×</i>
 <i>池 {pool} 隻</i><i>{d.get('as_of','')}</i>
</div>
<p class="nxt-note">自建：本地流動池量度，數字只可同自己歷史比較（NEL 用全美股，所以數字唔會一樣）。虛線＝50%。</p>
</div>"""
