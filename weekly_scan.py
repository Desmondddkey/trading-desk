# -*- coding: utf-8 -*-
"""weekly_scan.py — TradingView「Weekly Scan」條件（Desmond 2026-12-05 截圖）

九條條件，逐條都寫明係邊個來源、有冇 replicate 到：
  ①  價格 ≥ 52 週最低 × 1.70      ← TV price_52_week_low ✅
  ②  市值 ≥ 300M USD               ← TV market_cap_basic ✅
  ③  EPS diluted growth 季度 YoY > 25%  ← TV API 冇呢個欄位（回傳全空）→ yfinance 補
  ④  60 日平均成交量 > 500K         ← TV average_volume_60d_calc ✅
  ⑤  價格 > SMA(50)                ← TV SMA50 ✅
  ⑥  Volatility 1M > 3%            ← TV Volatility.M ✅
  ⑦  營收季度 YoY > 25%             ← TV API 冇 → yfinance 補
  ⑧  Float ≤ 150M                  ← TV float_shares_outstanding ✅
  ⑨  Market = US                   ← set_markets('america') + NASDAQ/NYSE/AMEX ✅

★ Missing ≠ Zero：③⑦ 一定要真係計到；計唔到就標 unverified，唔可以當 pass。
"""
from __future__ import annotations

import io
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "weekly_scan.json")

MIN_MCAP = 300e6
MIN_AVGVOL = 500_000
MIN_VOL1M = 3.0
MAX_FLOAT = 150e6
LOW52_MULT = 1.70
GROWTH_MIN = 25.0


def log(*a):
    print(*a, flush=True)


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def tv_stage() -> list[dict]:
    """由 TradingView 拉欄位，套 6 條數值條件（③⑦ 留待 yfinance）。"""
    from tradingview_screener import Query, col
    cols = ["name", "close", "sector", "industry", "market_cap_basic",
            "price_52_week_low", "average_volume_60d_calc", "SMA50",
            "Volatility.M", "float_shares_outstanding"]
    q = (Query().set_markets("america")
         .select(*cols)
         .where(col("type") == "stock",
                col("exchange").isin(["NASDAQ", "NYSE", "AMEX"]),
                col("close") > 3)
         .order_by("market_cap_basic", ascending=False)
         .limit(12000))
    _, df = q.get_scanner_data()
    out = []
    for _, r in df.iterrows():
        px = _num(r.get("close"))
        low52 = _num(r.get("price_52_week_low"))
        mcap = _num(r.get("market_cap_basic"))
        av = _num(r.get("average_volume_60d_calc"))
        sma50 = _num(r.get("SMA50"))
        v1m = _num(r.get("Volatility.M"))
        flt = _num(r.get("float_shares_outstanding"))
        if None in (px, low52, mcap, av, sma50, v1m, flt) or low52 <= 0:
            continue
        if px < low52 * LOW52_MULT:
            continue
        if mcap < MIN_MCAP or av < MIN_AVGVOL or v1m <= MIN_VOL1M:
            continue
        if px <= sma50 or flt > MAX_FLOAT:
            continue
        tk = str(r.get("ticker") or "").split(":")[-1]
        out.append({"t": tk, "close": round(px, 2),
                    "sector": r.get("sector"), "industry": r.get("industry"),
                    "mcap_m": round(mcap / 1e6, 0),
                    "low52": round(low52, 2),
                    "off_low_pct": round((px / low52 - 1) * 100, 1),
                    "avgvol60_m": round(av / 1e6, 2),
                    "vol1m": round(v1m, 2),
                    "float_m": round(flt / 1e6, 1)})
    return out


def _one(r: dict) -> dict:
    import yfinance as yf
    try:
        info = yf.Ticker(r["t"]).info or {}
    except Exception:                                        # noqa: BLE001
        info = {}
    return info


def fundamentals(rows: list[dict]) -> list[dict]:
    """③ EPS 季度 YoY、⑦ 營收季度 YoY，用 yfinance 補（並行，~1 分鐘）。"""
    from concurrent.futures import ThreadPoolExecutor
    keep = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        infos = list(ex.map(_one, rows))
    for r, info in zip(rows, infos):
        t = r["t"]
        rev = _num(info.get("revenueGrowth"))
        eps = _num(info.get("earningsQuarterlyGrowth"))
        r["rev_yoy"] = None if rev is None else round(rev * 100, 1)
        r["eps_yoy"] = None if eps is None else round(eps * 100, 1)
        # 兩個都要真係有數，先算過關（唔可以當缺失 = 0 或者 = pass）
        if r["rev_yoy"] is None or r["eps_yoy"] is None:
            r["unverified"] = 1
            continue
        if r["rev_yoy"] > GROWTH_MIN and r["eps_yoy"] > GROWTH_MIN:
            keep.append(r)
        log(f"  {t} rev {r['rev_yoy']}% eps {r['eps_yoy']}%")
    return keep


def main(argv=None):
    argv = argv or sys.argv[1:]
    no_fund = "--no-fund" in argv
    rows = tv_stage()
    log(f"TV 六條 → {len(rows)} 隻")
    if not no_fund and rows:
        rows = fundamentals(rows)
        log(f"加埋基本面 → {len(rows)} 隻")
    payload = {"status": "OK", "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
               "n": len(rows),
               "rules": {"mcap_min": MIN_MCAP, "avgvol60_min": MIN_AVGVOL,
                         "vol1m_min": MIN_VOL1M, "float_max": MAX_FLOAT,
                         "low52_mult": LOW52_MULT, "growth_min_pct": GROWTH_MIN},
               "fund_source": "skipped" if no_fund else "yfinance",
               "rows": sorted(rows, key=lambda r: -(r.get("mcap_m") or 0))}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    log(f"✓ {OUT}（{len(rows)} 隻）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
