"""JS RS：相對強度總表（對照 JanviewTT「RS Table」版面；自建定義）。

每行 = 一個 ETF／指數：
  RS Thrust    最近 20 個交易日，跑贏 SPY 嘅日數 %（0–100）
  1M RS %      1 個月相對回報，喺全部行之中嘅百分位（0–100）
  1M Chart     最近 21 日每日相對回報（histogram）
  Intraday     今日 (收市 ÷ 開市 − 1)
  1D / 1M / 3M 絕對回報
  Off 52W      距 52 週高 %
輸出 data/jsrs.json
"""
from __future__ import annotations

import io
import json
import os
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "jsrs.json")
TTL = 6 * 3600

GROUPS = [
    ("指數 / 廣度", [("SPY", "S&P 500"), ("QQQ", "Nasdaq 100"), ("IWM", "Russell 2000"),
                    ("RSP", "S&P 500 等權"), ("MDY", "S&P MidCap")]),
    ("行業（Sector）", [("XLK", "科技"), ("XLC", "通訊"), ("XLY", "非必需消費"),
                     ("XLP", "必需消費"), ("XLF", "金融"), ("XLV", "醫療"),
                     ("XLI", "工業"), ("XLE", "能源"), ("XLB", "原材料"),
                     ("XLU", "公用"), ("XLRE", "房地產")]),
    ("行業指數（Industry）", [("SOXX", "半導體"), ("IGV", "軟件"), ("XBI", "生物科技"),
                          ("SMH", "半導體（SMH）"), ("KRE", "區域銀行"), ("ITA", "國防航空")]),
    ("宏觀 / 主題", [("HACK", "網絡安全"), ("URA", "鈾／核能"), ("LIT", "鋰電池"),
                  ("COPX", "銅礦"), ("GDX", "金礦"), ("TAN", "太陽能")]),
    ("風格 / 因子", [("MTUM", "動能"), ("USMV", "低波動"), ("QUAL", "質素"),
                  ("VUG", "成長"), ("VTV", "價值"), ("IWF", "大盤成長"), ("IWD", "大盤價值")]),
]


def _yf(syms, period="1y"):
    import yfinance as yf
    d = yf.download(" ".join(syms), period=period, interval="1d", progress=False,
                    auto_adjust=True, group_by="ticker")
    return d


def build(force=False):
    if not force and os.path.exists(OUT) and time.time() - os.path.getmtime(OUT) < TTL:
        return json.load(io.open(OUT, encoding="utf-8"))
    syms = sorted({s for _, rows in GROUPS for s, _ in rows} | {"SPY"})
    raw = _yf(syms)

    def series(t):
        try:
            df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
            return df.dropna(subset=["Close"])
        except Exception:                                        # noqa: BLE001
            return None

    spy = series("SPY")
    if spy is None or len(spy) < 60:
        raise SystemExit("SPY 數據不足")
    sp = spy["Close"]

    rows = []
    for gname, items in GROUPS:
        out = []
        for t, label in items:
            df = series(t)
            if df is None or len(df) < 60:
                out.append({"t": t, "name": label, "na": True})
                continue
            c = df["Close"]
            j = c.index.intersection(sp.index)
            c, spx = c.loc[j], sp.loc[j]
            rs = c / spx
            d_rs = rs.pct_change().dropna()
            thrust = round(float((d_rs.iloc[-20:] > 0).mean() * 100), 1) if len(d_rs) >= 20 else None
            r1m = float(c.iloc[-1] / c.iloc[-22] - 1) * 100 if len(c) > 22 else None
            b1m = float(spx.iloc[-1] / spx.iloc[-22] - 1) * 100 if len(spx) > 22 else None
            rel = (r1m - b1m) if (r1m is not None and b1m is not None) else None
            o = df["Open"].iloc[-1]
            intra = float(c.iloc[-1] / o - 1) * 100 if o else None
            d1 = float(c.iloc[-1] / c.iloc[-2] - 1) * 100
            r3m = float(c.iloc[-1] / c.iloc[-64] - 1) * 100 if len(c) > 64 else None
            hi = float(c.iloc[-252:].max())
            off = (float(c.iloc[-1]) / hi - 1) * 100 if hi else None
            out.append({"t": t, "name": label, "thrust": thrust, "rel": rel,
                        "intra": round(intra, 2) if intra is not None else None,
                        "d1": round(d1, 2), "m1": round(r1m, 2) if r1m is not None else None,
                        "m3": round(r3m, 2) if r3m is not None else None,
                        "off": round(off, 2) if off is not None else None,
                        "hist": [round(float(x) * 100, 2) for x in d_rs.iloc[-21:]]})
        rows.append({"group": gname, "rows": out})

    # 1M RS 百分位（同一批行互相比較）
    vals = [(r["rel"], r) for g in rows for r in g["rows"] if r.get("rel") is not None]
    for rel, r in vals:
        r["rs_pct"] = round(sum(1 for x, _ in vals if x < rel) / len(vals) * 100, 1)

    out = {"as_of": str(spy.index[-1].date()), "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "bench": "SPY", "groups": rows}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ jsrs：{out['as_of']}｜{sum(len(g['rows']) for g in rows)} 行｜{len(rows)} 組")
    return out


if __name__ == "__main__":
    build("--force" in __import__("sys").argv)
