"""主題 › 位置圖：leaders 喺 21 日線與週線延伸上嘅分佈（自建、非 Levelup 原指標）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "leaders_map.json")

COL = {"action": "#22c55e", "strength": "#3b82f6", "weak": "#ef4444", "hot": "#f59e0b"}
NAME = {"action": "可入場", "strength": "已離開 21 日線", "weak": "21 日線下", "hot": "週線過熱"}

W, H = 620, 460
ML, MR, MT, MB = 34, 12, 16, 34
X0, X1 = -2.0, 5.0
Y0, Y1 = -2.0, 5.0


def _sx(x):
    return ML + (x - X0) / (X1 - X0) * (W - ML - MR)


def _sy(y):
    return H - MB - (y - Y0) / (Y1 - Y0) * (H - MT - MB)


def _svg(d):
    p = []
    p.append(f'<svg viewBox="0 0 {W} {H}" class="lm-svg" preserveAspectRatio="xMidYMid meet">')
    # 可入場區
    p.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#22c55e" '
             'fill-opacity="0.06" stroke="#22c55e" stroke-opacity="0.45" '
             'stroke-dasharray="4 3"/>' % (_sx(0), _sy(4), _sx(1.5) - _sx(0), _sy(0) - _sy(4)))
    p.append('<text x="%.1f" y="%.1f" class="lm-zl">可入場區</text>'
             % (_sx(0) + 6, _sy(4) + 12))
    for g in range(int(Y0), int(Y1) + 1):
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="lm-g"/>'
                 % (ML, _sy(g), W - MR, _sy(g)))
        p.append('<text x="%d" y="%.1f" class="lm-ax" text-anchor="end">%+d</text>'
                 % (ML - 5, _sy(g) + 3, g))
    for g in range(int(X0), int(X1) + 1):
        p.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="lm-g"/>'
                 % (_sx(g), MT, _sx(g), H - MB))
        p.append('<text x="%.1f" y="%d" class="lm-ax" text-anchor="middle">%+d</text>'
                 % (_sx(g), H - MB + 13, g))
    p.append('<text x="%d" y="%d" class="lm-lb" text-anchor="end">← 21 日線下　距 21 日線（ATR）　線上 →</text>'
             % (W - MR, H - 4))
    p.append('<text x="%d" y="%d" class="lm-lb" transform="rotate(-90 %d %d)">週線延伸（ATR）</text>'
             % (12, H // 2, 12, H // 2))
    for q in sorted(d["pts"], key=lambda r: r["z"] == "action"):
        c = COL.get(q["z"], "#94a3b8")
        cx, cy = _sx(q["x"]), _sy(q["y"])
        lab = (q["z"] == "action" and (q["rs"] or 0) >= 90) or q["z"] == "weak"
        p.append('<g><circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>%s'
                 '<title>%s · X %+.2f · Y %+.2f · RS %s · 距52高 %s%%</title></g>'
                 % (cx, cy, c,
                    ('<text x="%.1f" y="%.1f" class="lm-t">%s</text>'
                     % (cx + 4, cy - 3, html.escape(q["t"]))) if lab else "",
                    q["t"],
                    q["x"], q["y"], q["rs"] if q["rs"] is not None else "—",
                    q["d52"] if q["d52"] is not None else "—"))
    p.append("</svg>")
    return "".join(p)


def _clusters(d):
    from collections import Counter
    tot = Counter()
    act = Counter()
    for q in d["pts"]:
        tot[q["sec"]] += 1
        if q["z"] == "action":
            act[q["sec"]] += 1
    rows = sorted(tot.items(), key=lambda kv: (-act[kv[0]], -kv[1]))[:10]
    mx = max(v for _, v in rows) or 1
    out = []
    for sec, n in rows:
        a = act[sec]
        out.append(
            '<div class="lm-cr"><div class="lm-cn">%s</div>'
            '<div class="lm-cb"><i style="width:%.0f%%"></i><b style="width:%.0f%%"></b></div>'
            '<div class="lm-cc">%d/%d</div></div>'
            % (html.escape(sec), a / mx * 100, (n - a) / mx * 100, a, n))
    return "".join(out)


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="lm-note">位置圖未載入：{type(e).__name__}</p>'
    s = d["stats"]
    tiles = "".join(
        f'<div class="lm-st"><b>{s[k]}</b><span style="color:{COL[k]}">{NAME[k]}</span></div>'
        for k in ("action", "strength", "weak", "hot"))
    return f"""<style>
.lm-w{{margin-top:10px}}
.lm-h{{font-size:13px;font-weight:800;margin:0 0 2px}}
.lm-sub{{font-size:10.5px;opacity:.62;margin:0 0 8px}}
.lm-sts{{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin:0 0 8px}}
.lm-st{{border:1px solid rgba(148,163,184,.2);border-radius:6px;padding:4px 5px;text-align:center}}
.lm-st b{{display:block;font-size:15px;font-weight:800;line-height:1.1}}
.lm-st span{{font-size:9px}}
.lm-body{{display:flex;gap:10px;align-items:flex-start}}
.lm-left{{flex:1 1 auto;min-width:0}}
.lm-right{{flex:0 0 168px}}
.lm-svg{{width:100%;height:auto;display:block}}
.lm-g{{stroke:rgba(148,163,184,.13);stroke-width:.6}}
.lm-ax{{font-size:7.5px;fill:currentColor;opacity:.5}}
.lm-lb{{font-size:8px;fill:currentColor;opacity:.55}}
.lm-zl{{font-size:8.5px;fill:#22c55e;opacity:.85}}
.lm-t{{font-size:7px;fill:currentColor;opacity:.75}}
.lm-crl{{font-size:10px;font-weight:700;margin:0 0 4px;opacity:.8}}
.lm-cr{{display:grid;grid-template-columns:1fr auto;gap:1px 5px;margin:0 0 4px}}
.lm-cn{{grid-column:1/3;font-size:9.5px;opacity:.85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.lm-cb{{display:flex;height:5px;border-radius:3px;overflow:hidden;background:rgba(148,163,184,.16)}}
.lm-cb i{{background:#22c55e;display:block}}
.lm-cb b{{background:rgba(148,163,184,.45);display:block}}
.lm-cc{{font-size:9px;opacity:.6;font-variant-numeric:tabular-nums}}
.lm-note{{font-size:10px;opacity:.55;margin:6px 0 0}}
@media(max-width:700px){{
 .lm-body{{display:block}}
 .lm-right{{margin-top:8px}}
 .lm-st b{{font-size:13px}}
 .lm-st span{{font-size:8px}}
}}
</style>
<div class="lm-w">
<div class="lm-h">Where each leader sits</div>
<div class="lm-sub">{d['as_of']} · {d['n']} 隻 · X = 距日線 EMA21（ATR）· Y = 距週線 EMA10（ATR）· 自建定義，非 Levelup 原指標</div>
<div class="lm-sts">{tiles}</div>
<div class="lm-body">
 <div class="lm-left">{_svg(d)}</div>
 <div class="lm-right"><div class="lm-crl">按行業聚集（綠 = 可入場）</div>{_clusters(d)}</div>
</div>
</div>"""
