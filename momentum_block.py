# -*- coding: utf-8 -*-
"""momentum_block.py — Market Breadth 下面嘅「Momentum Breadth」三行

Desmond 2026-12-06：「MARKET BREADTH 下面加呢個 要做返每日更新」
圖中三行：
    Up from Open vs Down from Open   56.5%
    ▬▬▬▬▬▬▬▬░░░░░░░
    1609 Up from Open          1240 Down from Open

    Up on Volume vs Down on Volume   41.0%
    Up 4% vs Down 4%                 30.1%

資料同 MARKET BREADTH 同一個生產者（data/breadth_now.json 嘅 open／vol／mv4），
所以兩邊數字永遠一致；breadth_panel 亦唔再重複印呢三行（同一個數只出現一次）。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "breadth_now.json")

# key → (左邊標籤, 右邊標籤, 顏色)
ROWS = [
    ("open", "Up from Open", "Down from Open", "#3b82f6"),
    ("vol", "Up on Volume", "Down on Volume", "#ec4899"),
    ("mv4", "Up 4%", "Down 4%", "#ec4899"),
]

CSS = """
.mb-card{border:1px solid rgba(148,163,184,.28);border-radius:10px;padding:10px 12px;margin:0 0 12px}
.mb-h{font-size:13px;font-weight:700;margin-bottom:6px}
.mb-row{padding:7px 0}
.mb-top{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:12.5px}
.mb-pct{font-weight:700;font-variant-numeric:tabular-nums}
.mb-bar{height:8px;border-radius:99px;background:rgba(148,163,184,.28);overflow:hidden;margin:6px 0 4px}
.mb-fill{height:100%;border-radius:99px}
.mb-foot{display:flex;justify-content:space-between;gap:10px;font-size:11.5px;opacity:.62}
"""


def block() -> str:
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    if d.get("status") != "OK" or not d.get("items"):
        return ""
    by = {it["key"]: it for it in d["items"] if it.get("key")}
    rows = []
    for key, up_lbl, dn_lbl, col in ROWS:
        it = by.get(key)
        if not it:
            continue
        pct = max(0.0, min(100.0, float(it.get("pct") or 0)))
        rows.append(
            f'<div class="mb-row">'
            f'<div class="mb-top"><span>{up_lbl} vs {dn_lbl}</span>'
            f'<span class="mb-pct" style="color:{col}">{pct:.1f}%</span></div>'
            f'<div class="mb-bar"><div class="mb-fill" style="width:{pct:.1f}%;'
            f'background:{col}"></div></div>'
            f'<div class="mb-foot"><span>{it.get("up", 0)} {up_lbl}</span>'
            f'<span>{it.get("down", 0)} {dn_lbl}</span></div></div>')
    if not rows:
        return ""
    return (f'<style>{CSS}</style><div class="mb-card">'
            f'<div class="mb-h">Momentum Breadth</div>' + "".join(rows) + "</div>")
