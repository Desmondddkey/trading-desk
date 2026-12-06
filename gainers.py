# -*- coding: utf-8 -*-
"""gainers.py — 全美股 Top 250 升幅（每日更新），供 Scan 的「Gainers 250」preset 用。

同 movers.py 同一條 TradingView 查詢，只係 limit 250 同唔要新聞。
有 RS／EXT／TIGHT／距52 就由 data/screener.json 補；唔喺池就留 None（顯示 —），
唔准填 0，因為 0 係一個值，None 係「未量度」。
"""
import io
import json
import os
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "gainers250.json")
SCREENER = os.path.join(HERE, "data", "screener.json")
TOP_N = 250
MIN_PRICE = 3.0
MIN_DVOL = 20e6


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def fetch():
    from tradingview_screener import Query, col
    cols = ["name", "description", "close", "change", "volume", "average_volume_30d_calc",
            "sector", "industry", "type"]
    q = (Query().set_markets("america").select(*cols)
         .where(col("type") == "stock", col("close") > MIN_PRICE)
         .order_by("change", ascending=False).limit(1500))
    _, df = q.get_scanner_data()
    out = []
    for _, r in df.iterrows():
        px, chg = _num(r.get("close")), _num(r.get("change"))
        av = _num(r.get("average_volume_30d_calc"))
        if px is None or chg is None or not av:
            continue
        dvol = px * av
        if dvol < MIN_DVOL:
            continue
        out.append({"t": str(r.get("ticker") or "").split(":")[-1],
                    "name": str(r.get("description") or ""),
                    "px": round(px, 2), "chg": round(chg, 2),
                    "dvol_m": round(dvol / 1e6),
                    "industry": r.get("industry") or r.get("sector") or "—"})
        if len(out) >= TOP_N:
            break
    return out


def main():
    rows = fetch()
    pool = {}
    if os.path.exists(SCREENER):
        d = json.load(io.open(SCREENER, encoding="utf-8"))
        for r in d.get("rows") or []:
            pool[r["t"]] = {"rs": r.get("rs"), "ax": r.get("atrx"),
                            "tg": r.get("tight"), "d52": r.get("d52w")}
    for r in rows:
        m = pool.get(r["t"]) or {}
        r["rs"] = m.get("rs")
        r["ax"] = m.get("ax")
        r["tg"] = m.get("tg")
        r["d52"] = m.get("d52")
        r["inpool"] = bool(m)
    payload = {"generated": datetime.now().isoformat(timespec="seconds"),
               "n": len(rows), "rows": rows,
               "basis": "TradingView america stocks, close>3, 30d 平均成交額 ≥ $20M, 按 1 日變動排序"}
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"✓ gainers250：{len(rows)} 隻（池內 {sum(1 for r in rows if r['inpool'])}）→ {OUT}")


if __name__ == "__main__":
    main()
