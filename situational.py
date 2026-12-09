"""Alex 式 Situational Awareness（研究用途、只供人手覆核，不接任何交易通道）。

輸出 data/situational.json：
  risk        風險燈（RISK ON / 中性 / RISK OFF）＋ 五個讀數
  daily       距 10 日線（%）＋ 2 年百分位（衡量「延伸」程度）
  weekly      距 10 週線（%）＋ 百分位
  structure   最近兩個 swing high / low → HH / HL / LH / LL
  series      QQQ 一年收市、EMA21、SMA50（畫圖用，每 3 日抽一點）
自建定義，唔係 Levelup / Alex 原指標。
"""
from __future__ import annotations

import io
import json
import os
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "situational.json")
TTL = 6 * 3600


def _pct(series, n, kind="sma"):
    m = series.rolling(n).mean() if kind == "sma" else series.ewm(span=n, adjust=False).mean()
    return (series.iloc[-1] / m.iloc[-1] - 1) * 100, m


def _rank(vals, x):
    s = pd.Series(vals).dropna()
    if not len(s):
        return None
    return round(float((s < x).mean() * 100))


def _swings(h, l, k=3):
    hi, lo = [], []
    for i in range(k, len(h) - k):
        if h[i] == max(h[i - k:i + k + 1]):
            hi.append((i, h[i]))
        if l[i] == min(l[i - k:i + k + 1]):
            lo.append((i, l[i]))
    return hi[-2:], lo[-2:]


def build(force=False):
    if not force and os.path.exists(OUT):
        if time.time() - os.path.getmtime(OUT) < TTL:
            return json.load(io.open(OUT, encoding="utf-8"))

    import yfinance as yf
    df = yf.download("QQQ", period="2y", interval="1d", progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    df = df.dropna()
    if len(df) < 260:
        raise SystemExit("QQQ 數據不足")

    c = df["Close"]
    g5, _ = _pct(c, 5)
    g10, m10 = _pct(c, 10)
    g21, _ = _pct(c, 21)
    g63, _ = _pct(c, 63)
    ext_hist = ((c / m10) - 1) * 100
    d_rank = _rank(ext_hist.iloc[-504:], ext_hist.iloc[-1])

    wk = c.resample("W-FRI").last().dropna()
    w10 = wk.rolling(10).mean()
    wgap = ((wk / w10) - 1) * 100
    w_rank = _rank(wgap.iloc[-104:], wgap.iloc[-1])

    hi, lo = _swings(list(df["High"].values), list(df["Low"].values))
    st = {"hh": None, "hl": None, "label": "—"}
    try:
        (i1, p1), (i2, p2) = hi
        (j1, q1), (j2, q2) = lo
        st["hh"] = bool(p2 > p1)
        st["hl"] = bool(q2 > q1)
        st["label"] = ("HH/HL" if st["hh"] and st["hl"] else
                       "LH/LL" if not st["hh"] and not st["hl"] else
                       "HH/LL" if st["hh"] else "LH/HL")
        st["last_hi"] = round(p2, 2)
        st["last_lo"] = round(q2, 2)
    except Exception:                                            # noqa: BLE001
        pass

    vix = None
    try:
        v = yf.download("^VIX", period="3mo", interval="1d", progress=False, auto_adjust=True)
        if isinstance(v.columns, pd.MultiIndex):
            v.columns = [c2[0] for c2 in v.columns]
        vix = round(float(v["Close"].dropna().iloc[-1]), 2)
    except Exception:                                            # noqa: BLE001
        pass

    # 廣度：用 market_conditions 已有數字，讀唔到就 None（缺 ≠ 0）
    b50 = b20 = None
    try:
        mc = json.load(io.open(os.path.join(HERE, "data", "market_conditions.json"), encoding="utf-8"))
        br = mc.get("breadth") or {}
        b20 = br.get("above20") or br.get("pct_above_20")
        b50 = br.get("above50") or br.get("pct_above_50")
    except Exception:                                            # noqa: BLE001
        pass

    score = 0
    score += 1 if g21 > 0 else -1
    score += 1 if g63 > 0 else -1
    score += 1 if wk.iloc[-1] > w10.iloc[-1] else -1
    if b50 is not None:
        score += 1 if b50 >= 50 else -1
    if vix is not None:
        score += 1 if vix < 20 else -1
    risk = "RISK OFF" if score <= -3 else ("RISK ON" if score >= 3 else "中性")

    lim = min(len(c), 252)
    step = max(1, lim // 84)
    idx = list(range(len(c) - lim, len(c), step))
    e21 = c.ewm(span=21, adjust=False).mean()
    s50 = c.rolling(50).mean()

    out = {
        "as_of": str(df.index[-1].date()),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "risk": {"label": risk, "score": score,
                 "g5": round(g5, 2), "g10": round(g10, 2),
                 "g21": round(g21, 2), "g63": round(g63, 2),
                 "breadth50": b50, "breadth20": b20, "vix": vix},
        "daily": {"gap": round(g10, 2), "rank": d_rank},
        "weekly": {"gap": round(float(wgap.iloc[-1]), 2), "rank": w_rank},
        "structure": st,
        "series": {"d": [str(c.index[i].date()) for i in idx],
                   "px": [round(float(c.iloc[i]), 2) for i in idx],
                   "e21": [round(float(e21.iloc[i]), 2) for i in idx],
                   "s50": [round(float(s50.iloc[i]), 2) if s50.iloc[i] == s50.iloc[i] else None for i in idx]},
    }
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ situational：{risk}（score {score}）｜10MA {g10:+.2f}%｜"
          f"10W {float(wgap.iloc[-1]):+.2f}%｜結構 {st['label']}")
    return out


if __name__ == "__main__":
    build("--force" in __import__("sys").argv)
