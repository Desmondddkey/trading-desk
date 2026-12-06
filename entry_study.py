# -*- coding: utf-8 -*-
"""
進場觸發研究（1 分鐘數據）
三個候選入場，同一個池、同一日、同一把尺（ATR14）比較：

  ① RVOL   開市後 RVOL 達門檻（指南分級）＋ 價格企 5 分鐘 ORH 之上
  ② PIV30  30 分鐘 K 線（09:30–09:59）收綠，之後 1 分鐘收市升穿該 K 高位
  ③ MACD   1 分鐘 MACD(6,20,9) 柱由負轉正（第一支綠柱）
  基準    09:35 收市買（乜都唔等）

每單量：entry、MFE、MAE、收市價，全部換成 ATR14 倍數 ＋ %。
資料限制：yfinance 1m 只有 8 個交易日 → 樣本細，只作方向參考，唔可以當 edge。
"""
import io
import json
import os
import sys

import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "entry_study.json")
CACHE = os.path.join(HERE, "cache", "entry_study")

# RVOL 指南（分鐘 → 佔 50 日平均日量的比例）
GUIDE = [(5, 0.20), (15, 0.30), (30, 0.50), (60, 0.75), (120, 1.00)]


def thresh(mins):
    if mins <= GUIDE[0][0]:
        return GUIDE[0][1]
    for (m0, v0), (m1, v1) in zip(GUIDE, GUIDE[1:]):
        if m0 <= mins <= m1:
            return v0 + (v1 - v0) * (mins - m0) / (m1 - m0)
    return GUIDE[-1][1]


def universe(n=60):
    p = os.path.join(HERE, "data", "screener.json")
    d = json.load(io.open(p, encoding="utf-8"))
    rows = [r for r in d["rows"] if (r.get("rs") or 0) >= 70 and r.get("t")]
    rows.sort(key=lambda r: -(r.get("rs") or 0))
    return [r["t"] for r in rows[:n]], d.get("as_of")


def daily_atr(tks):
    d = yf.download(tks, period="6mo", interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=True)
    out = {}
    for t in tks:
        try:
            f = d[t] if isinstance(d.columns, pd.MultiIndex) else d
            f = f.dropna()
            if len(f) < 20:
                continue
            tr = pd.concat([f["High"] - f["Low"],
                            (f["High"] - f["Close"].shift()).abs(),
                            (f["Low"] - f["Close"].shift()).abs()], axis=1).max(axis=1)
            out[t] = {"atr": float(tr.rolling(14).mean().iloc[-1]),
                      "adv": float(f["Volume"].tail(50).mean()),
                      "last": float(f["Close"].iloc[-1])}
        except Exception:                                     # noqa: BLE001
            continue
    return out


def minute_data(tks):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "m1.pkl")
    if os.path.exists(p) and (pd.Timestamp.now() - pd.Timestamp(os.path.getmtime(p), unit="s")).total_seconds() < 3600:
        return pd.read_pickle(p)
    d = yf.download(tks, period="8d", interval="1m", group_by="ticker",
                    auto_adjust=True, progress=False, threads=True, prepost=False)
    d.to_pickle(p)
    return d


