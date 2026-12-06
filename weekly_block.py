# -*- coding: utf-8 -*-
"""weekly_block.py — Jeff Sun 每週最強 19 隻（按行業分組）卡片

Desmond 2026-12-06：「呢張卡移去 focus 頁」

一個生產者，兩個消費者也只可以經呢個 module 拎 HTML：
  · nel_home（FOCUS 頁）→ 顯示
  · screener_page        → 只保留 preset 按鈕（唔再喺頁面顯示卡）
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "weekly_scan.json")

CSS = """
.ws-card{border:1px solid rgba(148,163,184,.25);border-radius:10px;
 padding:10px 12px;margin:10px 0 0}
.ws-h{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;margin-bottom:6px}
.ws-h b{font-size:13px}
.ws-h span{opacity:.6;font-size:11px}
.ws-h i{opacity:.45;font-size:10.5px;font-style:normal;margin-left:auto}
.ws-row{display:flex;gap:10px;padding:3px 0;align-items:baseline;flex-wrap:wrap}
.ws-ind{min-width:150px;opacity:.7;font-size:12px}
.ws-chips{display:flex;gap:12px;flex-wrap:wrap}
.ws-c{text-decoration:none;color:inherit;font-weight:700;font-size:12.5px}
.ws-c i{font-style:normal;opacity:.55;font-size:10.5px;margin-left:2px}
/* 手機：行業名自己一行，股票落下一行（唔准行業名同第一隻股黐埋） */
@media(max-width:700px){
  .ws-row{display:block;padding:5px 0}
  .ws-ind{display:block;min-width:0;margin-bottom:3px}
  .ws-chips{gap:10px 14px}
}
"""


def block() -> str:
    """回傳完整卡片 HTML（含 <style>）；冇數據就回空字串（唔會出半張卡）。"""
    try:
        d = json.load(io.open(SRC, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    rows = d.get("rows") or []
    if d.get("status") != "OK" or not rows:
        return ""
    by: dict[str, list] = {}
    for r in rows:
        by.setdefault(r.get("industry") or "—", []).append(r)
    parts = [f"<style>{CSS}</style>",
             '<div class="ws-card"><div class="ws-h">'
             f'<b>Weekly Scan</b><span>{d.get("rule") or ""}</span>'
             f'<i>{d.get("n", len(rows))} 隻｜{len(by)} 個行業｜'
             f'{str(d.get("generated") or "")[:16]}</i></div>']
    for ind, arr in by.items():
        chips = "".join(
            f'<a class="ws-c" href="https://www.tradingview.com/chart/?symbol={r["t"]}"'
            f' target="_blank" rel="noopener">{r["t"]}'
            f'<i>{r["w1"]:+.0f}%</i></a>' for r in arr)
        parts.append(f'<div class="ws-row"><span class="ws-ind">{ind}</span>'
                     f'<span class="ws-chips">{chips}</span></div>')
    parts.append("</div>")
    return "".join(parts)
