"""guru_scans.py — 九個「Guru」掃描（自建，跟 Qullamaggie / Minervini / Stockbee / O'Neil 公開定義近似）。

輸出 data/guru_scans.json：
{"as_of": "...", "pool": 549, "buckets": [{"key","name","note","items":[{"t","px","chg","ext","rs","stage"}]}]}
註：所有門檻都係近似，頁面必須寫「自建、非原作者原掃描」。
"""
from __future__ import annotations

import io
import json
import os
import pickle

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(HERE, "data", "screener.json")
PKL = os.path.join(HERE, "data", "screener_ohlc.pkl")
OUT = os.path.join(HERE, "data", "guru_scans.json")
MAXN = 30


def _hve():
    """Highest Volume Edge：今日成交量 = 過去 250 日最大（或 ≥2× 50 日均量）。"""
    try:
        d = pickle.load(io.open(PKL, "rb"))
    except Exception:                                            # noqa: BLE001
        return set()
    out = set()
    for t, df in d.items():
        if df is None or len(df) < 60 or "Volume" not in df:
            continue
        v = df["Volume"].dropna()
        if len(v) < 60:
            continue
        last = v.iloc[-1]
        prev = v.iloc[:-1]
        if last <= 0:
            continue
        mx = prev.tail(250).max()
        avg = prev.tail(50).mean()
        if last >= mx or (avg > 0 and last >= 2.0 * avg):
            out.add(t)
    return out


def _b(key, name, note, items, extra=None):
    items = sorted(items, key=lambda r: -(r.get("chg") or -99))[:MAXN]
    return {"key": key, "name": name, "note": note, "n": len(items), "items": items}


def main():
    doc = json.load(io.open(SCR, encoding="utf-8"))
    rows = doc.get("rows") or []
    asof = doc.get("as_of")
    hve = _hve()

    def it(r):
        return {"t": r["t"], "px": r.get("close"), "chg": r.get("chg1d"),
                "ext": r.get("atrx"), "rs": r.get("rs"), "stage": r.get("stage"),
                "dv": r.get("dvol_m"), "atr": r.get("atr_pct")}

    def ok(r):
        return r.get("_ohlc") and r.get("chg1d") is not None

    qull = [it(r) for r in rows if ok(r)
            and (r.get("d52w") or -99) >= -8
            and (r.get("atrx") is not None and 0 <= r["atrx"] <= 4)
            and (r.get("dvol_m") or 0) >= 20
            and (r.get("dist_pivot") is not None and -3 <= r["dist_pivot"] <= 10)]
    minv = [it(r) for r in rows if ok(r)
            and r.get("above50") == 1 and r.get("above200") == 1
            and r.get("ma50_up") == 1
            and (r.get("d52w") or -99) >= -25
            and (r.get("rs") or 0) >= 70
            and r.get("close") and r.get("ema21") and r["close"] > r["ema21"]]
    mov9 = [it(r) for r in rows if ok(r) and (r.get("dvol_m") or 0) >= 9
            and (r.get("chg1d") or 0) >= 4]
    d4 = [it(r) for r in rows if ok(r) and (r.get("dvol_m") or 0) >= 20
          and (r.get("chg1d") or 0) >= 4]
    w20 = [it(r) for r in rows if ok(r)
           and ((r.get("perf") or {}).get("1w") or -99) >= 20
           and (r.get("dvol_m") or 0) >= 20]
    onil = [it(r) for r in rows if ok(r) and (r.get("rs") or 0) >= 85
            and (r.get("d52w") or -99) >= -15 and r.get("above50") == 1
            and r.get("above200") == 1
            and ((r.get("perf") or {}).get("1y") or -99) >= 25]
    tml = [it(r) for r in rows if ok(r) and (r.get("dvol_m") or 0) >= 30
           and (r.get("rs") or 0) >= 80
           and ((r.get("perf") or {}).get("6m") or -99) >= 20]
    c97 = [it(r) for r in rows if ok(r) and (r.get("rs") or 0) >= 97]
    hv = [it(r) for r in rows if ok(r) and r["t"] in hve]

    buckets = [
        _b("qull", "Qullamaggie", "距52高 ≥ −8%、EXT 0–4 ATR、距 pivot −3~+10%、$20M+", qull),
        _b("minv", "Minervini", "站上 50/200 日線、50 日線向上、距52高 ≥ −25%、RS ≥ 70、收 > 21EMA", minv),
        _b("m9", "9M Movers", "$9M+ 成交額、單日 +4%", mov9),
        _b("d4", "4% Daily", "$20M+ 成交額、單日 +4%", d4),
        _b("w20", "20% Weekly", "一週 +20%、$20M+ 成交額", w20),
        _b("oneil", "O'Neil", "RS ≥ 85、站上 50/200 日線、距52高 ≥ −15%、1 年 +25%", onil),
        _b("tml", "Liquid Growth (TML)", "$30M+ 成交額、RS ≥ 80、6 個月 +20%", tml),
        _b("c97", "97 Club", "RS ≥ 97", c97),
        _b("hve", "Highest Volume", "今日量 ≥ 過去 250 日最大 或 ≥ 2× 50 日均量", hv),
    ]
    out = {"as_of": asof, "pool": len(rows), "buckets": buckets}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))
    print("✓ guru_scans：" + asof + "｜" + "｜".join(f"{b['name']} {b['n']}" for b in buckets))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
