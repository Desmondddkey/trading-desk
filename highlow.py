"""52 週新高／新低（按行業分組）——對照 DeepVue Highs/Lows 版面（研究用途、只供人手覆核）。

定義（自建、可覆核）：
  新高 = 今日收市 ≥ 過去 252 個交易日（含今日）最高收市
  新低 = 今日收市 ≤ 過去 252 個交易日（含今日）最低收市
分母 = 有足夠歷史（≥120 日）嘅股票數，缺數據唔會當 0。
"""
from __future__ import annotations

import io
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PKL = os.path.join(HERE, "data", "screener_ohlc.pkl")
SCR = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "highlow.json")


def build():
    try:
        px = pd.read_pickle(PKL)
    except Exception as e:                                       # noqa: BLE001
        raise SystemExit(f"讀唔到 screener_ohlc.pkl：{type(e).__name__}")
    meta = {}
    try:
        rows = json.load(io.open(SCR, encoding="utf-8"))["rows"]
        meta = {r["t"]: r for r in rows}
    except Exception:                                            # noqa: BLE001
        pass

    hi, lo, n = [], [], 0
    as_of = None
    for t, df in px.items():
        try:
            c = df["Close"].dropna()
            if len(c) < 120:
                continue
            n += 1
            as_of = as_of or str(c.index[-1].date())
            win = c.iloc[-252:]
            last = float(c.iloc[-1])
            h52, l52 = float(win.max()), float(win.min())
            chg = float(c.iloc[-1] / c.iloc[-2] - 1) * 100 if len(c) > 1 else 0.0
            m = meta.get(t, {})
            hi_today = float(df["High"].iloc[-252:].max())
            d52 = (last / h52 - 1) * 100 if h52 else None
            dlo = (last / l52 - 1) * 100 if l52 else None
            rec = {"t": t, "rs": m.get("rs"), "chg": round(chg, 2),
                   "d52": round(d52, 1) if d52 is not None else None,
                   "dlo": round(dlo, 1) if dlo is not None else None,
                   "new": bool(last >= hi_today * (1 - 1e-9)),
                   "ind": m.get("industry") or m.get("sector") or "其他"}
            # 新高欄：今日創新高，或距 52 週高 ≤2%（視覺同 DeepVue 相近嘅「貼高位」集合）
            if rec["new"] or (d52 is not None and d52 >= -2.0):
                hi.append(rec)
            # 新低欄：距 52 週低 ≤2%
            if dlo is not None and dlo <= 2.0:
                lo.append(rec)
        except Exception:                                        # noqa: BLE001
            continue

    def group(items):
        g = {}
        for r in items:
            g.setdefault(r["ind"], []).append(r)
        out = []
        for k, v in g.items():
            v.sort(key=lambda x: -(x["rs"] or 0))
            out.append({"ind": k, "n": len(v), "t": v[:12]})
        out.sort(key=lambda x: -x["n"])
        return out

    out = {"as_of": as_of, "n": n,
           "nh": len(hi), "nl": len(lo),
           "nh_strict": sum(1 for r in hi if r.get("new")),
           "nh_pct": round(len(hi) / n * 100, 1) if n else None,
           "nl_pct": round(len(lo) / n * 100, 1) if n else None,
           "highs": group(hi), "lows": group(lo)}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ highlow：{as_of}｜樣本 {n}｜新高 {len(hi)}（{out['nh_pct']}%）｜新低 {len(lo)}（{out['nl_pct']}%）"
          f"｜行業 {len(out['highs'])}/{len(out['lows'])}")


if __name__ == "__main__":
    build()
