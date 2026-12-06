# -*- coding: utf-8 -*-
"""weekly_scan.py — Jeff Sun 每週「最強 19 隻」（Desmond 2026-12-06 選項 3）

Jeff Sun 帖文原文（jfsrev）：
    "This week's 19 strongest moving stocks with over $100M in dollar volume,
     grouped by industry to build your relative strength watchlist."

定義三條（唔再係 TV filter chips 嗰套）：
  ① 成交額（30 日平均：均量 × 收市）≥ $100M
  ② 本週（1W）升幅最大，取前 19 隻
  ③ 按行業分組顯示

★ 全美股（NASDAQ/NYSE/AMEX），唔係我哋自己 540 隻池 —— 呢個就係
  上一次同 Jeff 名單對唔上嘅原因（ACN、ANT 根本唔喺我池）。
舊版（TV 九條 filter chips）留喺 weekly_scan_tvchips.py.bak。
"""
from __future__ import annotations

import io
import json
import os
import sys
from collections import OrderedDict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "weekly_scan.json")

DOLLAR_VOL_MIN = 100e6      # $100M
TOP_N = 19


def log(*a):
    print(*a, flush=True)


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def scan() -> list[dict]:
    from tradingview_screener import Query, col
    cols = ["name", "close", "sector", "industry",
            "average_volume_30d_calc", "Perf.W", "market_cap_basic"]
    q = (Query().set_markets("america").select(*cols)
         .where(col("type") == "stock",
                col("exchange").isin(["NASDAQ", "NYSE", "AMEX"]),
                col("close") > 3)
         .order_by("Perf.W", ascending=False)
         .limit(6000))
    _, df = q.get_scanner_data()
    rows = []
    for _, r in df.iterrows():
        px = _num(r.get("close"))
        av = _num(r.get("average_volume_30d_calc"))
        w1 = _num(r.get("Perf.W"))
        if px is None or av is None or w1 is None or av <= 0:
            continue
        dvol = px * av
        if dvol < DOLLAR_VOL_MIN:
            continue
        rows.append({"t": str(r.get("ticker") or "").split(":")[-1],
                     "close": round(px, 2),
                     "sector": r.get("sector"),
                     "industry": r.get("industry") or "—",
                     "w1": round(w1, 1),
                     "dvol_m": round(dvol / 1e6, 0),
                     "mcap_b": round((_num(r.get("market_cap_basic")) or 0) / 1e9, 1)})
    rows.sort(key=lambda x: -x["w1"])
    return rows[:TOP_N]


def main() -> int:
    rows = scan()
    groups: "OrderedDict[str, list]" = OrderedDict()
    for r in rows:
        groups.setdefault(r["industry"], []).append(r)
    payload = {"status": "OK",
               "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
               "rule": "Jeff Sun：成交額 ≥ $100M（30 日均量 × 價），本週 1W 最強，前 19 隻，按行業分組",
               "dollar_vol_min": DOLLAR_VOL_MIN, "top_n": TOP_N,
               "n": len(rows), "rows": rows,
               "groups": [{"industry": k, "n": len(v),
                           "t": [x["t"] for x in v]} for k, v in groups.items()]}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    log(f"✓ {len(rows)} 隻｜{len(groups)} 個行業")
    return 0


if __name__ == "__main__":
    sys.exit(main())
