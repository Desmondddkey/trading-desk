# -*- coding: utf-8 -*-
"""market_conditions.py — Market Conditions 面板的唯一生產者（TraderLion 式）

只計我哋真係拿到嘅數；拿唔到嘅一律寫「未提供」，唔會填 0 或估。
輸出 data/market_conditions.json：
  breadth  : S&P500 之上 SMA20/50/200（來自 layer3b 的 market_insight_*.json）
  perf     : SPY YTD/1W/1M/1Y、距 52 週高、VIX
  dist     : SPY 25 個交易日內 distribution days（跌 ≥0.2% 且成交量高於前日）
  quotes   : RSP/QQQ/IWM/DIA/BTC-USD/VIX 一日變動、量比、21EMA 上下
  inds     : ETF 池內 1D / 1W 最強最弱各 3（etf_rs.json）
  movers   : 升幅前 3（movers.json）
"""
from __future__ import annotations

import glob
import io
import json
import os
from datetime import datetime

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "market_conditions.json")
TO = r"C:\Users\rain0\trading-os\output"
QUOTES = ["RSP", "QQQ", "IWM", "DIA", "BTC-USD", "^VIX"]


def _last_insight():
    fs = sorted(glob.glob(os.path.join(TO, "market_insight_*.json")))
    if not fs:
        return {}
    try:
        return json.load(io.open(fs[-1], encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return {}


def _perf(closes):
    c = closes.dropna()
    if len(c) < 260:
        return {}
    last = float(c.iloc[-1])
    def ret(n):
        return round((last / float(c.iloc[-1 - n]) - 1) * 100, 2) if len(c) > n else None
    ytd0 = c[c.index.year == c.index[-1].year]
    ytd = round((last / float(ytd0.iloc[0]) - 1) * 100, 2) if len(ytd0) else None
    hi52 = float(c.tail(252).max())
    return {"ytd": ytd, "w1": ret(5), "m1": ret(21), "y1": ret(252),
            "off52": round((last / hi52 - 1) * 100, 2)}


def _dist_days(df, look=25, thr=-0.2):
    d = df.dropna(subset=["Close", "Volume"]).copy()
    d["chg"] = d["Close"].pct_change() * 100
    flags = ((d["chg"] <= thr) & (d["Volume"] > d["Volume"].shift(1)))
    seq = flags.tail(look)
    return int(seq.sum()), [str(x)[:10] for x in seq[seq].index][-5:]


def main():
    ins = _last_insight()
    br = ins.get("breadth") or {}

    spy = yf.download("SPY", period="2y", interval="1d", auto_adjust=True, progress=False)
    if isinstance(spy.columns, pd.MultiIndex):
        spy.columns = spy.columns.get_level_values(0)

    q = yf.download(QUOTES, period="1y", interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=True)
    quotes = []
    for t in QUOTES:
        try:
            f = (q[t] if isinstance(q.columns, pd.MultiIndex) else q).dropna()
            if len(f) < 30:
                continue
            c = f["Close"]
            chg = float((c.iloc[-1] / c.iloc[-2] - 1) * 100)
            ema21 = float(c.ewm(span=21, adjust=False).mean().iloc[-1])
            v = f["Volume"].tail(50)
            vr = float(v.iloc[-1] / v.mean()) if v.mean() else None
            quotes.append({"t": t.replace("^", ""), "px": round(float(c.iloc[-1]), 2),
                           "chg": round(chg, 2),
                           "above21": bool(float(c.iloc[-1]) > ema21),
                           "vol_ratio": round(vr * 100 - 100, 1) if vr else None})
        except Exception:                                      # noqa: BLE001
            continue

    n_dist, dist_days = _dist_days(spy)

    etf = {}
    try:
        etf = json.load(io.open(os.path.join(HERE, "data", "etf_rs.json"), encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        pass
    rows = [r for r in (etf.get("rows") or []) if r.get("1d") is not None]
    by_d = sorted(rows, key=lambda r: -r["1d"])
    by_w = sorted(rows, key=lambda r: -(r.get("1w") or -999))
    inds = {"d_up": by_d[:3], "d_dn": by_d[-3:][::-1],
            "w_up": by_w[:3], "w_dn": by_w[-3:][::-1]}

    mv = {}
    try:
        mv = json.load(io.open(os.path.join(HERE, "data", "movers.json"), encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        pass

    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "as_of": ins.get("date"),
        "breadth": {"above20": br.get("above20"), "above50": br.get("above50"),
                    "above200": br.get("above200"), "n": br.get("n"),
                    "above20_prev": br.get("above20_prev"),
                    "above50_prev": br.get("above50_prev"),
                    "above200_prev": br.get("above200_prev")},
        "perf": _perf(spy["Close"]),
        "vix": next((x["px"] for x in quotes if x["t"] == "VIX"), None),
        "dist": {"n25": n_dist, "days": dist_days,
                 "state": "Correction" if n_dist >= 5 else "Normal",
                 "rule": "SPY 跌 ≥0.2% 且成交量大於前一日；25 個交易日內 ≥5 次 = Correction"},
        "quotes": quotes,
        "inds": inds,
        "movers": (mv.get("rows") or [])[:3],
        "na": "SMA10／20>50／50>200／公債殖利率／S5FI／S5TH 需要成份股全量或額外數據源，"
              "未提供就唔會出現（唔會填 0）。",
    }
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ market conditions: 廣度 {payload['breadth']}｜distribution {n_dist}"
          f"｜quotes {len(quotes)}｜ETF {len(rows)}")


if __name__ == "__main__":
    main()
