# -*- coding: utf-8 -*-
"""進場觸發研究 v2：加「同一分鐘對照組」

問題（v1）：三個觸發都比「09:35 買」差，但觸發發生得較遲，而上升市入場越早越賺。
→ 要分開「訊號有冇用」同「時間本身有冇用」，就要用同一分鐘嘅全池平均做對照。

做法：對每個觸發，記錄其入場分鐘 m；對照 = 同一批 stock-day 喺第 m 分鐘入場嘅
平均「到收市 ATR 回報」。差值 = 觸發 − 同分鐘對照。
"""
import io
import json
import os

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", "entry_study", "m1.pkl")
OUT = os.path.join(HERE, "data", "entry_study_v2.json")
GUIDE = [(5, 0.20), (15, 0.30), (30, 0.50), (60, 0.75), (120, 1.00)]


def thresh(m):
    if m <= 5:
        return 0.20
    for (a, va), (b, vb) in zip(GUIDE, GUIDE[1:]):
        if a <= m <= b:
            return va + (vb - va) * (m - a) / (b - a)
    return 1.00


def atr_map(tks):
    d = yf.download(tks, period="6mo", interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=True)
    out = {}
    for t in tks:
        try:
            f = (d[t] if isinstance(d.columns, pd.MultiIndex) else d).dropna()
            if len(f) < 20:
                continue
            tr = pd.concat([f["High"] - f["Low"],
                            (f["High"] - f["Close"].shift()).abs(),
                            (f["Low"] - f["Close"].shift()).abs()], axis=1).max(axis=1)
            out[t] = (float(tr.rolling(14).mean().iloc[-1]), float(f["Volume"].tail(50).mean()))
        except Exception:                                     # noqa: BLE001
            continue
    return out


def day_cases(sub, adv, atr):
    """一日：回傳 {分鐘: 到收市 ATR 回報} 同三個觸發分鐘。"""
    sub = sub.dropna(subset=["Close", "Volume"])
    if len(sub) < 60:
        return None
    idx = sub.index.tz_convert("America/New_York") if sub.index.tz else sub.index
    sub = sub.copy()
    sub.index = idx
    day = idx[-1].date()
    sub = sub[idx.date == day]
    if len(sub) < 60:
        return None
    o = sub.index[0]
    mins = ((sub.index - o).total_seconds() / 60).astype(int)
    px = sub["Close"].astype(float)
    cum = sub["Volume"].cumsum() / max(adv, 1)
    first5 = sub[mins < 5]
    if not len(first5):
        return None
    orh = float(first5["High"].max())
    b30 = sub[mins < 30]
    piv_ok = len(b30) >= 25 and float(b30["Close"].iloc[-1]) > float(b30["Open"].iloc[0])
    h30 = float(b30["High"].max()) if len(b30) else None
    e6 = px.ewm(span=6, adjust=False).mean()
    e20 = px.ewm(span=20, adjust=False).mean()
    hist = (e6 - e20) - (e6 - e20).ewm(span=9, adjust=False).mean()
    close_last = float(px.iloc[-1])

    curve = {}
    for i in range(len(sub)):
        m = int(mins[i])
        if m not in curve:
            curve[m] = (close_last - float(px.iloc[i])) / atr

    trig = {}
    for i in range(len(sub)):
        m = int(mins[i])
        if m >= 5 and cum.iloc[i] >= thresh(m) and float(px.iloc[i]) > orh:
            trig["rvol"] = m
            break
    for i in range(len(sub)):
        m = int(mins[i])
        if m >= 30 and piv_ok and h30 and float(px.iloc[i]) > h30:
            trig["piv30"] = m
            break
    for i in range(2, len(sub)):
        m = int(mins[i])
        if m >= 35 and hist.iloc[i] > 0 >= hist.iloc[i - 1]:
            trig["macd"] = m
            break
    return {"curve": curve, "trig": trig}


def main():
    d = json.load(io.open(os.path.join(HERE, "data", "screener.json"), encoding="utf-8"))
    tks = [r["t"] for r in sorted(d["rows"], key=lambda r: -(r.get("rs") or 0))[:60] if r.get("t")]
    m1 = pd.read_pickle(CACHE)
    am = atr_map(tks)
    cases = []
    for t in tks:
        if t not in am:
            continue
        f = m1[t] if isinstance(m1.columns, pd.MultiIndex) else m1
        if f is None or f.empty:
            continue
        f = f.dropna(subset=["Open", "High", "Low", "Close"], how="all")
        idx = f.index.tz_convert("America/New_York") if f.index.tz else f.index
        for day in sorted({x for x in idx.date}):
            c = day_cases(f[idx.date == day], am[t][1], am[t][0])
            if c:
                cases.append(c)

    res = {}
    for k in ("rvol", "piv30", "macd"):
        rows = [(c["curve"][c["trig"][k]], c["curve"].get(c["trig"][k])) for c in cases if k in c["trig"]]
        rows = [(c["curve"][c["trig"][k]], c["trig"][k]) for c in cases if k in c["trig"]]
        if not rows:
            res[k] = {"n": 0}
            continue
        actual = pd.Series([r[0] for r in rows])
        ctrl = pd.Series([sum(c["curve"].get(m, 0) for c in cases) / len(cases) for _, m in rows])
        diff = actual - ctrl
        res[k] = {"n": len(rows),
                  "actual_mean": round(float(actual.mean()), 3),
                  "control_mean": round(float(ctrl.mean()), 3),
                  "diff": round(float(diff.mean()), 3),
                  "diff_t": round(float(diff.mean() / (diff.std(ddof=1) / max(1, len(diff) ** 0.5))), 2),
                  "win_actual": round(100 * float((actual > 0).mean()), 1),
                  "win_control": round(100 * float((ctrl > 0).mean()), 1)}
    for k, v in res.items():
        print(k, v)
    json.dump({"generated": pd.Timestamp.now().isoformat(timespec="seconds"),
               "cases": len(cases), "triggers": res}, io.open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
