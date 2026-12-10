"""主題 › 位置圖 v2：照 DeepVue「Where each leader sits」版面重做。

軸（跟圖上字面）：
  X = 價格相對「週線 21 日 band」的位置（ATR 單位，週線取樣）
  Y = 週線延伸（價格相對週線 10EMA，ATR 單位）
分區：可入場 X∈[0,1.5] ∧ Y∈[0,4]；離線 X<0；過熱 Y>4。
自建定義（DeepVue 原指標未公開），頁面會標明。
"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "leaders_map.json")

COL = {"action": "#22c55e", "strength": "#38bdf8", "weak": "#ef4444", "notyet": "#64748b"}
NAME = {"action": "ACTIONABLE", "strength": "ON STRENGTH", "weak": "ON WEAKNESS", "notyet": "NOT YET"}
ZMAP = {"action": "action", "strength": "strength", "weak": "weak", "hot": "notyet"}

W, H = 660, 380
ML, MR, MT, MB = 46, 10, 26, 40
X0, X1 = -2.0, 3.8
Y0, Y1 = -2.0, 4.0


def _z(q):
    return ZMAP.get(q["z"], "notyet")


def _sx(x):
    return ML + (max(X0, min(X1, x)) - X0) / (X1 - X0) * (W - ML - MR)


def _sy(y):
    return H - MB - (max(Y0, min(Y1, y)) - Y0) / (Y1 - Y0) * (H - MT - MB)


def _svg(d):
    p = [f'<svg viewBox="0 0 {W} {H}" class="lm-svg" preserveAspectRatio="xMidYMid meet">']
    p.append('<rect class="bg" x="0" y="0" width="%d" height="%d" fill="#0a0e14"/>' % (W, H))
    for g in range(int(Y0), int(Y1) + 1):
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#1c2430" stroke-width=".7"/>'
                 % (ML, _sy(g), W - MR, _sy(g)))
        p.append('<text x="%d" y="%.1f" fill="#54637a" font-size="7" text-anchor="end">%+d</text>'
                 % (ML - 6, _sy(g) + 3, g))
    for g in range(int(X0), int(X1) + 1):
        p.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#1c2430" stroke-width=".7"/>'
                 % (_sx(g), MT, _sx(g), H - MB))
        p.append('<text x="%.1f" y="%d" fill="#54637a" font-size="7" text-anchor="middle">%+d</text>'
                 % (_sx(g), H - MB + 13, g))
    bx, by = _sx(0), _sy(4)
    p.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#22c55e" fill-opacity=".045" '
             'stroke="#22c55e" stroke-opacity=".38" stroke-dasharray="5 4"/>'
             % (bx, by, _sx(1.5) - bx, _sy(0) - by))
    p.append('<text x="%.1f" y="%.1f" fill="#22c55e" font-size="7" text-anchor="middle" opacity=".75">'
             'THE 21-DAY BAND</text>' % (bx + (_sx(1.5) - bx) / 2, by - 4))
    p.append('<text x="%.1f" y="%d" fill="#54637a" font-size="6.6" text-anchor="middle">UNDER THE 21-DAY BAND</text>'
             % ((ML + bx) / 2, MT - 9))
    p.append('<text x="%.1f" y="%d" fill="#54637a" font-size="6.6" text-anchor="middle">IN THE 21-DAY BAND</text>'
             % (bx + (_sx(1.5) - bx) / 2, MT - 9))
    p.append('<text x="%.1f" y="%d" fill="#54637a" font-size="6.6" text-anchor="middle">ABOVE THE 21-DAY BAND</text>'
             % ((_sx(1.5) + W - MR) / 2, MT - 9))
    p.append('<text x="11" y="%d" fill="#54637a" font-size="6.6" transform="rotate(-90 11 %d)">'
             'WEEKLY EXTENSION (+0 – +4 ATR)</text>' % (H // 2, H // 2))
    p.append('<text x="%d" y="%d" fill="#54637a" font-size="6.8" text-anchor="end">'
             '← 21 日線下　距 21 日線（ATR）　線上 →</text>' % (W - MR, H - 5))

    placed = []
    for q in sorted(d["pts"], key=lambda r: (_sx(r["x"]), _sy(r["y"]))):
        cx, cy = _sx(q["x"]), _sy(q["y"])
        z = _z(q)
        p.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="%s" data-z="%s"/>'
                 '<title>%s · X %+.2f · Y %+.2f · RS %s · 距52高 %s%%</title>'
                 % (cx, cy, COL[z], z, q["t"], q["x"], q["y"],
                    q["rs"] if q["rs"] is not None else "—",
                    q["d52"] if q["d52"] is not None else "—"))
        if z not in ("action", "weak"):
            continue
        if any(abs(cx - px) < 24 and abs(cy - py) < 7.5 for px, py in placed):
            continue
        placed.append((cx + 3.5, cy - 3))
        p.append('<text x="%.1f" y="%.1f" fill="#93a4ba" font-size="6.2" data-lab="1">%s</text>'
                 % (cx + 3.5, cy - 3, html.escape(q["t"])))
    p.append("</svg>")
    return "".join(p)


def _cluster(d):
    """按主題分組（同 DeepVue「Where they cluster」）：主題名 / set-up 數 / 進度條 / 成員代號＋RS。"""
    groups = {}
    for q in d["pts"]:
        th = q.get("theme") or q.get("sec") or "其他"
        groups.setdefault(th, []).append(q)
    rows = sorted(groups.items(), key=lambda kv: (-sum(1 for q in kv[1] if _z(q) == "action"), -len(kv[1])))
    mx = max([len(v) for _, v in rows] or [1])
    out = []
    for th, qs in rows[:12]:
        n = len(qs)
        a = sum(1 for q in qs if _z(q) == "action")
        qs_sorted = sorted(qs, key=lambda q: -(q["rs"] or 0))
        chips = "".join(
            f'<a class="lm-tk" href="https://www.tradingview.com/chart/?symbol={q["t"]}" target="_blank"'
            f' rel="noopener" style="color:{COL[_z(q)]};opacity:{1 if _z(q)=="action" else .62}">'
            f'{html.escape(q["t"])} <i>{int(q["rs"]) if q["rs"] is not None else "—"}</i></a>'
            for q in qs_sorted[:14])
        out.append(
            f'<div class="lm-th"><div class="lm-tt"><span>{html.escape(th)}</span><b>{a}/{n}</b></div>'
            f'<div class="lm-tb"><i style="width:{a/mx*100:.1f}%"></i><u style="width:{(n-a)/mx*100:.1f}%"></u></div>'
            f'<div class="lm-tks">{chips}</div></div>')
    return "".join(out)


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="lm-note">位置圖未載入：{type(e).__name__}</p>'
    cnt = {"action": 0, "strength": 0, "weak": 0, "notyet": 0}
    for q in d["pts"]:
        cnt[_z(q)] += 1
    chips = "".join(
        f'<button class="lm-chip" data-z="{k}"><i style="background:{COL[k]}"></i>'
        f'{NAME[k]} <b>{cnt[k]}</b></button>' for k in ("action", "strength", "weak", "notyet"))
    return f"""<style>
