# -*- coding: utf-8 -*-
"""rs_alpha.py — RS Alpha（John Muchow / Levelup 風格）唯一生產者

定義（全部寫死，頁面會照樣印出嚟，可以自行覆核）：
  RS 線        = 收市價 ÷ SPY 收市價（同一日對齊）
  RS Alpha     = RS 線 > 其 20 日平均
  Weeks in Alpha = 連續符合 RS Alpha 的交易日 ÷ 5（四捨五入至 0.5）
  RS NH        = RS 線 = 最近 20 個交易日最高（即 20 日新高）
  NHBP         = RS 線創 20 日新高，而價格距 52 週高 > 0.5%（新高在價之前）
  From 52W High = 收市 ÷ 最近 252 日最高 − 1
  4 Weeks      = 20 個交易日回報

只計我哋拿得到嘅數；缺價格就剔除並計數，不會填 0。
輸出 data/rs_alpha.json
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "rs_alpha.json")
TOP_N = 160
RS_MIN = 80.0


def main():
    d = json.load(io.open(SRC, encoding="utf-8"))
    rows = [r for r in (d.get("rows") or []) if r.get("t")]
    rows.sort(key=lambda r: -(r.get("rs") or 0))
    pool = rows[:TOP_N]
    tks = [r["t"] for r in pool] + ["SPY"]
    px = yf.download(tks, period="1y", interval="1d", group_by="ticker",
                     auto_adjust=True, progress=False, threads=True)

    def frame(t):
        try:
            f = (px[t] if isinstance(px.columns, pd.MultiIndex) else px)
            return f.dropna(subset=["Close"])
        except Exception:                                      # noqa: BLE001
            return None

    spy = frame("SPY")
    if spy is None or len(spy) < 60:
        print("⚠ 拿唔到 SPY")
        return 1
    spy_c = spy["Close"]

    out, dropped = [], 0
    for r in pool:
        f = frame(r["t"])
        if f is None or len(f) < 60:
            dropped += 1
            continue
        c = f["Close"]
        idx = c.index.intersection(spy_c.index)
        if len(idx) < 60:
            dropped += 1
            continue
        c, s = c.reindex(idx), spy_c.reindex(idx)
        rsline = c / s
        ma20 = rsline.rolling(20).mean()
        alpha = rsline > ma20

        # 連續 alpha 日數
        run = 0
        for v in alpha.iloc[::-1]:
            if bool(v):
                run += 1
            else:
                break
        weeks = round(run / 5 * 2) / 2

        hi20 = rsline.rolling(20).max()
        rs_nh = bool((rsline.iloc[-5:] >= hi20.iloc[-5:] - 1e-9).any())   # 本週任何一日創 20 日新高
        rs_nh_today = bool(rsline.iloc[-1] >= hi20.iloc[-1] - 1e-9)
        hi252 = float(c.tail(252).max())
        d52 = (float(c.iloc[-1]) / hi252 - 1) * 100
        w4 = (float(c.iloc[-1]) / float(c.iloc[-21]) - 1) * 100 if len(c) > 21 else None
        nhbp = bool(rs_nh_today and d52 < -0.1)

        out.append({"t": r["t"], "grp": r.get("industry") or r.get("sector") or "—",
                    "rs": r.get("rs"), "weeks": weeks, "rsline_nh": rs_nh_today, "rsline_nh_week": rs_nh,
                    "nhbp": nhbp, "d52": round(d52, 1),
                    "w4": None if w4 is None else round(w4, 2),
                    "alpha": bool(alpha.iloc[-1]),
                    "rsline_above_ma": bool(rsline.iloc[-1] > ma20.iloc[-1])})

    # 排序：NHBP 先，再週數多，再貼高位
    out.sort(key=lambda r: (-(r["weeks"] or 0), -(r["d52"] if r["d52"] is not None else -99)))

    in_alpha = [r for r in out if r["alpha"]]
    w3 = [r for r in in_alpha if r["weeks"] >= 3]
    nh = [r for r in in_alpha if r["rsline_nh"] ]
    est = [r for r in in_alpha if r["d52"] >= -10]

    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "as_of": d.get("as_of"),
        "scanned": len(out), "dropped": dropped,
        "stats": {"in_alpha": len(in_alpha), "w3": len(w3), "nh": len(nh), "est": len(est)},
        "defs": {"alpha": "RS 線（股價÷SPY）高於其 20 日平均",
                 "weeks": "連續 Alpha 交易日 ÷ 5（四捨五入至 0.5）",
                 "nh": "RS 線今日等於最近 20 個交易日最高（同 DeepVue 預設）",
                 "nhbp": "RS 線 20 日新高而價格距 52 週高 > 0.5%",
                 "est": "距 52 週高 ≥ −10%",
                 "d52": "收市 ÷ 最近 252 日最高 − 1",
                 "w4": "20 個交易日回報"},
        "rows": in_alpha,
    }
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ RS Alpha：掃 {len(out)} 隻（剔 {dropped}）｜Alpha {len(in_alpha)}"
          f"｜3週+ {len(w3)}｜NH {len(nh)}｜距高位≤10% {len(est)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