def series_one(df, adv, atr):
    """回傳該日每分鐘的特徵，並找出三個觸發嘅第一刻。"""
    df = df.dropna(subset=["Close", "Volume"])
    if len(df) < 60:
        return None
    idx = df.index.tz_convert("America/New_York") if df.index.tz else df.index
    df = df.copy()
    df.index = idx
    day = df.index[-1].date()
    df = df[df.index.date == day]
    if len(df) < 60:
        return None

    o = df.index[0]
    mins = ((df.index - o).total_seconds() / 60).astype(int)
    cum = df["Volume"].cumsum() / max(adv, 1)
    px = df["Close"].astype(float)

    # 5 分鐘 ORH
    first5 = df[mins < 5]
    if not len(first5):
        return None
    orh = float(first5["High"].max())

    # 30 分鐘 K
    b30 = df[mins < 30]
    piv_ok = len(b30) >= 25 and float(b30["Close"].iloc[-1]) > float(b30["Open"].iloc[0])
    h30 = float(b30["High"].max()) if len(b30) else None

    # MACD(6,20,9) on 1m close
    e6 = px.ewm(span=6, adjust=False).mean()
    e20 = px.ewm(span=20, adjust=False).mean()
    macd = e6 - e20
    sig = macd.ewm(span=9, adjust=False).mean()
    hist = macd - sig

    def entry_rvol():
        for i in range(len(df)):
            m = int(mins[i])
            if m < 5:
                continue
            if cum.iloc[i] >= thresh(m) and float(px.iloc[i]) > orh:
                return i
        return None

    def entry_piv():
        for i in range(len(df)):
            if int(mins[i]) < 30:
                continue
            if piv_ok and float(px.iloc[i]) > h30:
                return i
        return None

    def entry_macd():
        for i in range(2, len(df)):
            if int(mins[i]) < 35:
                continue
            if hist.iloc[i] > 0 >= hist.iloc[i - 1]:
                return i
        return None

    def entry_base():
        for i in range(len(df)):
            if int(mins[i]) >= 5:
                return i
        return None

    res = {}
    for name, fn in (("rvol", entry_rvol), ("piv30", entry_piv),
                     ("macd", entry_macd), ("base", entry_base)):
        i = fn()
        if i is None:
            res[name] = None
            continue
        p0 = float(px.iloc[i])
        rest = df.iloc[i + 1:]
        if len(rest) < 10:
            res[name] = None
            continue
        mfe = (float(rest["High"].max()) - p0) / atr
        mae = (p0 - float(rest["Low"].min())) / atr
        close_r = (float(df["Close"].iloc[-1]) - p0) / atr
        res[name] = {"min": int(mins[i]), "px": round(p0, 2),
                     "mfe": round(mfe, 3), "mae": round(mae, 3),
                     "close": round(close_r, 3),
                     "ret": round((float(df["Close"].iloc[-1]) / p0 - 1) * 100, 2)}
    return {"day": str(day), "orh": round(orh, 2), "piv_green": bool(piv_ok), "r": res}


def agg(rows, key):
    v = [r["r"][key] for r in rows if r.get("r", {}).get(key)]
    if not v:
        return {"n": 0}
    mfe = pd.Series([x["mfe"] for x in v])
    mae = pd.Series([x["mae"] for x in v])
    cl = pd.Series([x["close"] for x in v])
    ret = pd.Series([x["ret"] for x in v])
    return {"n": len(v),
            "mfe_med": round(float(mfe.median()), 3),
            "mae_med": round(float(mae.median()), 3),
            "close_mean": round(float(cl.mean()), 3),
            "ret_mean_pct": round(float(ret.mean()), 2),
            "win_pct": round(100 * float((ret > 0).mean()), 1),
            "mfe_ge_05": round(100 * float((mfe >= 0.5).mean()), 1),
            "mfe_ge_1": round(100 * float((mfe >= 1.0).mean()), 1),
            "wins_med": round(float(ret[ret > 0].median()), 2) if (ret > 0).any() else None,
            "loss_med": round(float(ret[ret <= 0].median()), 2) if (ret <= 0).any() else None}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    tks, as_of = universe(n)
    print(f"池 {len(tks)} 隻（RS 最高）｜Scan 數據日 {as_of}")
    info = daily_atr(tks)
    tks = [t for t in tks if t in info]
    print(f"有日線 ATR／ADV：{len(tks)} 隻")
    m1 = minute_data(tks)
    rows = []
    for t in tks:
        try:
            f = m1[t] if isinstance(m1.columns, pd.MultiIndex) else m1
        except Exception:                                     # noqa: BLE001
            continue
        if f is None or f.empty:
            continue
        f = f.dropna(subset=["Open", "High", "Low", "Close"], how="all")
        if f.empty:
            continue
        idx = f.index.tz_convert("America/New_York") if f.index.tz else f.index
        for day in sorted({d for d in idx.date}):
            sub = f[idx.date == day]
            if len(sub) < 60:
                continue
            r = series_one(sub, info[t]["adv"], info[t]["atr"])
            if r:
                r["t"] = t
                rows.append(r)
    print(f"樣本：{len(rows)} 個 (股票×交易日)")
    res = {k: agg(rows, k) for k in ("base", "rvol", "piv30", "macd")}
    for k, v in res.items():
        print(f"{k:6s} n={v.get('n',0):4d}  MFE中位 {v.get('mfe_med')} ATR  "
              f"MAE中位 {v.get('mae_med')} 收市 {v.get('close_mean')} ATR  "
              f"勝率 {v.get('win_pct')}%  ≥0.5ATR {v.get('mfe_ge_05')}%  ≥1ATR {v.get('mfe_ge_1')}%")
    payload = {"generated": pd.Timestamp.now().isoformat(timespec="seconds"),
               "as_of": as_of, "pool_n": len(tks), "samples": len(rows),
               "triggers": res,
               "note": "1m 只有 8 個交易日；MFE/MAE/close 全部以 ATR14 為單位，之後同一根 bar 起計。"}
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("→", OUT)


if __name__ == "__main__":
    main()