.lm2{{margin-top:10px;background:#0a0e14;border:1px solid #1c2430;border-radius:10px;padding:10px;color:#dbe4ef}}
.lm2-h{{display:flex;justify-content:space-between;align-items:baseline}}
.lm2-h b{{font-size:13px;font-weight:700}}
.lm2-h span{{font-size:8.5px;color:#6b7b90;letter-spacing:.06em}}
.lm2-sub{{font-size:9px;color:#6b7b90;margin:2px 0 7px}}
.lm2-chips{{display:flex;gap:5px;flex-wrap:wrap;margin-bottom:8px}}
.lm-chip{{display:inline-flex;align-items:center;gap:4px;background:#101823;border:1px solid #1c2430;
 color:#c3cfdd;font-size:8.5px;padding:3px 7px;border-radius:4px;letter-spacing:.03em;cursor:pointer}}
.lm-chip i{{width:5px;height:5px;border-radius:50%;display:inline-block}}
.lm-chip.on{{border-color:#3b82f6;background:#132033}}
.lm2-body{{display:flex;gap:10px;align-items:flex-start}}
.lm2-left{{flex:1 1 auto;min-width:0}}
.lm2-right{{flex:0 0 214px}}
.lm-svg{{width:100%;height:auto;display:block;border-radius:5px}}
.lm-rt{{font-size:8.5px;color:#8fa1b6;letter-spacing:.05em;margin:0 0 6px}}
.lm-th{{margin:0 0 7px}}
.lm-tt{{display:flex;justify-content:space-between;font-size:8.6px;color:#c3cfdd}}
.lm-tt b{{color:#7c8ba1;font-weight:600;font-variant-numeric:tabular-nums}}
.lm-tb{{display:flex;height:3px;border-radius:2px;overflow:hidden;background:#141c27;margin:2px 0 3px}}
.lm-tb i{{background:#22c55e;display:block}}
.lm-tb u{{background:#22303f;display:block}}
.lm-tks{{display:flex;flex-wrap:wrap;gap:0 6px;font-size:7.2px;letter-spacing:.02em;line-height:1.3}}
.lm-tks .lm-tk i{{font-style:normal;opacity:.7;margin-left:3px;font-size:6.4px}}
.lm-tks .lm-tk{{white-space:nowrap;text-decoration:none}}
.lm-tks a.lm-tk:hover{{text-decoration:underline}}
html[data-theme="light"] .lm-tks .lm-tk{{filter:brightness(.55) saturate(1.15)}}
.lm-cr{{display:block;margin:0 0 5px;font-size:8.5px;line-height:1.25}}
.lm-cn{{color:#b9c6d6;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.lm-cc{{float:right;color:#5b6b80;font-variant-numeric:tabular-nums}}
.lm-cb{{display:flex;height:3.5px;border-radius:2px;overflow:hidden;background:#141c27;margin-top:2px}}
.lm-cb i{{background:#22c55e;display:block}}
.lm-cb b{{background:#22303f;display:block}}
.lm-note{{font-size:10px;opacity:.6}}
html[data-theme="light"] .lm2{{background:#fff;border-color:#e3e8f0;color:#0f172a}}
html[data-theme="light"] .lm2-h span{{color:#94a3b8}}
html[data-theme="light"] .lm2-sub{{color:#64748b}}
html[data-theme="light"] .lm-chip{{background:#f8fafc;border-color:#e3e8f0;color:#334155}}
html[data-theme="light"] .lm-chip.on{{background:#eff6ff;border-color:#3b82f6}}
html[data-theme="light"] .lm-svg .bg{{fill:#fff}}
html[data-theme="light"] .lm-svg line{{stroke:#e8edf4}}
html[data-theme="light"] .lm-svg text{{fill:#64748b}}
html[data-theme="light"] .lm-svg text[data-lab]{{fill:#475569}}
html[data-theme="light"] .lm-rt{{color:#64748b}}
html[data-theme="light"] .lm-cn{{color:#1e293b}}
html[data-theme="light"] .lm-cc{{color:#94a3b8}}
html[data-theme="light"] .lm-cb{{background:#eef2f7}}
html[data-theme="light"] .lm-cb b{{background:#dbe3ee}}
html[data-theme="light"] .lm-tb{{background:#eef2f7}}
html[data-theme="light"] .lm-tb u{{background:#dbe3ee}}
html[data-theme="light"] .lm-tt{{color:#1e293b}}
html[data-theme="light"] .lm-tt b{{color:#64748b}}
@media(max-width:760px){{
 .lm2-body{{display:block}}
 .lm2-right{{margin-top:10px}}
 .lm-chip{{font-size:8px;padding:2px 6px}}
}}
</style>
<div class="lm2">
 <div class="lm2-h"><b>Where each leader sits</b><span>SET UP {cnt['action']}</span></div>
 <div class="lm2-sub">{d['as_of']} · {d['n']} 隻 · 自建定義（DeepVue 原指標未公開）：X = 週線取樣距 21 週線、Y = 距週線 10EMA，全部 ATR 單位</div>
 <div class="lm2-chips">{chips}</div>
 <div class="lm2-body">
  <div class="lm2-left" id="lm2c">{_svg(d)}</div>
  <div class="lm2-right"><div class="lm-rt">Where they cluster<br><span style="font-size:7px;opacity:.6">BY LEADERS IN THEME · SET UP / TOTAL</span></div>{_cluster(d)}</div>
 </div>
</div>
<script>(function(){{
 var box=document.getElementById('lm2c'); if(!box) return;
 document.querySelectorAll('.lm-chip').forEach(function(btn){{
   btn.addEventListener('click',function(){{
     var on=btn.classList.contains('on');
     document.querySelectorAll('.lm-chip').forEach(function(b){{b.classList.remove('on');}});
     if(on){{
       box.querySelectorAll('circle').forEach(function(c){{c.style.opacity=1;}});
       box.querySelectorAll('text[data-lab]').forEach(function(t){{t.style.opacity=1;}});
       return;
     }}
     var z=btn.dataset.z; btn.classList.add('on');
     box.querySelectorAll('circle').forEach(function(c){{
       c.style.opacity=(c.getAttribute('data-z')===z)?1:0.07;
     }});
     box.querySelectorAll('text[data-lab]').forEach(function(t){{t.style.opacity=0.05;}});
   }});
 }});
}})();</script>"""
