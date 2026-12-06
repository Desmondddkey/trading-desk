# -*- coding: utf-8 -*-
"""etf_rs.py — ETF RS 卡（Desmond 2026-12-06）

主題頁「主題表現」上一張卡：Top 10 ETF mover，可揀 Today／1W／1M／3M／YTD。

為咩用固定清單而唔用 TradingView 篩選：
  `type=fund` 會回傳 SPAC 單位（BTSGU、NOVTU…），唔係主題 ETF。
  所以用一份精選清單（指數／行業／熱門主題／商品／債券／地區），
  每隻用 yfinance 日線計回報 —— 可覆核、可自行加減。
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "etf_rs.json")

ETFS = [
    # 指數
    "SPY", "QQQ", "IWM", "DIA",
    # 行業
    "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLRE", "XLU", "XLB", "XLC",
    # 行業／主題
    "SMH", "SOXX", "IGV", "XBI", "IBB", "XME", "XOP", "ITB", "KRE", "KBE",
    "GDX", "GDXJ", "SLV", "GLD", "URA", "TAN", "ICLN", "FAN",
    # 科技／網絡
    "HACK", "BUG", "CIBR", "DRAM", "SKYY", "WCLD", "IGM", "VGT", "AIQ", "ROBO", "BOTZ",
    "ARKK", "ARKG", "ARKW", "ARKQ", "IBUY", "PEJ", "JETS", "XHB",
    # 地區
    "EWY", "EWT", "EWW", "EWJ", "EWG", "EWU", "FXI", "MCHI", "INDA", "EFA", "EEM",
    # 債／商品／其他
    "TLT", "HYG", "LQD", "UUP", "USO", "UNG",
]

PERIODS = {"1d": 1, "1w": 5, "1m": 21, "3m": 63, "ytd": 0}


def _ret(c, n: int):
    if len(c) < 2:
        return None
    if n == 0:                       # YTD
        try:
            y0 = c[c.index.year == c.index[-1].year].iloc[0]
        except IndexError:
            return None
        base = float(y0)
    else:
        if len(c) <= n:
            return None
        base = float(c.iloc[-1 - n])
    if not base:
        return None
    return round((float(c.iloc[-1]) / base - 1) * 100, 2)


def main() -> int:
    import yfinance as yf
    df = yf.download(ETFS, period="2y", interval="1d", auto_adjust=True,
                     progress=False, group_by="ticker", threads=True)
    rows, as_of = [], None
    for t in ETFS:
        try:
            d = df[t] if t in df.columns.get_level_values(0) else None
            if d is None:
                continue
            c = d["Close"].dropna()
            if len(c) < 30:
                continue
            as_of = str(c.index[-1])[:10]
            r = {k: _ret(c, n) for k, n in PERIODS.items()}
            rows.append({"t": t, "px": round(float(c.iloc[-1]), 2), **r})
        except Exception:                                      # noqa: BLE001
            continue
    payload = {"status": "OK" if rows else "EMPTY", "as_of": as_of,
               "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
               "n": len(rows), "rows": rows}
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    print(f"✓ ETF {len(rows)} 隻｜as_of {as_of}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
