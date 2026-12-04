# -*- coding: utf-8 -*-
"""breadth_now.py — Market Breadth 五條比率（2026-12-04）。

Desmond：「要每日自動更新，放係 今日>大市 個到」
RAE 自截圖：每行 = 一條 up/(up+down) 比率 + 家數；最後一條 = Stage Analysis 分佈。

★ 定義全部寫喺下面，頁面會印出來，讀者可以自己覆核：
  New Highs vs New Lows     收市 ≥ 最近 252 日最高（最少 120 日數據）／≤ 最低
  Advance vs Decline        收市 vs 前收市
  Up from Open vs Down      收市 vs 當日開市
  Up on Volume vs Down      成交 ≥ 50 日均量 1.2 倍嘅股，按升／跌分
  Up 4% vs Down 4%          單日 ≥ +4% ／ ≤ −4%
  Stage Analysis            **直接讀 stage_theme.json**（唔另計一套，EDGE-036）

池 = screener_ohlc.pkl（流動股），唔係全美股；家數印出嚟，唔可以同供應商直接比。
輸出：data/breadth_now.json
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PKL = os.path.join(HERE, "data", "screener_ohlc.pkl")
STAGE = os.path.join(HERE, "data", "stage_theme.json")
OUT = os.path.join(HERE, "data", "breadth_now.json")

LOOKBACK = 252
MIN_BARS = 120
VOL_MULT = 1.2
BIG_MOVE = 4.0


def _ratio(up: int, down: int) -> float | None:
    t = up + down
    return round(100.0 * up / t, 0) if t else None


def compute() -> dict:
    try:
        raw = pd.read_pickle(PKL)
    except (OSError, ValueError) as e:
        print(f"DATA_UNAVAILABLE: {e}")
        return {"status": "DATA_UNAVAILABLE"}
    if not raw:
        return {"status": "DATA_UNAVAILABLE"}

    nh = nl = 0
    adv = dec = 0
    upo = dno = 0
    upv = dnv = 0
    up4 = dn4 = 0
    used = 0
    as_of = None

    for t, df in raw.items():
        if df is None or len(df) < 3:
            continue
        d = df.dropna(subset=["Open", "High", "Low", "Close"])
        if len(d) < 3:
            continue
        c = d["Close"].astype(float)
        px, prev = float(c.iloc[-1]), float(c.iloc[-2])
        op = float(d["Open"].iloc[-1])
        used += 1
        as_of = max(as_of or "", pd.Timestamp(d.index[-1]).strftime("%Y-%m-%d"))

        if px > prev:
            adv += 1
        elif px < prev:
            dec += 1
        if px > op:
            upo += 1
        elif px < op:
            dno += 1
        chg = (px / prev - 1) * 100 if prev else 0.0
        if chg >= BIG_MOVE:
            up4 += 1
        elif chg <= -BIG_MOVE:
            dn4 += 1

        if len(d) >= MIN_BARS:
            # 要排除今日，否則「收市 ≥ 最高」永遠唔會成立（今日最高已包含今日）
            hi = float(d["High"].iloc[-LOOKBACK:-1].max())
            lo = float(d["Low"].iloc[-LOOKBACK:-1].min())
            if px >= hi:
                nh += 1
            elif px <= lo:
                nl += 1

        vol = d["Volume"].astype(float)
        if len(vol) >= 51:
            avg = float(vol.tail(51).iloc[:-1].mean())
            if avg > 0 and float(vol.iloc[-1]) >= VOL_MULT * avg:
                if px > prev:
                    upv += 1
                elif px < prev:
                    dnv += 1

    if not used:
        return {"status": "DATA_UNAVAILABLE"}

    stage = {}
    try:
        st = json.load(io.open(STAGE, encoding="utf-8"))
        if st.get("status") == "OK":
            stage = {"counts": st["counts"], "pct": st["pct"],
                     "covered": st["covered"], "as_of": st["as_of"]}
    except (OSError, ValueError):
        stage = {}

    items = [
        {"key": "nhnl", "label": "New Highs vs New Lows", "up": nh, "down": nl,
         "pct": _ratio(nh, nl), "up_lbl": "新高", "dn_lbl": "新低"},
        {"key": "ad", "label": "Advance vs Decline", "up": adv, "down": dec,
         "pct": _ratio(adv, dec), "up_lbl": "升", "dn_lbl": "跌"},
        {"key": "open", "label": "Up from Open vs Down", "up": upo, "down": dno,
         "pct": _ratio(upo, dno), "up_lbl": "高於開市", "dn_lbl": "低於開市"},
        {"key": "vol", "label": "Up on Volume vs Down", "up": upv, "down": dnv,
         "pct": _ratio(upv, dnv), "up_lbl": "放量升", "dn_lbl": "放量跌"},
        {"key": "mv4", "label": "Up 4% vs Down 4%", "up": up4, "down": dn4,
         "pct": _ratio(up4, dn4), "up_lbl": "升≥4%", "dn_lbl": "跌≥4%"},
    ]
    return {
        "status": "OK",
        "as_of": as_of or "",
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "universe": used,
        "items": items,
        "stage": stage,
        "def": {"lookback": LOOKBACK, "min_bars": MIN_BARS,
                "vol_mult": VOL_MULT, "big_move": BIG_MOVE},
    }


def main() -> int:
    d = compute()
    if d.get("status") != "OK":
        print("⚠ breadth_now：DATA_UNAVAILABLE（唔寫檔、唔當 0）")
        return 1
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓ Market Breadth {d['as_of']}｜{d['universe']} 隻")
    for it in d["items"]:
        print(f"   {it['label']:<26} {it['pct']}%  ({it['up']}/{it['down']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
