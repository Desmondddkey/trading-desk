# -*- coding: utf-8 -*-
"""stock_bars.py — 為 Stock View 頁準備逐股 K 線＋指標＋Base 偵測

輸出 data/stock_bars.json：
  {as_of, tickers:{SYM:{d:[...], o,h,l,c, e10,e20,e50, rs, base:[{i0,i1,depth,weeks}],
                        sig:{ma_align,power,new_high_1w,rs_up,high_12w,tight}}}}
Base 偵測（DeepVue 式「Base N：depth% · weeks」）：
  由最近向前找「連續 ≥15 個交易日、最高最低幅度 ≤ depth_max」的區間；
  區間之後 5 日內創新高 → 記錄為一個 base。depth 上限預設 25%。
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "rs_alpha.json")
SCREENER = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "stock_bars.json")
BARS = 130
MAX_T = 70


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def find_bases(c, h, depth_max=25.0, min_days=15):
    """由左至右掃：連續窗口內 (max-min)/min ≤ depth_max，之後 10 日內破頂 = base。"""
    out = []
    n = len(c)
    i = 0
    while i < n - min_days:
        j = i + min_days - 1
        win_hi = max(h[i:j + 1])
        win_lo = min(c[i:j + 1])
        while j + 1 < n and (max(win_hi, h[j + 1]) - min(win_lo, c[j + 1])) / max(min(win_lo, c[j + 1]), 1e-9) * 100 <= depth_max:
            j += 1
            win_hi = max(win_hi, h[j])
            win_lo = min(win_lo, c[j])
        depth = (win_hi - win_lo) / max(win_lo, 1e-9) * 100
        broke = any(c[k] > win_hi for k in range(j + 1, min(j + 11, n)))
        if j - i + 1 >= min_days and depth <= depth_max and broke:
            out.append({"i0": i, "i1": j, "depth": round(depth, 1),
                        "weeks": round((j - i + 1) / 5, 1)})
            i = j + 1
        else:
            i += 1
    return out[-4:]


def main():
    try:
        ra = json.load(io.open(SRC, encoding="utf-8"))
        tks = [r["t"] for r in (ra.get("rows") or [])][:MAX_T]
    except Exception:                                          # noqa: BLE001
        tks = []
    try:
        sc = json.load(io.open(SCREENER, encoding="utf-8"))
        for r in (sc.get("rows") or []):
            if (r.get("rs") or 0) >= 90 and r["t"] not in tks:
                tks.append(r["t"])
            if len(tks) >= MAX_T + 20:
                break
        as_of = sc.get("as_of")
    except Exception:                                          # noqa: BLE001
        as_of = None
    tks = list(dict.fromkeys(tks))[:MAX_T + 20]

    px = yf.download(tks + ["SPY"], period="9mo", interval="1d", group_by="ticker",
                     auto_adjust=True, progress=False, threads=True)
    spy = (px["SPY"] if isinstance(px.columns, pd.MultiIndex) else px)["Close"].dropna()

    out = {}
    for t in tks:
        try:
            f = (px[t] if isinstance(px.columns, pd.MultiIndex) else px).dropna(subset=["Close"])
            f = f.tail(BARS)
            if len(f) < 60:
                continue
            c, h, l = f["Close"], f["High"], f["Low"]
            idx = c.index.intersection(spy.index)
            rs = (c.reindex(idx) / spy.reindex(idx)).round(4)
            e10, e20, e21, e50 = ema(c, 10), ema(c, 20), ema(c, 21), ema(c, 50)
            hi12 = c.tail(60).max()
            hi1w = h.tail(5).max()
            rsm = rs.rolling(20).mean()
            out[t] = {
                "d": [str(x)[:10] for x in f.index],
                "o": [round(float(x), 2) for x in f["Open"]],
                "h": [round(float(x), 2) for x in h],
                "l": [round(float(x), 2) for x in l],
                "c": [round(float(x), 2) for x in c],
                "e10": [round(float(x), 2) for x in e10],
                "e20": [round(float(x), 2) for x in e20],
                "e21": [round(float(x), 2) for x in e21],
                "e50": [round(float(x), 2) for x in e50],
                "rs": [round(float(x), 4) for x in rs],
                "base": find_bases([float(x) for x in c], [float(x) for x in h]),
                "sig": {
                    "ma_align": bool(float(c.iloc[-1]) > e10.iloc[-1] > e20.iloc[-1] > e50.iloc[-1]),
                    "power": bool(e10.iloc[-1] > e20.iloc[-1] > e50.iloc[-1]),
                    "new_high_1w": bool(float(h.iloc[-1]) >= hi1w - 1e-9),
                    "rs_up": bool(rs.iloc[-1] > rsm.iloc[-1]) if rsm.notna().iloc[-1] else False,
                    "high_12w": bool(float(c.iloc[-1]) >= hi12 * 0.98),
                    "above_ma": bool(float(c.iloc[-1]) > e50.iloc[-1]),
                },
                "px": round(float(c.iloc[-1]), 2),
                "chg": round(float(c.iloc[-1] / c.iloc[-2] - 1) * 100, 2),
            }
        except Exception:                                      # noqa: BLE001
            continue

    json.dump({"generated": datetime.now().isoformat(timespec="seconds"), "as_of": as_of,
               "tickers": out}, io.open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"✓ stock_bars：{len(out)} 隻 → {OUT} ({os.path.getsize(OUT)//1024} KB)")


if __name__ == "__main__":
    main()
