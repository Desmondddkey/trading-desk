# -*- coding: utf-8 -*-
"""rs_alpha_panel.py — RS Alpha 面板（FOCUS › 主題 › RS Alpha 分頁）

上半：四個統計磚 + Leaders Still Leading 表 + The Three Checks
下半：每隻上榜股一張卡（Stock Wall 配色迷你 K 線 + 關鍵數字）
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "rs_alpha.json")
WALL = os.path.join(HERE, "data", "wall_series.json")

C_UP, C_DN, C_MID = "#3b82f6", "#ec4899", "#94a3b8"

CSS = """
.ra-wrap{font-size:12px}
.ra-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:0 0 12px}
.ra-st{border:1px solid rgba(148,163,184,.22);border-radius:8px;padding:8px 10px}
.ra-sv{font-size:22px;font-weight:800;line-height:1.1}
.ra-sk{font-size:11px;opacity:.6;margin-top:2px}
.ra-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.ra-tbl{width:100%;min-width:560px;border-collapse:collapse;font-variant-numeric:tabular-nums}
.ra-tbl th{text-align:left;font-size:11px;letter-spacing:.04em;text-transform:uppercase;
  color:#8b9bb0;padding:5px 6px;border-bottom:1px solid rgba(148,163,184,.25);white-space:nowrap}
.ra-tbl td{padding:5px 6px;border-bottom:1px solid rgba(148,163,184,.10)}
.ra-tbl td:last-child,.ra-tbl th:last-child{text-align:right}
.ra-t a{color:inherit;font-weight:700;text-decoration:none}
.ra-g{opacity:.6;font-size:11px}
.ra-nh{font-size:10px;padding:1px 4px;border-radius:4px;background:rgba(59,130,246,.18);color:#3b82f6;margin-left:4px}
.ra-cols{display:grid;grid-template-columns:1.6fr 1fr;gap:12px}
.ra-box{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:9px 10px}
.ra-bh{font-size:12px;font-weight:800;margin-bottom:6px}
.ra-li{display:flex;gap:6px;margin:5px 0;line-height:1.45}
.ra-li i{font-style:normal}
.ra-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin-top:12px}
.ra-c{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:8px}
.ra-ct{font-weight:800;font-size:12.5px}
.ra-cr{font-size:11px;opacity:.72;margin-top:2px;font-variant-numeric:tabular-nums}
.ra-note{font-size:11px;opacity:.55;margin-top:12px;line-height:1.6}
@media(max-width:820px){.ra-cols{grid-template-columns:1fr}}
@media(max-width:700px){
  .ra-scroll{overflow:visible}
  .ra-tbl{min-width:0;table-layout:auto;font-size:10.5px}
  .ra-tbl th,.ra-tbl td{padding:3px 3px;white-space:nowrap}
  .ra-tbl th{font-size:9.5px}
  .ra-nh{font-size:9px;padding:0 3px;margin-left:2px}
  .ra-tbl th:nth-child(2),.ra-tbl td:nth-child(2){display:none}
  .ra-tbl th,.ra-tbl td{padding:4px 3px;font-size:11px}
  .ra-tbl th:nth-child(1){width:30%}
  .ra-tbl th:nth-child(3){width:15%}
  .ra-tbl th:nth-child(4){width:15%}
  .ra-tbl th:nth-child(5){width:20%}
  .ra-tbl th:nth-child(6){width:20%}
}
"""


_SB = None


def _bars():
    global _SB
    if _SB is None:
        try:
            _SB = json.load(io.open(os.path.join(HERE, "data", "stock_bars.json"), encoding="utf-8")).get("tickers") or {}
        except Exception:                                      # noqa: BLE001
            _SB = {}
    return _SB


def _mini(sym, bars=40, w=140, h=46):
    """K 線 + EMA10／21／50（DeepVue 式三線）"""
    o = _bars().get(sym)
    if not o:
        return ""
    c, hh, ll, oo = o["c"][-bars:], o["h"][-bars:], o["l"][-bars:], o["o"][-bars:]
    e10 = (o.get("e10") or [])[-bars:]
    e21 = (o.get("e21") or o.get("e20") or [])[-bars:]
    e50 = (o.get("e50") or [])[-bars:]
    n = len(c)
    if n < 5:
        return ""
    hi = max(hh)
    lo = min(ll)
    rng = (hi - lo) or 1
    step = (w - 2) / n
    bw = max(1.0, step * 0.6)

    def Y(v):
        return h - 1 - (v - lo) / rng * (h - 2)

    p = []
    for i in range(n):
        x = 1 + i * step + step / 2
        col = C_UP if c[i] >= oo[i] else C_DN
        p.append(f'<line x1="{x:.1f}" y1="{Y(hh[i]):.1f}" x2="{x:.1f}" y2="{Y(ll[i]):.1f}" stroke="{col}" stroke-width="1" opacity=".85"/>')
        t, b2 = Y(max(oo[i], c[i])), Y(min(oo[i], c[i]))
        p.append(f'<rect x="{x-bw/2:.1f}" y="{t:.1f}" width="{bw:.1f}" height="{max(1.0,b2-t):.1f}" fill="{col}"/>')
    for arr, colr, wd in ((e10, "#3b82f6", 1.0), (e21, "#a78bfa", 1.0), (e50, "#94a3b8", 0.9)):
        if len(arr) != n:
            continue
        d = ""
        for i in range(n):
            d += ("L" if i else "M") + f"{1+i*step+step/2:.1f} {Y(arr[i]):.1f} "
        p.append(f'<path d="{d}" fill="none" stroke="{colr}" stroke-width="{wd}" opacity=".95"/>')
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true">'
            + "".join(p) + "</svg>")

def html():
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return '<div class="ra-note">DATA_UNAVAILABLE — 未跑 rs_alpha.py</div>'
    st = d.get("stats") or {}
    rows = d.get("rows") or []
    if not rows:
        return '<div class="ra-note">DATA_UNAVAILABLE — 今日無股票符合 Alpha 條件</div>'

    p = [f"<style>{CSS}</style><div class='ra-wrap'>"]
    tiles = [("in_alpha", "In RS Alpha", f"of {d.get('scanned')} scanned"),
             ("w3", "In RS Alpha 3+ weeks", "≥3 週"),
             ("nh", "RS NH this week", "RS 線 20 日新高"),
             ("est", "Established leaders", "距 52 週高 ≤10%")]
    p.append("<div class='ra-stats'>")
    for k, label, sub in tiles:
        p.append(f"<div class='ra-st'><div class='ra-sv'>{st.get(k,0)}</div>"
                 f"<div class='ra-sk'>{label}<br>{sub}</div></div>")
    p.append("</div>")

    p.append("<div class='ra-cols'><div>")
    p.append("<div class='ra-bh'>Leaders Still Leading</div>")
    p.append("<div class='ra-scroll'><table class='ra-tbl'><thead><tr><th>Ticker</th><th>Group</th>"
             "<th>Weeks</th><th>RS Line</th><th>4 Weeks</th><th>From 52W High</th>"
             "</tr></thead><tbody>")
    for r in rows[:18]:
        nh = '<span class="ra-nh">NH</span>' if r.get("rsline_nh") else ""
        nhbp = '<span class="ra-nh">NHBP</span>' if r.get("nhbp") else ""
        w4 = r.get("w4")
        w4s = "—" if w4 is None else f"{w4:+.2f}%"
        w4c = C_UP if (w4 or 0) > 0 else C_DN
        p.append(f"<tr><td class='ra-t'><a href='https://www.tradingview.com/chart/?symbol={r['t']}' "
                 f"target='_blank' rel='noopener'>{r['t']}</a>{nh}{nhbp}</td>"
                 f"<td class='ra-g'>{r.get('grp','')}</td>"
                 f"<td>{r.get('weeks')}</td><td>{r.get('rs')}</td>"
                 f"<td style='color:{w4c}'>{w4s}</td>"
                 f"<td>{r.get('d52')}%</td></tr>")
    p.append("</tbody></table></div>")
    p.append(f"<div class='ra-note'>{d.get('as_of')}｜掃 {d.get('scanned')} 隻"
             f"（剔 {d.get('dropped')} 隻無足夠價格）｜按 Alpha 週數由高至低排，同週數再按貼 52 週高</div>")
    p.append("</div>")

    # 右邊：三個檢查 + 讀法
    passed = sum(1 for r in rows if r.get("weeks", 0) >= 3)
    longest = max(rows, key=lambda r: r.get("weeks") or 0)
    ext = max((r for r in rows if r.get("w4") is not None), key=lambda r: r["w4"], default=None)
    themes = {}
    for r in rows[:10]:
        themes[r.get("grp", "—")] = themes.get(r.get("grp", "—"), 0) + 1
    top_themes = "、".join(list(themes)[:3])
    p.append("<div>")
    p.append("<div class='ra-box'><div class='ra-bh'>The Three Checks</div>"
             "<div class='ra-li'><i style='color:#22c55e'>✓</i><span>In RS Alpha 3+ weeks"
             f"（{passed}/{len(rows)} 通過）</span></div>"
             "<div class='ra-li'><i style='color:#22c55e'>✓</i><span>RS Line new high this week"
             f"（{st.get('nh',0)} 隻）</span></div>"
             "<div class='ra-li'><i style='color:#22c55e'>✓</i><span>Within 10% of the 52-week high"
             f"（{st.get('est',0)} 隻）</span></div></div>")
    p.append("<div class='ra-box' style='margin-top:8px'><div class='ra-bh'>How I'm reading it</div>"
             f"<div class='ra-li'><i>·</i><span>{passed} of {len(rows)} 隻已連續 3 週以上喺 Alpha。</span></div>"
             f"<div class='ra-li'><i>·</i><span>週數最長：{longest['t']}（{longest.get('weeks')} 週）。</span></div>"
             + (f"<div class='ra-li'><i>·</i><span>4 週最強：{ext['t']} {ext['w4']:+.1f}%"
                f"（距高位 {ext.get('d52')}%，已延伸）。</span></div>" if ext else "")
             + f"<div class='ra-li'><i>·</i><span>唔係單一主題：{top_themes}。</span></div>"
             "</div>")
    p.append("</div></div>")

    p.append("<div class='ra-cards'>")
    for r in rows[:16]:
        p.append(f"<div class='ra-c'><div class='ra-ct'>"
                 f"<a href='https://www.tradingview.com/chart/?symbol={r['t']}' "
                 f"target='_blank' rel='noopener' style='color:inherit;text-decoration:none'>{r['t']}</a>"
                 f"<span style='float:right;opacity:.7;font-size:11px'>RS {r.get('rs')}</span></div>"
                 f"{_mini(r['t'])}"
                 f"<div class='ra-cr'>{r.get('grp','')}</div>"
                 f"<div class='ra-cr'>Alpha {r.get('weeks')} 週 · 距高 {r.get('d52')}%"
                 f" · 4W {'—' if r.get('w4') is None else f'{r[chr(119)+chr(52)]:+.1f}%'}</div></div>")
    p.append("</div>")

    dfn = d.get("defs") or {}
    p.append("<p class='ra-note'>"
             f"<b>RS Alpha</b>：{dfn.get('alpha')}。{dfn.get('weeks')}。"
             f"{dfn.get('nh')}。{dfn.get('nhbp')}。{dfn.get('est')}。"
             f"{dfn.get('d52')}，{dfn.get('w4')}。"
             "<br>呢個係按上面定義自建，唔係 Levelup 原指標（原指標有自家 Bars Since Alpha 計算）；"
             "數字每次 build 重算，跟盤前／盤後更新。</p>")
    p.append("</div>")
    return "".join(p)


if __name__ == "__main__":
    print(html()[:200])
