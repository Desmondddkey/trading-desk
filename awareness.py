"""Situational Awareness 完整版數據（研究用途、只供人手覆核，不接任何交易通道）。

參照 Alex Desjardins evening lag report 嘅五張卡＋大圖，但所有數字都係自建定義：
  RISK  距 5/10/21/63 日 SMA、流動性(IWM)、廣度強度(%>20MA)、成長領導(QQQ/SPY)、
        信用(HYG/IEF)、波動(VIX)
  DAILY / WEEKLY  距 10 日／10 週線（%）＋ 一年分佈直方圖 ＋ 一年最高／最低
  STRUCTURE   swing pivot 序列 → HH/HL/LH/LL
  BREADTH   %>20MA 現值 ＋ 5/10/21 日變化 ＋ sparkline
輸出 data/awareness.json
"""
from __future__ import annotations

import io
import json
import os
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "awareness.json")
WALL = os.path.join(HERE, "data", "wall_series.json")
TTL = 6 * 3600


def _yf(sym, period="2y"):
    import yfinance as yf
    d = yf.download(sym, period=period, interval="1d", progress=False, auto_adjust=True)
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = [c[0] for c in d.columns]
    return d.dropna()


def _slope_pct(s, n=5):
    if len(s) < n + 1:
        return None
    return round(float((s.iloc[-1] / s.iloc[-1 - n] - 1) * 100), 2)


def _swings(df, k=5, look=130):
    h = df["High"].values[-look:]
    l = df["Low"].values[-look:]
    out = []
    for i in range(k, len(h) - k):
        if h[i] == max(h[i - k:i + k + 1]):
            out.append(("H", i, float(h[i])))
        elif l[i] == min(l[i - k:i + k + 1]):
            out.append(("L", i, float(l[i])))
    out.sort(key=lambda x: x[1])
    return out[-6:]


def _struct(piv):
    seq = []
    prevH = prevL = None
    for kind, i, p in piv:
        if kind == "H":
            seq.append("HH" if prevH is not None and p > prevH else ("LH" if prevH is not None else "H"))
            prevH = p
        else:
            seq.append("HL" if prevL is not None and p > prevL else ("LL" if prevL is not None else "L"))
            prevL = p
    return seq


def _hist(vals, cur, lo, hi, bins=26):
    import math
    step = (hi - lo) / bins
    cnt = [0] * bins
    for v in vals:
        if v is None or v != v:
            continue
        b = int((v - lo) / step)
        b = 0 if b < 0 else (bins - 1 if b >= bins else b)
        cnt[b] += 1
    return {"lo": round(lo, 2), "hi": round(hi, 2), "step": round(step, 3),
            "cnt": cnt, "cur": round(cur, 2), "max": max(cnt) if cnt else 0,
            "cur_bin": 0 if step == 0 else min(bins - 1, max(0, int((cur - lo) / step)))}


def _breadth_from_wall():
    """用 wall_series（45 根日線 × 530 隻）計 %>20MA 序列（最後 ~26 點）。"""
    try:
        d = json.load(io.open(WALL, encoding="utf-8"))
        tk = d["tickers"]
        closes = {}
        for t, r in tk.items():
            k = r.get("k") or ""
            try:
                grp = [g.split(",") for g in k.split(";")]
                cl = [float(g[2]) for g in grp if len(g) >= 3]
            except Exception:                                    # noqa: BLE001
                continue
            if len(cl) >= 45:
                closes[t] = cl[-45:]
        if len(closes) < 100:
            return None
        n = min(len(v) for v in closes.values())
        series = []
        for i in range(19, n):
            above = tot = 0
            for cl in closes.values():
                win = cl[i - 19:i + 1]
                ma = sum(win) / 20
                if win[-1] > ma:
                    above += 1
                tot += 1
            series.append(round(above / tot * 100, 1) if tot else None)
        return {"n": len(closes), "series": series[-26:]}
    except Exception:                                            # noqa: BLE001
        return None


