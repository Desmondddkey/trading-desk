"""主題 › 位置圖 v3（DeepVue「Where each leader sits」版面）。

X = (收市 − EMA21) / ATR14；Y = (收市 − 週線 EMA10) / ATR14
分類：Actionable（−0.5 ≤ X ≤ 1.5 ∧ 0 ≤ Y ≤ 4 ∧ RS ≥ 80）／On Strength／On Weakness／Not Yet（含過熱）

v3（2026-12-13 Desmond）：
  1. 預設只亮 Actionable（其餘淡化）
  2. 日期 ‹ › 切換（讀 data/leaders_map_<date>.json 快照）
  3. 分類次序 Actionable → On Strength → Not Yet → On Weakness（最右）
  4. 揀任何分類時，嗰類嘅點會顯示代號
  5. 刪走 band 中間重複嘅「THE 21-DAY BAND」
自建定義，DeepVue 原指標未公開。
"""
from __future__ import annotations

import glob
import html
import io
import json
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "leaders_map.json")
SNAPDIR = os.path.join(HERE, "data")

COL = {"action": "#22c55e", "strength": "#38bdf8", "weak": "#ef4444", "notyet": "#64748b"}
NAME = {"action": "ACTIONABLE", "strength": "ON STRENGTH", "notyet": "OVERHEATED 過熱", "weak": "ON WEAKNESS"}
ORDER = ("action", "strength", "notyet", "weak")       # On Weakness 排最右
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
    # zone 標籤（band 中間唔再重複寫 THE 21-DAY BAND）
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

    _placed = []
    for q in sorted(d["pts"], key=lambda r: (_sx(r["x"]), _sy(r["y"]))):
        cx, cy = _sx(q["x"]), _sy(q["y"])
        z = _z(q)
        p.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="%s" data-z="%s"/>'
                 '<title>%s · X %+.2f · Y %+.2f · RS %s · 距52高 %s%%</title>'
                 % (cx, cy, COL[z], z, q["t"], q["x"], q["y"],
                    q["rs"] if q["rs"] is not None else "—",
                    q["d52"] if q["d52"] is not None else "—"))
        # 每個點都有代號 label（預設只顯示 action，揀分類時切換）；重疊就跳過
        if any(abs(cx - lx) < 26 and abs(cy - ly) < 9 and lz == z for lx, ly, lz in _placed):
            continue
        _placed.append((cx, cy, z))
        p.append('<text x="%.1f" y="%.1f" fill="#a4b4c8" font-size="11" data-lab="%s">%s</text>'
                 % (cx + 3.5, cy - 3, z, html.escape(q["t"])))
    p.append("</svg>")
    return "".join(p)


def _cluster(d):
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


def _snapshots():
    """最近 15 個本地快照（由舊到新）。"""
    out = []
    for f in sorted(glob.glob(os.path.join(SNAPDIR, "leaders_map_2*.json")))[-15:]:
        try:
            d = json.load(io.open(f, encoding="utf-8"))
            if d.get("pts"):
                out.append(d)
        except (OSError, ValueError):
            continue
    return out


