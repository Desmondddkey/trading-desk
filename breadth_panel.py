# -*- coding: utf-8 -*-
"""breadth_panel.py — 「Market Breadth」區塊（今日 › 大市 最頂）。

讀 data/breadth_now.json（breadth_now.py 產生）＋ data/stage_theme.json（階段分佈）。
只呈現，唔計數 —— 數字只有一個來源。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "breadth_now.json")

UP = "#3b82f6"
DN = "#ec4899"
C_S1, C_S2, C_S3, C_S4 = "#6b7280", "#3b82f6", "#c8a63a", "#ec4899"

CSS = """
.bn-row{margin:0 0 13px}
.bn-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;
  font-size:13px;font-weight:700;margin:0 0 5px}
.bn-p{font-weight:800;font-variant-numeric:tabular-nums;font-size:13px}
.bn-bar{height:8px;border-radius:4px;background:rgba(148,163,184,.18);overflow:hidden}
.bn-fill{height:100%;border-radius:4px}
.bn-n{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;opacity:.68;
  margin-top:4px;font-variant-numeric:tabular-nums}
.bn-stk{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:2px 0 8px}
.bn-stk span{display:block;height:100%}
.bn-leg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11.5px;opacity:.78;
  font-variant-numeric:tabular-nums}
.bn-leg i{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px}
.bn-sub{font-size:11.5px;opacity:.62;margin:12px 0 6px;font-weight:800;letter-spacing:.04em}
"""


def _j(p):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def block_html() -> str:
    d = _j(SRC)
    if d.get("status") != "OK" or not d.get("items"):
        return ('<div class="nxt-block"><h3>Market Breadth</h3>'
                '<p class="nxt-note" style="margin:0">— 未取得數據（唔會當 0）。</p></div>')

    rows = []
    MOVED = {"open", "vol", "mv4"}   # 已由 Momentum Breadth 區塊顯示
    for it in d["items"]:
        if it.get("key") in MOVED:
            continue
        pct = it.get("pct")
        if pct is None:
            rows.append(f'<div class="bn-row"><div class="bn-h"><span>{it["label"]}</span>'
                        f'<span class="bn-p" style="opacity:.4">—</span></div>'
                        f'<div class="bn-n"><span>{it.get("up_lbl","")} {it["up"]}</span>'
                        f'<span>{it.get("dn_lbl","")} {it["down"]}</span></div></div>')
            continue
        col = UP if pct >= 50 else DN
        rows.append(
            f'<div class="bn-row"><div class="bn-h"><span>{it["label"]}</span>'
            f'<span class="bn-p" style="color:{col}">{pct:.0f}%</span></div>'
            f'<div class="bn-bar"><div class="bn-fill" style="width:{pct:.0f}%;'
            f'background:{col}"></div></div>'
            f'<div class="bn-n"><span>{it.get("up_lbl","")} {it["up"]}</span>'
            f'<span>{it.get("dn_lbl","")} {it["down"]}</span></div></div>')

    stage = d.get("stage") or {}
    sblock = ""
    if stage.get("counts"):
        c, p = stage["counts"], stage["pct"]
        order = [("S1", C_S1), ("S2", C_S2), ("S3", C_S3), ("S4", C_S4)]
        bar = "".join(f'<span style="width:{p.get(k,0)}%;background:{col}"></span>'
                      for k, col in order)
        leg = "".join(f'<span><i style="background:{col}"></i>{k} {c.get(k,0)}·'
                      f'{p.get(k,0):.0f}%</span>' for k, col in order)
        sblock = (f'<div class="bn-sub">STAGE ANALYSIS</div>'
                  f'<div class="bn-stk">{bar}</div>'
                  f'<div class="bn-leg">{leg}</div>')

    defn = d.get("def") or {}
    return ('<div class="nxt-block"><h3>Market Breadth</h3>'
            f'{"".join(rows)}{sblock}'
            f'<p class="nxt-note">{d.get("as_of","—")}｜池 {d.get("universe","—")} 隻流動股'
            f'｜比率 = 升 ÷（升＋跌）。新高低用最近 {defn.get("lookback",252)} 日、'
            f'最少 {defn.get("min_bars",120)} 日數據；放量 = 成交量 ≥ '
            f'{defn.get("vol_mult",1.2)} 倍 50 日均量；大變動 = ±{defn.get("big_move",4)}%。'
            f'<br>階段分佈同「主題」頁同一個計算（唔另計一套）。</p></div>')


if __name__ == "__main__":
    print(block_html()[:300])
