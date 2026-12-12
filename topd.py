"""topd.py — NEL「Top D」近似計算（用本地 OHLC + RSP 週線）。

規則（照 NEL 公開 methodology）：
  · 獨立流動池：$250M 平均成交額、1M 股、ADR ≥ 5%
  · 過去一年至少一次 20 個交易日 +30%
  · 必須在 ≥60% 嘅 RSP 上升週跑贏 RSP，樣本 ≥12 週

輸出 data/topd.json：{ticker: {"ok":bool,"p20":max20d%,"beat":%, "wk":n}}
"""
from __future__ import annotations

import io
import json
import os
import pickle

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OHLC = os.path.join(HERE, "data", "screener_ohlc.pkl")
SRC = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "topd.json")


def rsp_weekly():
    import yfinance as yf
    df = yf.download("RSP", period="3y", interval="1d", auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    s = df["Close"].dropna()
    wk = s.resample("W-FRI").last().pct_change().dropna()
    return wk


def main():
    rows = {r["t"]: r for r in json.load(io.open(SRC, encoding="utf-8"))["rows"]}
    ohlc = pickle.load(io.open(OHLC, "rb"))
    try:
        rsp = rsp_weekly()
    except Exception as e:                                       # noqa: BLE001
        print(f"⚠ RSP 抓唔到（{type(e).__name__}），Top D 只計動能部分")
        rsp = pd.Series(dtype=float)

    out = {}
    for t, df in ohlc.items():
        r = rows.get(t)
        if r is None or df is None or len(df) < 60:
            continue
        c = df["Close"].dropna()
        if len(c) < 60:
            continue
        p20 = (c / c.shift(20) - 1.0).tail(252).max() * 100
        wk = c.resample("W-FRI").last().pct_change().dropna()
        common = wk.index.intersection(rsp.index)
        if len(common) >= 12:
            up = [i for i in common if rsp.loc[i] > 0]
            beat = 100.0 * sum(1 for i in up if wk.loc[i] > rsp.loc[i]) / max(1, len(up))
            nobs = len(up)
        else:
            beat, nobs = 0.0, len(common)
        adv = float(r.get("dvol_m") or 0)
        shares = adv * 1e6 / max(1e-9, float(r.get("close") or 1)) / 1e6
        adr = float(r.get("adr") or r.get("atr_pct") or 0)
        liquid = adv >= 250 and shares >= 1 and adr >= 5
        ok = bool(liquid and p20 >= 30 and nobs >= 12 and beat >= 60)
        out[t] = {"ok": bool(ok), "p20": round(float(p20), 1), "beat": round(beat, 1), "wk": nobs}

    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    n = sum(1 for v in out.values() if v["ok"])
    print(f"✓ topd：{len(out)} 隻有數據｜符合 {n} 隻")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
