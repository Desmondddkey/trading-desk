"""breadth_env2.py — NEL「Environment」廣度：完整逐日歷史（自建，池 = 本地 549 隻流動股）。

每行（一個交易日）：
  up4/dn4        ±4% 單日
  q_up/q_dn      ±25% / 63 交易日
  s34_up/s34_dn  ±13% / 34 交易日
  m_up/m_dn      ±25% / 21 交易日
  m50_up/m50_dn  ±50% / 21 交易日
  above40        % 股票喺 40 日 SMA 上
  spx / spx_chg  用 ^GSPC 收市
  ratio5/ratio10 5 日 / 10 日 上升÷下跌 平均
輸出 data/breadth_env.json：{"as_of","pool","rows":[...]}
"""
from __future__ import annotations

import io
import json
import os
import pickle

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OHLC = os.path.join(HERE, "data", "screener_ohlc.pkl")
OUT = os.path.join(HERE, "data", "breadth_env.json")
LOOKBACK = 60


def spx():
    import yfinance as yf
    df = yf.download("^GSPC", period="1y", interval="1d", auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df["Close"].dropna()


def main():
    data = pickle.load(io.open(OHLC, "rb"))
    closes = {}
    for t, df in data.items():
        if df is None or len(df) < 45:
            continue
        c = df["Close"].dropna()
        c.index = pd.to_datetime(c.index).normalize()
        closes[t] = c
    if not closes:
        print("✗ 冇 OHLC")
        return 1
    px = pd.DataFrame(closes).sort_index()
    dates = px.index[-LOOKBACK:]
    sp = spx()

    rows = []
    for d in dates:
        hi = px.loc[:d]
        if len(hi) < 45:
            continue
        c0, c1, c21, c34, c63 = hi.iloc[-1], hi.iloc[-2], hi.iloc[-22], hi.iloc[-35], hi.iloc[-64]
        sma40 = hi.tail(40).mean()

        def cnt(a, b):
            v = (a - b) / b * 100
            v = v.dropna()
            return int((v >= 4).sum()), int((v <= -4).sum()) if b is c1 else (0, 0)

        r1 = (c0 - c1) / c1 * 100
        r21 = (c0 - c21) / c21 * 100
        r34 = (c0 - c34) / c34 * 100
        r63 = (c0 - c63) / c63 * 100
        row = {
            "d": d.strftime("%Y-%m-%d"),
            "up4": int((r1 >= 4).sum()), "dn4": int((r1 <= -4).sum()),
            "q_up": int((r63 >= 25).sum()), "q_dn": int((r63 <= -25).sum()),
            "s34_up": int((r34 >= 13).sum()), "s34_dn": int((r34 <= -13).sum()),
            "m_up": int((r21 >= 25).sum()), "m_dn": int((r21 <= -25).sum()),
            "m50_up": int((r21 >= 50).sum()), "m50_dn": int((r21 <= -50).sum()),
            "above40": round(100.0 * (c0 > sma40).sum() / max(1, c0.notna().sum()), 1),
        }
        if d in sp.index:
            row["spx"] = round(float(sp.loc[d]), 2)
            prev = sp.loc[:d].iloc[-2] if len(sp.loc[:d]) > 1 else None
            if prev:
                row["spx_chg"] = round(float((sp.loc[d] / prev - 1) * 100), 2)
        rows.append(row)

    # 5D / 10D ratio：up4 總和 ÷ dn4 總和
    for i, r in enumerate(rows):
        w5 = rows[max(0, i - 4):i + 1]
        w10 = rows[max(0, i - 9):i + 1]
        u5 = sum(x["up4"] for x in w5); d5 = sum(x["dn4"] for x in w5)
        u10 = sum(x["up4"] for x in w10); d10 = sum(x["dn4"] for x in w10)
        r["ratio5"] = round(u5 / d5, 2) if d5 else None
        r["ratio10"] = round(u10 / d10, 2) if d10 else None

    out = {"as_of": rows[-1]["d"] if rows else None, "pool": int(px.shape[1]), "rows": rows}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    lr = rows[-1]
    print(f"✓ breadth_env2：{out['as_of']}｜池 {out['pool']}｜{len(rows)} 日"
          f"｜up4 {lr['up4']} dn4 {lr['dn4']}｜r5 {lr['ratio5']} r10 {lr['ratio10']}"
          f"｜above40 {lr['above40']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