def html_block():
    snaps = _snapshots()
    if not snaps:
        try:
            snaps = [json.load(io.open(DATA, encoding="utf-8"))]
        except Exception as e:                                   # noqa: BLE001
            return f'<p class="lm-note">位置圖未載入：{type(e).__name__}</p>'
    cur = snaps[-1]
    cnt = {"action": 0, "strength": 0, "weak": 0, "notyet": 0}
    for q in cur["pts"]:
        cnt[_z(q)] += 1

    chips = "".join(
        f'<button class="lm-chip" data-z="{k}"><i style="background:{COL[k]}"></i>'
        f'{NAME[k]} <b>{cnt[k]}</b></button>' for k in ORDER)

    panes, dates = [], []
    for i, d in enumerate(snaps):
        dates.append(d.get("as_of", "—"))
        panes.append(f'<div class="lm-pane" data-i="{i}" style="display:{"block" if i == len(snaps)-1 else "none"}">'
                     f'<div class="lm2-sub">{d.get("as_of", "—")} · {d.get("n", 0)} 隻 · 自建定義（DeepVue 原指標未公開）'
                     f'：X = 距 21 日 EMA、Y = 距週線 10EMA，全部 ATR 單位</div>'
                     f'<div class="lm2-body"><div class="lm2-left" id="lm2c{i}">{_svg(d)}</div>'
                     f'<div class="lm2-right"><div class="lm-rt">Where they cluster<br>'
                     f'<span style="font-size:7px;opacity:.6">BY LEADERS IN THEME · SET UP / TOTAL</span></div>'
                     f'{_cluster(d)}</div></div></div>')

    lm_json = json.dumps([[{"t": q["t"], "z": _z(q)} for q in d["pts"]] for d in snaps], ensure_ascii=False, separators=(",", ":"))
    return f"""<style>
.lm2{{margin-top:10px;background:#0a0e14;border:1px solid #1c2430;border-radius:10px;padding:10px;color:#dbe4ef}}
.lm2-h{{display:flex;justify-content:space-between;align-items:baseline;gap:8px}}
.lm2-h b{{font-size:13px;font-weight:700}}
.lm2-nav{{display:flex;align-items:center;gap:6px;font-size:10px;color:#8fa1b6}}
.lm2-nav button{{background:#101823;border:1px solid #1c2430;color:#c3cfdd;border-radius:5px;
 padding:2px 7px;font-size:11px;cursor:pointer}}
.lm2-nav button:disabled{{opacity:.3;cursor:default}}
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
.lm-note{{font-size:10px;opacity:.6}}
html[data-theme="light"] .lm2{{background:#fff;border-color:#e3e8f0;color:#0f172a}}
html[data-theme="light"] .lm2-sub,html[data-theme="light"] .lm-rt{{color:#64748b}}
html[data-theme="light"] .lm-chip{{background:#f8fafc;border-color:#e3e8f0;color:#334155}}
html[data-theme="light"] .lm-chip.on{{background:#eff6ff;border-color:#3b82f6}}
html[data-theme="light"] .lm2-nav button{{background:#f8fafc;border-color:#e3e8f0;color:#334155}}
html[data-theme="light"] .lm-svg .bg{{fill:#fff}}
html[data-theme="light"] .lm-svg line{{stroke:#e8edf4}}
html[data-theme="light"] .lm-svg text{{fill:#64748b}}
html[data-theme="light"] .lm-svg text[data-lab]{{fill:#475569}}
html[data-theme="light"] .lm-tt{{color:#1e293b}}
html[data-theme="light"] .lm-tt b{{color:#64748b}}

.lm2-pick{{display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin:0 0 8px;font-size:8.5px;color:#8fa1b6}}
.lm2-pick button{{font-family:inherit;cursor:pointer}}
.lm-pick{{display:inline-flex;align-items:center;gap:3px;background:#101823;border:1px solid #1c2430;
 color:#c3cfdd;font-size:8.5px;padding:2px 6px;border-radius:4px;letter-spacing:.02em}}
.lm-pick.on{{background:rgba(34,197,94,.16);border-color:#22c55e;color:#d7f5e3}}
.lm-wallgo{{background:#132033;border:1px solid #3b82f6;color:#dbe4ef;font-size:9px;padding:2px 8px;border-radius:4px;margin-left:4px}}
.lm-wallgo:disabled{{opacity:.4;cursor:default}}
.lm-wallclr{{background:#101823;border:1px solid #1c2430;color:#8fa1b6;font-size:9px;padding:2px 6px;border-radius:4px}}
.lm-picksel{{font-weight:700;color:#22c55e}}
html[data-theme="light"] .lm-pick{{background:#f8fafc;border-color:#e3e8f0;color:#334155}}
html[data-theme="light"] .lm-pick.on{{background:#dcfce7;border-color:#16a34a;color:#14532d}}
html[data-theme="light"] .lm-wallgo{{background:#eff6ff;color:#1e3a8a}}
@media(max-width:760px){{
 .lm2-body{{display:block}}
 .lm2-right{{margin-top:10px}}
 .lm-chip{{font-size:8px;padding:2px 6px}}
}}
</style>
<div class="lm2">
 <div class="lm2-h"><b>Where each leader sits</b>
   <div class="lm2-nav"><button id="lmPrev" aria-label="前一日">‹</button>
     <span id="lmDate">{dates[-1]}</span>
     <button id="lmNext" aria-label="後一日">›</button></div>
 </div>
 <div class="lm2-chips">{chips}</div>
 <div class="lm2-pick"><span class="lm-pick-t">ACTIONABLE 揀股：</span><span id="lmPickList"></span>
   <button class="lm-wallgo" id="lmWallGo">→ 放入 Stock Wall</button>
   <button class="lm-wallclr" id="lmWallClr">✕ 清空</button>
   <span class="lm-picksel" id="lmPickN"></span></div>
 {"".join(panes)}
</div>
<script>(function(){{
 var n={len(snaps)}, cur=n-1;
 function pane(i){{ return document.querySelector('.lm-pane[data-i="'+i+'"]'); }}
 function applyFilter(i, z){{
   var box=pane(i); if(!box) return;
   box.querySelectorAll('circle').forEach(function(c){{
     c.style.opacity = (c.getAttribute('data-z')===z) ? 1 : 0.07;
   }});
   box.querySelectorAll('text[data-lab]').forEach(function(t){{
     t.style.opacity = (t.getAttribute('data-lab')===z) ? 1 : 0;
   }});
 }}
 function show(i){{
   cur=Math.max(0,Math.min(n-1,i));
   document.querySelectorAll('.lm-pane').forEach(function(p){{
     p.style.display=(+p.dataset.i===cur)?'block':'none';
   }});
   document.getElementById('lmDate').textContent=document.querySelector('.lm-pane[data-i="'+cur+'"] .lm2-sub').textContent.split(' · ')[0];
   document.getElementById('lmPrev').disabled=(cur===0);
   document.getElementById('lmNext').disabled=(cur===n-1);
   var on=document.querySelector('.lm-chip.on');
   applyFilter(cur, on ? on.dataset.z : 'action');
   if(typeof renderPick==='function') renderPick();
 }}
 document.querySelectorAll('.lm-chip').forEach(function(btn){{
   btn.addEventListener('click',function(){{
     document.querySelectorAll('.lm-chip').forEach(function(b){{b.classList.remove('on');}});
     btn.classList.add('on');
     applyFilter(cur, btn.dataset.z);
   }});
 }});
 document.getElementById('lmPrev').addEventListener('click',function(){{show(cur-1);}});
 document.getElementById('lmNext').addEventListener('click',function(){{show(cur+1);}});
 // ── 揀 ACTIONABLE 放入 Stock Wall（localStorage 記住）──
 var LM={lm_json};
 var KEY='td_wall_pick';
 var sel={{}}; try{{ (JSON.parse(localStorage.getItem(KEY)||'[]')||[]).forEach(function(t){{sel[t]=1;}}); }}catch(e){{}}
 function curDate(){{return (document.getElementById('lmDate').textContent||'').trim();}}
 function actList(){{ return (LM[cur]||[]).filter(function(o){{return o.z==='action';}}).map(function(o){{return o.t;}}); }}
 function renderPick(){{
   var box=document.getElementById('lmPickList'); if(!box) return;
   box.innerHTML='';
   actList().forEach(function(t){{
     var b=document.createElement('button'); b.className='lm-pick'+(sel[t]?' on':'');
     b.textContent=t;
     b.onclick=function(){{
       if(sel[t]){{delete sel[t];}} else {{sel[t]=1;}}
       save(); renderPick();
     }};
     box.appendChild(b);
   }});
   var n=Object.keys(sel).length;
   document.getElementById('lmPickN').textContent = n? ('已選 '+n+' 隻') : '';
   var go=document.getElementById('lmWallGo'); if(go) go.disabled = !n;
 }}
 function save(){{ try{{ localStorage.setItem(KEY, JSON.stringify(Object.keys(sel))); }}catch(e){{}} }}
 document.getElementById('lmWallGo').addEventListener('click',function(){{
   var arr=Object.keys(sel); if(!arr.length) return;
   localStorage.setItem('td_wall_pick', JSON.stringify(arr));
   location.href='screenwall.html?t='+encodeURIComponent(arr.join(','))+'&p=My+Picks';
 }});
 document.getElementById('lmWallClr').addEventListener('click',function(){{ sel={{}}; save(); renderPick(); }});
 // 預設：Actionable
 document.querySelector('.lm-chip[data-z="action"]').classList.add('on');
 show(n-1); renderPick();
}})();</script>"""
