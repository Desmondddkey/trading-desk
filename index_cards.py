# -*- coding: utf-8 -*-
"""index_cards.py — 大市頁最頂「Indexes」三張卡（SPY / QQQ / IWM）

Desmond 2026-12-06：「係大市入面 MARKET BREADTH 上面加返 如圖」

圖中格式（每張卡）：
    SPY
    $750.02
    -7.10  -0.94%        ← 負數紅色，正數綠色

資料來源：yfinance 日線（2 日），計最後一個完成交易日嘅收市同變動。
輸出 data/index_cards.json，由 site_rebuild_cron 每次 rebuild 前 refresh。
"""
from __future__ import annotations

import io
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "index_cards.json")
TICKERS = ["SPY", "QQQ", "IWM"]

CSS = """
.ix-wrap{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0 0 12px}
.ix-c{border:1px solid rgba(148,163,184,.28);border-radius:10px;padding:10px 12px}
.ix-t{font-size:12.5px;font-weight:700;opacity:.75;letter-spacing:.3px}
.ix-p{font-size:20px;font-weight:800;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.ix-d{font-size:12px;font-variant-numeric:tabular-nums;opacity:.9}
.ix-d.up{color:#16a34a}.ix-d.dn{color:#dc2626}
@media(max-width:520px){.ix-p{font-size:17px}.ix-c{padding:8px 9px}}
"""


def refresh() -> dict:
    import yfinance as yf
    df = yf.download(TICKERS, period="5d", interval="1d",
                     auto_adjust=False, progress=False, group_by="ticker")
    items, as_of = [], None
    for t in TICKERS:
        try:
            d = df[t] if isinstance(df.columns, pd.MultiIndex) else df
            c = d["Close"].dropna()
            if len(c) < 2:
                continue
            last, prev = float(c.iloc[-1]), float(c.iloc[-2])
            items.append({"t": t, "last": round(last, 2),
                          "chg": round(last - prev, 2),
                          "pct": round((last / prev - 1) * 100, 2)})
            as_of = str(c.index[-1])[:10]
        except Exception:                                      # noqa: BLE001
            continue
    payload = {"status": "OK" if len(items) == len(TICKERS) else "PARTIAL",
               "as_of": as_of, "items": items}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    return payload


def block() -> str:
    """回傳三張卡 HTML；冇數據回空字串（唔出半張卡）。"""
    try:
        d = json.load(io.open(OUT, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    items = d.get("items") or []
    if not items:
        return ""
    cards = []
    for r in items:
        cls = "up" if (r["chg"] or 0) >= 0 else "dn"
        cards.append(
            f'<div class="ix-c"><div class="ix-t">{r["t"]}</div>'
            f'<div class="ix-p">${r["last"]:,.2f}</div>'
            f'<div class="ix-d {cls}">{r["chg"]:+.2f}　{r["pct"]:+.2f}%</div></div>')
    return (f'<style>{CSS}</style><div class="ix-wrap">' + "".join(cards) + "</div>")


if __name__ == "__main__":
    p = refresh()
    print(f"✓ {len(p['items'])} 隻｜as_of {p['as_of']}")
