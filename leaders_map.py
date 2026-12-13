"""Leaders 位置圖（研究用途、只供人手覆核，不接任何交易通道）。

座標定義（全部 ATR 單位，自建、非 Levelup 原指標）：
  X = (收市 − 日線 EMA21) / ATR14        負 = 21 日線之下，正 = 之上
  Y = (收市 − 週線 EMA10) / ATR14        週線延伸（0–4 屬健康上升段）
分區：
  Actionable   X ∈ [−0.5, +1] ∧ Y ∈ [0, 4]     貼住 21 日線、週線仍向上
  On Strength  X > +1 ∧ Y ≤ 4                  已離開 21 日線但仍未過熱
  On Weakness  X < −0.5                         21 日線之下
  Not Yet      其餘（包括週線延伸 > 4 = 過熱）
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BARS = os.path.join(HERE, "data", "stock_bars.json")
SCR = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "leaders_map.json")


def _atr(h, l, c, n=14):
    tr = []
    for i in range(1, len(c)):
        tr.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    if len(tr) < n:
        return None
    return sum(tr[-n:]) / n


def _wema(c, d, span=10):
    """由日線砌週線收市，再算 span 週 EMA。"""
    wk, cur, last = [], [], None
    for i, day in enumerate(d):
        y, w, _ = __import__("datetime").date.fromisoformat(day).isocalendar()
        key = (y, w)
        if last is None:
            last = key
        if key != last:
            wk.append(cur[-1])
            cur = []
            last = key
        cur.append(c[i])
    if cur:
        wk.append(cur[-1])
    if len(wk) < span + 1:
        return None
    k = 2 / (span + 1)
    e = sum(wk[:span]) / span
    for v in wk[span:]:
        e = v * k + e * (1 - k)
    return e


def _bars_from_pkl():
    """由 data/screener_ohlc.pkl 造 bars（c/h/l/d/e21），補 stock_bars.json 停更。"""
    import pickle
    import pandas as pd
    d = pickle.load(io.open(os.path.join(HERE, "data", "screener_ohlc.pkl"), "rb"))
    out = {}
    for t, df in d.items():
        if df is None or len(df) < 120:
            continue
        df = df.dropna(subset=["Close"])
        c = df["Close"]
        e21 = c.ewm(span=21, adjust=False).mean()
        out[t] = {"c": [round(float(v), 4) for v in c],
                  "h": [round(float(v), 4) for v in df["High"]],
                  "l": [round(float(v), 4) for v in df["Low"]],
                  "d": [pd.Timestamp(i).strftime("%Y-%m-%d") for i in c.index],
                  "e21": [round(float(v), 4) for v in e21]}
    asof = max((v["d"][-1] for v in out.values()), default=None)
    return {"as_of": asof, "tickers": out}


def build():
    _bdoc = json.load(io.open(BARS, encoding="utf-8")) if os.path.exists(BARS) else {}
    bars = _bdoc.get("tickers") or {}
    try:
        import pickle
        _pk = pickle.load(io.open(os.path.join(HERE, "data", "screener_ohlc.pkl"), "rb"))
        _last = max((df.index[-1] for df in _pk.values() if df is not None and len(df)),
                    default=None)
        _new = _last.strftime("%Y-%m-%d") if _last is not None else None
        if not bars or (_new and (_bdoc.get("as_of") or "") < _new):
            _bdoc = _bars_from_pkl()
            bars = _bdoc["tickers"]
            print(f"↻ leaders_map 用 screener_ohlc.pkl 重建 bars（{_bdoc['as_of']}）")
    except Exception as _e:                                      # noqa: BLE001
        print(f"⚠ pkl 重建失敗：{type(_e).__name__}")
    sec, ind = {}, {}
    thr, ind2th = {}, {}
    try:
        import theme_perf as _tp
        for _name, _inds, _tks in _tp.THEMES:
            for _t in _tks:
                thr[_t] = _name
            for _i in _inds:
                ind2th[_i] = _name
    except Exception:                                            # noqa: BLE001
        pass
    try:
        scr = json.load(io.open(SCR, encoding="utf-8"))["rows"]
        sec = {r["t"]: (r.get("sector") or r.get("sec") or "其他") for r in scr}
        ind = {r["t"]: (r.get("industry") or "") for r in scr}
        rmap = {r["t"]: r.get("rs") for r in scr}
    except Exception:                                            # noqa: BLE001
        pass
    rmap = locals().get("rmap") or {}
    pts, drop = [], 0
    _from_pkl = len(bars) > 200          # pkl 全池 → 只留 RS≥80 領導（貼近 DeepVue 規模）
    for t, b in bars.items():
        if _from_pkl and (rmap.get(t) or 0) < 80:
            continue
        try:
            c, h, l, d = b["c"], b["h"], b["l"], b["d"]
            px = c[-1]
            atr = _atr(h, l, c)
            e21 = b["e21"][-1]
            we = _wema(c, d)
            if not atr or not e21 or not we:
                drop += 1
                continue
            x = (px - e21) / atr
            y = (px - we) / atr
            hi52 = max(h)
            d52 = (px / hi52 - 1) * 100 if hi52 else None
            rs_v = rmap.get(t) or 0
            if y > 4:
                z = "hot"
            elif x < -0.5 or y < 0:
                z = "weak"
            elif x <= 1.5 and (rs_v or 0) >= 80:
                z = "action"
            else:
                z = "strength"
            pts.append({"t": t, "x": round(x, 2), "y": round(y, 2),
                        "rs": rmap.get(t),
                        "rsline": (b.get("rs") or [None])[-1],
                        "sec": sec.get(t, "其他"),
                        "theme": thr.get(t) or ind2th.get(ind.get(t, "")) or sec.get(t, "其他"),
                        "z": z,
                        "d52": round(d52, 1) if d52 is not None else None,
                        "px": round(px, 2)})
        except Exception:                                        # noqa: BLE001
            drop += 1
    stats = {k: sum(1 for p in pts if p["z"] == k)
             for k in ("action", "strength", "weak", "hot")}
    out = {"as_of": _bdoc.get("as_of"),
           "n": len(pts), "dropped": drop, "stats": stats, "pts": pts}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    if out.get("as_of"):
        _snap = os.path.join(HERE, "data", "leaders_map_%s.json" % out["as_of"])
        io.open(_snap, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print(f"✓ leaders_map：{len(pts)} 隻（剔 {drop}）｜Actionable {stats['action']}｜"
          f"Strength {stats['strength']}｜Weakness {stats['weak']}｜過熱 {stats['hot']}")
    return out


if __name__ == "__main__":
    build()
