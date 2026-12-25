# -*- coding: utf-8 -*-
"""wl_panel.py — Today's Watchlist（DeepVue 式分組清單），放入 FOCUS 頁

原則：只列我哋真係計得準嘅清單；每組名 = 佢實際嘅定義，唔會借用別人的名字。
每隻股後面嘅數字 = RS（0–99，同 Scan 同一把尺）；每組按 RS 由高至低。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener.json")

C_UP, C_DN = "#3b82f6", "#ec4899"

CSS = """
.wl-wrap{font-size:12px}
.wl-head{display:flex;align-items:baseline;gap:10px;margin:0 0 8px}
.wl-head h3{margin:0;font-size:15px;font-weight:800}
.wl-sub{font-size:11px;opacity:.55}
.wl-chips{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 12px}
.wl-chip{display:inline-block;border:1px solid rgba(148,163,184,.28);border-radius:5px;
  padding:2px 7px;font-size:11.5px;color:inherit;text-decoration:none}
.wl-chip:hover{border-color:#3b82f6;color:#3b82f6}
.wl-copy{margin-left:6px;border:1px solid #3b82f6;color:#3b82f6;background:transparent;
  border-radius:5px;padding:2px 9px;font-size:11.5px;cursor:pointer}
.wl-copy:hover{background:rgba(59,130,246,.14)}
.wl-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}
.wl-box{border:1px solid rgba(148,163,184,.22);border-radius:9px;padding:9px 10px}
.wl-bh{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px}
.wl-bt{font-weight:800;font-size:12px}
.wl-bc{font-size:11px;opacity:.55}
.wl-tk{display:grid;grid-template-columns:repeat(auto-fill,minmax(74px,1fr));gap:4px 8px}
.wl-t{display:flex;justify-content:space-between;gap:4px;font-variant-numeric:tabular-nums}
.wl-t a{color:inherit;text-decoration:none;font-weight:600}
.wl-t b{opacity:.75;font-weight:600}
.wl-note{font-size:11px;opacity:.55;margin-top:10px;line-height:1.6}
@media(max-width:700px){.wl-grid{grid-template-columns:1fr}}
html[data-theme="dark"] .wl-wrap a{color:#f1f5f9}
html[data-theme="light"] .wl-wrap a{color:#0f172a}
html[data-theme="dark"] .wl-wrap .wl-t b{color:#cbd5e1;opacity:1}

"""


def _lists(rows):
    def f(r, k, d=None):
        v = r.get(k)
        return v if isinstance(v, (int, float)) else d

    out = []
    def add(name, sel):
        ms = [r for r in rows if sel(r) and f(r, "rs") is not None]
        if ms:
            ms.sort(key=lambda r: -r["rs"])
            out.append((name, ms))

    add("Pocket Pivot", lambda r: bool(r.get("pocket")))
    add("PP 2+ 次（5 日）", lambda r: (f(r, "pocket_days", 0) or 0) >= 2)
    add("RS ≥ 97", lambda r: (f(r, "rs", 0) or 0) >= 97)
    add("1W ≥ +20%", lambda r: (f((r.get("perf") or {}), "1w", -999) or -999) >= 20)
    add("單日 ≥ +4%", lambda r: (f(r, "chg1d", -999) or -999) >= 4)
    add("Tight（TIGHT ≥ 70）", lambda r: (f(r, "tight", 0) or 0) >= 70)
    add("RS 線新高", lambda r: bool(r.get("rsline_newhi")))
    add("貼 pivot（≤3%）", lambda r: (f(r, "dist_pivot") is not None
                                  and -3 <= (f(r, "dist_pivot") or 0) <= 3))
    return out


def build():
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return "<div class='wl-note'>DATA_UNAVAILABLE — 未取得 screener.json</div>"
    rows = [r for r in d.get("rows") or [] if r.get("t")]
    lists = _lists(rows)
    if not lists:
        return "<div class='wl-note'>DATA_UNAVAILABLE — 清單為空</div>"

    from collections import Counter
    cnt = Counter()
    for _, ms in lists:
        for r in ms:
            cnt[r["t"]] += 1
    multi = [t for t, c in cnt.most_common() if c >= 3]

    p = [f"<style>{CSS}</style><div class='wl-wrap'>"]
    p.append(f"<div class='wl-head'><h3>Today's Watchlist</h3>"
             f"<span class='wl-sub'>{d.get('as_of')}｜{len(lists)} 個清單"
             f"｜池 {len(rows)} 隻</span></div>")
    if multi:
        _tv = ",".join(multi[:14])
        p.append("<div class='wl-chips'>" +
                 "".join(f"<a class='wl-chip' href=\"https://www.tradingview.com/chart/?symbol={t}\" "
                         f"target='_blank' rel='noopener' style='color:inherit;text-decoration:none'>{t}</a>"
                         for t in multi[:14]) +
                 f"<button class='wl-copy' data-tv=\"{_tv}\">Copy</button>"
                 "</div>")
        p.append(f"<div class='wl-sub' style='margin:-6px 0 10px'>"
                 f"出現喺 3 個以上清單：{len(multi)} 隻</div>")

    p.append("<div class='wl-grid'>")
    for name, ms in lists:
        p.append(f"<div class='wl-box'><div class='wl-bh'><span class='wl-bt'>{name}</span>"
                 f"<span class='wl-bc'>{len(ms)} 隻</span></div><div class='wl-tk'>")
        for r in ms[:40]:
            p.append(f"<div class='wl-t'><a href=\"https://www.tradingview.com/chart/?symbol={r['t']}\" "
                     f"target='_blank' rel='noopener'>{r['t']}</a><b>{r['rs']}</b></div>")
        if len(ms) > 40:
            p.append(f"<div class='wl-t' style='opacity:.55'>…另 {len(ms)-40} 隻</div>")
        p.append("</div></div>")
    p.append("</div>")

    p.append("<p class='wl-note'>"
             "每隻股後面嘅數字 = <b>RS（0–99）</b>，同 Scan 同一把尺；每組按 RS 由高至低。"
             "清單定義：Pocket Pivot = 當日陽燭且量高於前一日；PP 2+ 次 = 5 日內出現 ≥2 次；"
             "Tight = 100×(1−箱體ATR/6) ≥70；RS 線新高 = 股價÷SPY 距自身 52 週高 ≤0.5%"
             "（價格可以未創新高）；貼 pivot = 距離掃描 pivot ≤3%。"
             "所有清單由 screener.json 每次 build 重算，跟盤前／盤後更新。"
             "</p>"
             "<script>(function(){"
             "document.querySelectorAll('.wl-copy').forEach(function(b){"
             "b.addEventListener('click',function(){"
             "var t=b.dataset.tv||'';"
             "navigator.clipboard.writeText(t).then(function(){"
             "b.textContent='已複製';setTimeout(function(){b.textContent='Copy';},1500);"
             "}).catch(function(){"
             "var ta=document.createElement('textarea');ta.value=t;document.body.appendChild(ta);"
             "ta.select();try{document.execCommand('copy');b.textContent='已複製';}catch(e){}"
             "ta.remove();setTimeout(function(){b.textContent='Copy';},1500);});"
             "});});})();</script></div>")
    return "".join(p)
