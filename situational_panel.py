"""FOCUS › 大市：Situational Awareness（風險燈＋延伸＋結構＋QQQ 圖）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "situational.json")

W, H = 620, 210
ML, MR, MT, MB = 30, 8, 10, 16


def _chart(s):
    px, e, m = s["px"], s["e21"], s["s50"]
    vals = [v for v in px + e + [x for x in m if x] if v is not None]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.08 or 1
    lo -= pad
    hi += pad
    n = len(px)
    sx = lambda i: ML + i / max(1, n - 1) * (W - ML - MR)
    sy = lambda v: H - MB - (v - lo) / (hi - lo) * (H - MT - MB)
    p = [f'<svg viewBox="0 0 {W} {H}" class="sa-svg" preserveAspectRatio="none">']
    # 50MA 之上／之下淡色底
    for i in range(1, n):
        if m[i] is None or m[i - 1] is None:
            continue
        col = "#3b82f6" if px[i] >= m[i] else "#ef4444"
        p.append(f'<rect x="{sx(i-1):.1f}" y="{sy(max(m[i-1],m[i])):.1f}" '
                 f'width="{(sx(i)-sx(i-1))+0.8:.1f}" height="{abs(sy(m[i-1])-sy(m[i]))+2:.1f}" '
                 f'fill="{col}" opacity="0.10"/>')
    # 價格線（分段上色）
    for i in range(1, n):
        col = "#22d3ee" if px[i] >= e[i] else "#f87171"
        p.append(f'<line x1="{sx(i-1):.1f}" y1="{sy(px[i-1]):.1f}" x2="{sx(i):.1f}" '
                 f'y2="{sy(px[i]):.1f}" stroke="{col}" stroke-width="1.4"/>')
    for arr, col, wdt in ((e, "#38bdf8", 0.9), (m, "#94a3b8", 1.1)):
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(arr) if v is not None)
        p.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wdt}" opacity="0.85"/>')
    p.append(f'<text x="{ML}" y="{H-4}" class="sa-ax">{s["d"][0]}</text>')
    p.append(f'<text x="{W-MR}" y="{H-4}" class="sa-ax" text-anchor="end">{s["d"][-1]}</text>')
    p.append("</svg>")
    return "".join(p)


def _gauge(label, gap, rank, unit="日"):
    # -2%..+2% 刻度，超出即夾住
    pos = max(0.0, min(1.0, (gap + 2) / 4))
    col = "#22c55e" if 0 <= rank <= 70 else ("#f59e0b" if rank > 70 else "#ef4444")
    return (f'<div class="sa-g"><div class="sa-gl">{label}</div>'
            f'<div class="sa-gv" style="color:{col}">{gap:+.2f}%</div>'
            f'<div class="sa-gb"><i style="left:{pos*100:.1f}%;background:{col}"></i>'
            f'<u style="left:50%"></u></div>'
            f'<div class="sa-gr">2 年百分位 {rank if rank is not None else "—"}</div></div>')


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="sa-note">Situational 未載入：{type(e).__name__}</p>'
    r = d["risk"]
    lab = r["label"]
    col = {"RISK ON": "#22c55e", "RISK OFF": "#ef4444"}.get(lab, "#f59e0b")
    rows = [("距 5 日線", r["g5"]), ("距 10 日線", r["g10"]),
            ("距 21 日線", r["g21"]), ("距 63 日線", r["g63"])]
    kn = "".join(f'<div class="sa-k"><span>{k}</span><b style="color:{"#22c55e" if v>0 else "#ef4444"}">'
                 f'{v:+.2f}%</b></div>' for k, v in rows)
    extra = []
    if r.get("breadth50") is not None:
        extra.append(f'廣度 &gt;50MA {r["breadth50"]}%')
    if r.get("vix") is not None:
        extra.append(f'VIX {r["vix"]}')
    st = d["structure"]
    stc = "#22c55e" if st["label"] == "HH/HL" else ("#ef4444" if st["label"] == "LH/LL" else "#f59e0b")
    return f"""<style>
.sa-w{{margin-top:10px}}
.sa-h{{font-size:13px;font-weight:800;margin:0 0 2px}}
.sa-sub{{font-size:10.5px;opacity:.62;margin:0 0 8px}}
.sa-top{{display:grid;grid-template-columns:112px 1fr;gap:8px;margin-bottom:8px}}
.sa-card{{border:1px solid {col}55;background:{col}12;border-radius:8px;padding:8px;text-align:center}}
.sa-card b{{display:block;font-size:13px;font-weight:800;color:{col};letter-spacing:.02em}}
.sa-card span{{font-size:9px;opacity:.65}}
.sa-ks{{display:grid;grid-template-columns:1fr 1fr;gap:2px 10px}}
.sa-k{{display:flex;justify-content:space-between;font-size:11px;border-bottom:1px solid rgba(148,163,184,.12);padding:2px 0}}
.sa-k b{{font-variant-numeric:tabular-nums}}
.sa-gs{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px}}
.sa-g{{border:1px solid rgba(148,163,184,.18);border-radius:8px;padding:6px 8px}}
.sa-gl{{font-size:10px;opacity:.6}}
.sa-gv{{font-size:15px;font-weight:800;font-variant-numeric:tabular-nums}}
.sa-gb{{position:relative;height:4px;background:rgba(148,163,184,.18);border-radius:2px;margin:5px 0 3px}}
.sa-gb i{{position:absolute;top:-2px;width:8px;height:8px;border-radius:50%;transform:translateX(-4px)}}
.sa-gb u{{position:absolute;top:-3px;width:1px;height:10px;background:rgba(148,163,184,.5)}}
.sa-gr{{font-size:9px;opacity:.55}}
.sa-st{{font-size:11px;margin:0 0 6px}}
.sa-st b{{color:{stc}}}
.sa-svg{{width:100%;height:auto;display:block;border:1px solid rgba(148,163,184,.14);border-radius:8px}}
.sa-ax{{font-size:7.5px;fill:currentColor;opacity:.45}}
.sa-note{{font-size:10px;opacity:.55}}
@media(max-width:700px){{
 .sa-top{{grid-template-columns:96px 1fr}}
 .sa-card b{{font-size:11.5px}}
 .sa-gv{{font-size:13px}}
}}
</style>
<div class="sa-w">
<div class="sa-h">Situational Awareness</div>
<div class="sa-sub">{d['as_of']} · QQQ · 自建指標（非 Alex／Levelup 原指標）</div>
<div class="sa-top">
  <div class="sa-card"><b>{lab}</b><span>綜合分 {r['score']:+d}／5</span></div>
  <div class="sa-ks">{kn}</div>
</div>
<div class="sa-gs">{_gauge('DAILY 距 10 日線', d['daily']['gap'], d['daily']['rank'])}
{_gauge('WEEKLY 距 10 週線', d['weekly']['gap'], d['weekly']['rank'])}</div>
<div class="sa-st">結構：<b>{st['label']}</b>（最近 swing {st.get('last_hi','—')} / {st.get('last_lo','—')}）{'　'.join(extra)}</div>
{_chart(d['series'])}
</div>"""