def build(force=False):
    if not force and os.path.exists(OUT) and time.time() - os.path.getmtime(OUT) < TTL:
        return json.load(io.open(OUT, encoding="utf-8"))

    q = _yf("QQQ")
    c = q["Close"]
    sma = {n: c.rolling(n).mean() for n in (5, 10, 21, 50, 63)}

    def gap(n):
        return round(float((c.iloc[-1] / sma[n].iloc[-1] - 1) * 100), 2)

    ext10 = (c / sma[10] - 1) * 100
    hist = _hist(ext10.iloc[-250:].tolist(), float(ext10.iloc[-1]),
                 round(float(ext10.iloc[-250:].min()), 2), round(float(ext10.iloc[-250:].max()), 2))

    rng = (q["High"].rolling(10).max() - q["Low"].rolling(10).min()) / c * 100
    tight_pct = round(float((rng.iloc[-250:] < rng.iloc[-1]).mean() * 100))

    wk = c.resample("W-FRI").last().dropna()
    w10 = wk.rolling(10).mean()
    wext = (wk / w10 - 1) * 100
    whist = _hist(wext.iloc[-104:].tolist(), float(wext.iloc[-1]),
                  round(float(wext.iloc[-104:].min()), 2), round(float(wext.iloc[-104:].max()), 2), bins=20)

    piv = _swings(q)
    seq = _struct(piv)
    last_h = next((p for k, i, p in reversed(piv) if k == "H"), None)
    last_l = next((p for k, i, p in reversed(piv) if k == "L"), None)

    # 領導／流動性／信用／波動
    def trend(sym, ma=10):
        try:
            d = _yf(sym, "1y")["Close"]
            m = d.rolling(ma).mean()
            return {"gap": round(float((d.iloc[-1] / m.iloc[-1] - 1) * 100), 2),
                    "slope": _slope_pct(m, 5), "spark": [round(float(x), 2) for x in d.iloc[-20:]]}
        except Exception:                                        # noqa: BLE001
            return None

    def ratio_trend(a, b, ma=20):
        try:
            da = _yf(a, "1y")["Close"]
            db = _yf(b, "1y")["Close"]
            j = da.index.intersection(db.index)
            r = da.loc[j] / db.loc[j]
            m = r.rolling(ma).mean()
            return {"gap": round(float((r.iloc[-1] / m.iloc[-1] - 1) * 100), 2),
                    "slope": _slope_pct(m, 5), "spark": [round(float(x), 4) for x in r.iloc[-20:]]}
        except Exception:                                        # noqa: BLE001
            return None

    liq = trend("IWM", 10)
    growth = ratio_trend("QQQ", "SPY", 20)
    credit = ratio_trend("HYG", "IEF", 20)
    vol = trend("^VIX", 10)

    br = _breadth_from_wall()
    bnow = b5 = b10 = b21 = None
    if br and len(br["series"]) >= 22:
        s = [x for x in br["series"] if x is not None]
        bnow = s[-1]
        b5 = round(s[-1] - s[-6], 1)
        b10 = round(s[-1] - s[-11], 1)
        b21 = round(s[-1] - s[-22], 1)

    # 週線條帶：日線／週線／系統／週期
    strips = {"daily": [], "weekly": [], "system": [], "cycle": []}
    wq = c.resample("W-FRI").last().dropna()
    w10s = wq.rolling(10).mean()
    w50s = wq.rolling(50).mean()
    last_n = min(len(wq), 52)
    for i in range(len(wq) - last_n, len(wq)):
        d_ok = bool(c.iloc[-1] > sma[10].iloc[-1]) if False else None
        wk_ok = bool(wq.iloc[i] > w10s.iloc[i]) if w10s.iloc[i] == w10s.iloc[i] else None
        base = c[c.index <= wq.index[i]]
        d_ok = bool(base.iloc[-1] > base.rolling(10).mean().iloc[-1]) if len(base) > 10 else None
        cyc = bool(wq.iloc[i] > w50s.iloc[i]) if w50s.iloc[i] == w50s.iloc[i] else None
        strips["daily"].append(d_ok)
        strips["weekly"].append(wk_ok)
        strips["system"].append(bool(d_ok and wk_ok) if d_ok is not None and wk_ok is not None else None)
        strips["cycle"].append(cyc)

    step = max(1, len(c) // 110)
    idx = list(range(len(c) - 252, len(c), step)) if len(c) > 252 else list(range(0, len(c), step))
    e21 = c.ewm(span=21, adjust=False).mean()

    out = {
        "as_of": str(c.index[-1].date()),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "risk": {"g5": gap(5), "g10": gap(10), "g21": gap(21), "g63": gap(63),
                 "liq": liq, "growth": growth, "credit": credit, "vol": vol,
                 "breadth": {"now": bnow, "d5": b5, "d10": b10, "d21": b21, "n": (br or {}).get("n"),
                             "series": (br or {}).get("series")}},
        "daily": {"gap": gap(10), "hist": hist, "tight_pct": tight_pct},
        "weekly": {"gap": round(float(wext.iloc[-1]), 2), "hist": whist},
        "structure": {"seq": seq, "pivots": [{"k": k, "p": round(p, 2)} for k, i, p in piv],
                      "last_hi": last_h and round(last_h, 2), "last_lo": last_l and round(last_l, 2)},
        "stats": {"today": round(float(q["Close"].iloc[-1] / q["Close"].iloc[-2] - 1) * 100, 3),
                  "d5": round(float(c.iloc[-1] / c.iloc[-6] - 1) * 100, 2),
                  "d10": gap(10), "d15": round(float(c.iloc[-1] / c.iloc[-16] - 1) * 100, 2),
                  "from52w": round(float(c.iloc[-1] / q["High"].iloc[-252:].max() - 1) * 100, 2)},
        "series": {"d": [str(c.index[i].date()) for i in idx],
                   "px": [round(float(c.iloc[i]), 2) for i in idx],
                   "e21": [round(float(e21.iloc[i]), 2) for i in idx],
                   "s50": [round(float(sma[50].iloc[i]), 2) if sma[50].iloc[i] == sma[50].iloc[i] else None for i in idx],
                   "wlab": [str(wq.index[i].date()) for i in range(len(wq) - last_n, len(wq))]},
        "strips": strips,
        "ext": {"d": [str(c.index[i].date()) for i in idx],
                "v": [round(float(ext10.iloc[i]), 2) for i in idx]},
    }
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ awareness：{out['as_of']}｜10MA {out['daily']['gap']:+.2f}%｜"
          f"10W {out['weekly']['gap']:+.2f}%｜結構 {''.join(seq[-2:])}｜廣度 {bnow}%")
    return out


if __name__ == "__main__":
    build("--force" in __import__("sys").argv)
