"""exchanges.py — TradingView 交易所前綴（用 yfinance get_history_metadata，快且唔需要 crumb）。

輸出 data/exchanges.json（ticker → NASDAQ / NYSE / AMEX / NYSEARCA）
"""
from __future__ import annotations

import io
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "exchanges.json")

MAP = {"NMS": "NASDAQ", "NGM": "NASDAQ", "NCM": "NASDAQ", "NAS": "NASDAQ",
       "NYQ": "NYSE", "NYS": "NYSE", "ASE": "AMEX", "PCX": "NYSEARCA",
       "BTS": "BATS", "PNK": "OTC", "OQB": "OTC", "OQX": "OTC"}


def one(t):
    import yfinance as yf
    for _ in range(2):
        try:
            m = yf.Ticker(t).get_history_metadata() or {}
            return t, MAP.get(str(m.get("exchangeName") or "").upper())
        except Exception:                                        # noqa: BLE001
            time.sleep(0.4)
    return t, None


def main():
    rows = json.load(io.open(SRC, encoding="utf-8"))["rows"]
    syms = [r["t"] for r in rows if r.get("t")]
    out, fail = {}, []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for t, code in ex.map(one, syms):
            if code:
                out[t] = code
            else:
                fail.append(t)
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ exchanges：{len(out)}/{len(syms)} 有交易所" + (f"｜缺 {len(fail)}（{fail[:6]}）" if fail else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
