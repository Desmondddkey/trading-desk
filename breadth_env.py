"""Environment · 市場內部廣度（重建 NEL #environment 量度；自建、同一池可比自己歷史）。

量度（同 NEL 對齊，數值係本地 527 隻流動池，唔係全美股）：
  Daily ±4%          今日升/跌 ≥4% 家數
  Quarter ±25%       63 個交易日累計 ≥+25% / ≤−25%
  34 sessions ±13%   34 個交易日累計 ≥+13% / ≤−13%
  Month ±25%         21 日累計 ≥+25% / ≤−25%
  Month ±50%         21 日累計 ≥+50% / ≤−50%
  ratio5 / ratio10   5／10 日 up4 總和 ÷ down4 總和（>1 = 買方佔優）
  above40            收市 > 40 日 SMA 嘅比例 %
輸出 data/breadth_env.json
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime, timezone

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener_ohlc.pkl")
OUT = os.path.join(HERE, "data", "breadth_env.json")
LOOKBACK = 160


def build():
    data = pd.read_pickle(SRC)
    cols = {}
    for t, df in data.items():
        if t.startswith("_") or df is None or len(df) < 60:
            continue
        c = df["Close"].dropna()
        if len(c) >= 60:
            cols[t] = c
    if not cols:
        raise SystemExit("DATA_UNAVAILABLE — 冇價格")
    px = pd.DataFrame(cols).sort_index()
    close = px.tail(LOOKBACK + 70)

    d1 = close.pct_change(1)
    up4 = (d1 >= 0.04).sum(axis=1)
    dn4 = (d1 <= -0.04).sum(axis=1)

    def band(n, thr):
        r = close.pct_change(n)
        return (r >= thr).sum(axis=1), (r <= -thr).sum(axis=1)

    q_up, q_dn = band(63, 0.25)
    s34_up, s34_dn = band(34, 0.13)
    m_up, m_dn = band(21, 0.25)
    m50_up, m50_dn = band(21, 0.50)

    sma40 = close.rolling(40, min_periods=20).mean()
    above40 = (close > sma40).mean(axis=1) * 100

    idx = close.index
    df = pd.DataFrame({
        "up4": up4, "dn4": dn4, "q_up": q_up, "q_dn": q_dn,
        "s34_up": s34_up, "s34_dn": s34_dn, "m_up": m_up, "m_dn": m_dn,
        "m50_up": m50_up, "m50_dn": m50_dn, "above40": above40,
    }).dropna(subset=["up4"])
    df["ratio5"] = df["up4"].rolling(5).sum() / df["dn4"].rolling(5).sum().replace(0, pd.NA)
    df["ratio10"] = df["up4"].rolling(10).sum() / df["dn4"].rolling(10).sum().replace(0, pd.NA)
    df = df.dropna(subset=["above40"])

    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else last

    def g(k):
        v = last.get(k)
        return None if pd.isna(v) else (int(v) if float(v).is_integer() else round(float(v), 2))

    net = int(last["up4"] - last["dn4"])
    prev_net = int(prev["up4"] - prev["dn4"]) if len(df) > 1 else None

    tail = df.tail(120)
    out = {
        "as_of": str(idx[-1])[:10],
        "pool": len(cols),
        "latest": {
            "up4": g("up4"), "dn4": g("dn4"), "net": net,
            "q_up": g("q_up"), "q_dn": g("q_dn"),
            "s34_up": g("s34_up"), "s34_dn": g("s34_dn"),
            "m_up": g("m_up"), "m_dn": g("m_dn"),
            "m50_up": g("m50_up"), "m50_dn": g("m50_dn"),
            "ratio5": g("ratio5"), "ratio10": g("ratio10"),
            "above40": g("above40"),
            "above40_prev": (None if pd.isna(prev["above40"]) else round(float(prev["above40"]), 1)),
            "net_change": (None if prev_net is None else net - prev_net),
        },
        "series": {
            "dates": [str(x)[:10] for x in tail.index],
            "above40": [round(float(x), 1) for x in tail["above40"]],
            "up4": [int(x) for x in tail["up4"]],
            "dn4": [int(x) for x in tail["dn4"]],
        },
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    L = out["latest"]
    print(f"✓ breadth_env {out['as_of']}｜池 {out['pool']}｜up4 {L['up4']} dn4 {L['dn4']} net {L['net']}"
          f"｜r5 {L['ratio5']} r10 {L['ratio10']}｜above40 {L['above40']}%")


if __name__ == "__main__":
    build()
