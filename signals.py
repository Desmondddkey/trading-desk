# -*- coding: utf-8 -*-
"""signals.py — 今日盤中訊號（研究用，只供人手覆核；系統不接任何交易通道）

三個獨立觸發，全部用同一把尺（1 分鐘 bar、ATR14）：
  ① PIV30   開市 30 分鐘 K 收綠，之後 1 分鐘收市升穿該 K 高位
             參考止蝕 = 30 分鐘 K 低位；參考入場 = 觸發 bar 收市
  ② RVOL    開市後累積成交 ÷ 50 日平均日量 ≥ 時段門檻，且價格 > 5 分鐘 ORH
  ③ RECLAIM 收市價升穿 10EMA（日線）且距離 ≤ 2 ATR

每行輸出：參考入場、參考止蝕、風險%、由 0.5% 風險反推的倉位%、3R 參考目標、距 LoD（ATR）。
輸出 data/signals_today.json ＋ stdout 表格。全部數字可覆核，沒有任何預測成分。
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "signals_today.json")
SCREENER = os.path.join(HERE, "data", "screener.json")
GUIDE = [(5, 0.20), (15, 0.30), (30, 0.50), (60, 0.75), (120, 1.00)]
RISK_PCT = 0.5
MAX_POS = 33.0
RR = 3.0
TOP_N = 120


def thresh(m):
    if m <= GUIDE[0][0]:
        return GUIDE[0][1]
    for (a, va), (b, vb) in zip(GUIDE, GUIDE[1:]):
        if a <= m <= b:
            return va + (vb - va) * (m - a) / (b - a)
    return GUIDE[-1][1]


def pool(n=TOP_N):
    d = json.load(io.open(SCREENER, encoding="utf-8"))
    rows = [r for r in d.get("rows") or [] if r.get("t")]
    rows.sort(key=lambda r: (-(r.get("rs") or 0), r.get("atrx") if r.get("atrx") is not None else 99))
    return rows[:n], d.get("as_of")


def daily(tks):
    d = yf.download(tks, period="6mo", interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=True)
    out = {}
    for t in tks:
        try:
            f = (d[t] if isinstance(d.columns, pd.MultiIndex) else d).dropna()
            if len(f) < 30:
                continue
            tr = pd.concat([f["High"] - f["Low"],
                            (f["High"] - f["Close"].shift()).abs(),
                            (f["Low"] - f["Close"].shift()).abs()], axis=1).max(axis=1)
            out[t] = {"atr": float(tr.rolling(14).mean().iloc[-1]),
                      "adv": float(f["Volume"].tail(50).mean()),
                      "ema10": float(f["Close"].ewm(span=10, adjust=False).mean().iloc[-1])}
        except Exception:                                      # noqa: BLE001
            continue
    return out


def evaluate(sub, meta):
    sub = sub.dropna(subset=["Close", "Volume"])
    if len(sub) < 60:
        return []
    idx = sub.index.tz_convert("America/New_York") if sub.index.tz else sub.index
    sub = sub.copy()
    sub.index = idx
    day = idx[-1].date()
    sub = sub[idx.date == day]
    if len(sub) < 45:
        return []
    o = sub.index[0]
    mins = pd.Series(((sub.index - o).total_seconds() / 60).astype(int), index=sub.index)
    px = sub["Close"].astype(float)
    cum = sub["Volume"].cumsum() / max(meta["adv"], 1)
    atr = meta["atr"]
    b30 = sub[mins < 30]
    if not len(b30):
        return []
    h30, l30 = float(b30["High"].max()), float(b30["Low"].min())
    green30 = float(b30["Close"].iloc[-1]) > float(b30["Open"].iloc[0])
    first5 = sub[mins < 5]
    orh = float(first5["High"].max()) if len(first5) else None

    out = []
    if green30:
        for i in range(len(sub)):
            if int(mins.iloc[i]) >= 30 and float(px.iloc[i]) > h30:
                ent = float(px.iloc[i])
                risk = ent - l30
                if risk > 0:
                    out.append({"setup": "PIV30", "et": sub.index[i].strftime("%H:%M"),
                                "entry": round(ent, 2), "stop": round(l30, 2),
                                "risk_pct": round(risk / ent * 100, 2),
                                "lod_atr": round(risk / atr, 2),
                                "target": round(ent + RR * risk, 2)})
                break
    if orh:
        for i in range(len(sub)):
            m = int(mins.iloc[i])
            if m >= 5 and cum.iloc[i] >= thresh(m) and float(px.iloc[i]) > orh:
                ent = float(px.iloc[i])
                lod = float(sub["Low"].iloc[:i + 1].min())
                risk = ent - lod
                if risk > 0:
                    out.append({"setup": "RVOL", "et": sub.index[i].strftime("%H:%M"),
                                "entry": round(ent, 2), "stop": round(lod, 2),
                                "risk_pct": round(risk / ent * 100, 2),
                                "lod_atr": round(risk / atr, 2),
                                "target": round(ent + RR * risk, 2)})
                break
    close_day = float(px.iloc[-1])
    if close_day > meta["ema10"] and (close_day - meta["ema10"]) / atr <= 2.0:
        ref = min(l30, meta["ema10"] - 0.3 * atr)
        out.append({"setup": "RECLAIM", "et": sub.index[-1].strftime("%H:%M"),
                    "entry": round(close_day, 2), "stop": round(ref, 2),
                    "risk_pct": round((close_day - ref) / close_day * 100, 2),
                    "lod_atr": round((close_day - ref) / atr, 2),
                    "target": round(close_day * (1 + RR * (close_day - ref) / close_day), 2)})
    for r in out:
        raw = RISK_PCT / max(r["risk_pct"], 0.01) * 100      # 0.5% 風險 ÷ 止蝕% → 倉位%
        r["pos_pct"] = round(min(raw, MAX_POS), 1)
        r["capped"] = bool(raw > MAX_POS)
        # 硬閘（SOUL §4.3）：止蝕 ≤3%、距 LoD ≤0.60 ATR
        r["ok"] = bool(r["risk_pct"] <= 3.0 and r["lod_atr"] <= 0.60)
        r["day"] = str(day)
    return out


def main():
    rows, as_of = pool()
    tks = [r["t"] for r in rows]
    meta = daily(tks)
    tks = [t for t in tks if t in meta]
    _cp = os.path.join(HERE, "cache", "signals_m1.pkl")
    import time as _t
    if os.path.exists(_cp) and _t.time() - os.path.getmtime(_cp) < 1800:
        m1 = pd.read_pickle(_cp)
    else:
        m1 = yf.download(tks, period="8d", interval="1m", group_by="ticker",
                         auto_adjust=True, progress=False, threads=True, prepost=False)
        os.makedirs(os.path.dirname(_cp), exist_ok=True)
        m1.to_pickle(_cp)
    sigs = []
    for t in tks:
        try:
            f = m1[t] if isinstance(m1.columns, pd.MultiIndex) else m1
        except Exception:                                      # noqa: BLE001
            continue
        if f is None or f.empty:
            continue
        f = f.dropna(subset=["Open", "High", "Low", "Close"], how="all")
        if f.empty:
            continue
        for s in evaluate(f, meta[t]):
            s["t"] = t
            sigs.append(s)
    day = max((s["day"] for s in sigs), default=None)
    today = [s for s in sigs if s["day"] == day]
    today.sort(key=lambda s: (not s.get("ok"), s["setup"], s["et"]))
    payload = {"generated": datetime.now().isoformat(timespec="seconds"),
               "session": day, "scan_as_of": as_of,
               "n": len(today), "signals": today,
               "basis": "1m bar；PIV30＝30 分鐘 K 收綠後破其高位，參考止蝕＝該 K 低位；"
                        "RVOL＝累積量÷50日平均日量 ≥ 時段門檻且破 5 分鐘 ORH；"
                        "RECLAIM＝收市 > 10EMA 且距 ≤2 ATR。研究紀錄，只供人手覆核。"}
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ 訊號 {len(today)} 個（session {day}）")
    okn = sum(1 for s in today if s.get("ok"))
    print(f"合格 {okn}／{len(today)}（止蝕 ≤3% 且 距 LoD ≤0.60 ATR）")
    print(f"{'時間':>5} {'代號':<6}{'setup':<9}{'參考入':>8}{'參考止':>8}{'風險%':>7}{'倉%':>6}{'3R':>8}  ok")
    for s in today:
        print(f"{s['et']:>5} {s['t']:<6}{s['setup']:<9}{s['entry']:>8.2f}{s['stop']:>8.2f}"
              f"{s['risk_pct']:>7.2f}{s['pos_pct']:>6.1f}{s['target']:>8.2f}  {'✓' if s.get('ok') else '·'}")


if __name__ == "__main__":
    main()
