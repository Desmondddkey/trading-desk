# -*- coding: utf-8 -*-
"""stages_market.py — Weinstein 階段分布（大市頁 Stages 面板）

判準（寫死，頁面照印）：
  MA150 = 30 週均線；slope = MA150 ÷ 20 日前 MA150 − 1（%）
  價格 > MA150 且 slope > +0.3%  → Stage 2 Advancing
  價格 > MA150 且 slope ≤ +0.3%  → Stage 1 Basing
  價格 ≤ MA150 且 slope ≥ −0.3%  → Stage 3 Topping
  價格 ≤ MA150 且 slope < −0.3%  → Stage 4 Declining

輸出 data/stages_market.json：{as_of, n, last:{adv,base,top,dec}, hist:[{d,adv,base,top,dec}]}
hist 為每週取樣（最後 55 週）。快取 10 小時，避免每次 build 重抓。
"""
from __future__ import annotations

import io
import sys
import json
import os
import time
from datetime import datetime

from collections import Counter

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "stages_market.json")
TTL = 10 * 3600
MAX_T = 420


def main(force=False):
    if not force and os.path.exists(OUT) and time.time() - os.path.getmtime(OUT) < TTL:
        d = json.load(io.open(OUT, encoding="utf-8"))
        print(f"✓ stages（快取）{d.get('n')} 隻｜{d.get('as_of')}")
        return 0

    sc = json.load(io.open(SCR, encoding="utf-8"))
    tks = [r["t"] for r in (sc.get("rows") or []) if r.get("t")][:MAX_T]
    px = yf.download(tks, period="2y", interval="1d", group_by="ticker",
                     auto_adjust=True, progress=False, threads=True)

    per_day = {}
    used = 0
    for t in tks:
        try:
            f = (px[t] if isinstance(px.columns, pd.MultiIndex) else px).dropna(subset=["Close"])
        except Exception:                                      # noqa: BLE001
            continue
        if len(f) < 220:
            continue
        c = f["Close"]
        ma = c.rolling(150).mean()
        slope = (ma / ma.shift(20) - 1) * 100
        ok = ma.notna() & slope.notna()
        px_, ma_, sl_ = c[ok], ma[ok], slope[ok]
        st = pd.Series(index=px_.index, dtype="object")
        st[(px_ > ma_) & (sl_ > 0.3)] = "adv"
        st[(px_ > ma_) & (sl_ <= 0.3)] = "base"
        st[(px_ <= ma_) & (sl_ >= -0.3)] = "top"
        st[(px_ <= ma_) & (sl_ < -0.3)] = "dec"
        used += 1
        for dd, v in st.items():
            if isinstance(v, str):
                per_day.setdefault(dd, Counter())[v] += 1

    rows = []
    for dd in sorted(per_day):
        rows.append((dd, per_day[dd]))
    if not rows:
        print("⚠ 樣本不足")
        return 1

    def pct(c):
        tot = sum(c.values()) or 1
        return {k: round(100 * c.get(k, 0) / tot, 1) for k in ("adv", "base", "top", "dec")}

    last = pct(rows[-1][1])
    hist = [dict(d=str(d)[:10], **pct(c)) for d, c in rows[::5]][-55:]

    json.dump({"generated": datetime.now().isoformat(timespec="seconds"),
               "as_of": str(rows[-1][0])[:10], "n": used,
               "last": last, "hist": hist},
              io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"✓ stages：{used} 隻｜{str(rows[-1][0])[:10]}｜"
          f"Adv {last['adv']}% Base {last['base']}% Top {last['top']}% Dec {last['dec']}%"
          f"｜hist {len(hist)} 點")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("--force" in sys.argv))
