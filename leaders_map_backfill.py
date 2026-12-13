"""leaders_map_backfill.py — 為位置圖造前 N 個交易日快照（畀 ‹ › 用）。

用 data/screener_ohlc.pkl 逐日截斷，重算 X/Y/分類，寫 data/leaders_map_<date>.json。
只補快照，唔改 leaders_map.json（最新一份由 leaders_map.py 負責）。
"""
from __future__ import annotations

import io
import json
import os
import pickle

import leaders_map as lm

HERE = os.path.dirname(os.path.abspath(__file__))
BACKFILL = 10


def main():
    pkl = pickle.load(io.open(os.path.join(HERE, "data", "screener_ohlc.pkl"), "rb"))
    dates = None
    for df in pkl.values():
        if df is not None and len(df):
            dates = df.index
            break
    if dates is None:
        print("✗ 冇 pkl")
        return 1

    try:
        scr = json.load(io.open(os.path.join(HERE, "data", "screener.json"), encoding="utf-8"))["rows"]
        rmap = {r["t"]: r.get("rs") for r in scr}
    except Exception:                                            # noqa: BLE001
        rmap = {}

    made = 0
    for back in range(1, BACKFILL + 1):
        if back >= len(dates):
            break
        cutoff = dates[-1 - back]
        out_pts = []
        for t, df in pkl.items():
            if df is None or len(df) < 60:
                continue
            df = df.dropna(subset=["Close"])
            df = df.loc[:cutoff]
            if len(df) < 60:
                continue
            c = [float(v) for v in df["Close"]]
            h = [float(v) for v in df["High"]]
            l = [float(v) for v in df["Low"]]
            d = [__import__("pandas").Timestamp(i).strftime("%Y-%m-%d") for i in df.index]
            e21 = [float(v) for v in df["Close"].ewm(span=21, adjust=False).mean()]
            atr = lm._atr(h, l, c)
            we = lm._wema(c, d)
            if not atr or not we:
                continue
            px, x = c[-1], None
            x = (px - e21[-1]) / atr
            y = (px - we) / atr
            hi52 = max(h)
            rs_v = rmap.get(t) or 0
            if (rmap.get(t) or 0) < 80:
                continue
            if y > 4:
                z = "hot"
            elif x < -0.5 or y < 0:
                z = "weak"
            elif x <= 1.5 and rs_v >= 80:
                z = "action"
            else:
                z = "strength"
            out_pts.append({"t": t, "x": round(x, 2), "y": round(y, 2),
                            "rs": rmap.get(t), "rsline": None,
                            "sec": "", "theme": "",
                            "z": z, "d52": round((px / hi52 - 1) * 100, 1) if hi52 else None,
                            "px": round(px, 2)})
        # 主題：借用最新一份嘅 theme/sec 對照
        try:
            latest = json.load(io.open(os.path.join(HERE, "data", "leaders_map.json"), encoding="utf-8"))
            meta = {p["t"]: (p.get("theme"), p.get("sec")) for p in latest["pts"]}
            for p in out_pts:
                th, se = meta.get(p["t"], (None, None))
                p["theme"], p["sec"] = th or "其他", se or "其他"
        except Exception:                                        # noqa: BLE001
            pass

        stats = {k: sum(1 for p in out_pts if p["z"] == k)
                 for k in ("action", "strength", "weak", "hot")}
        doc = {"as_of": str(cutoff)[:10], "n": len(out_pts), "dropped": 0,
               "stats": stats, "pts": out_pts}
        fp = os.path.join(HERE, "data", "leaders_map_%s.json" % doc["as_of"])
        io.open(fp, "w", encoding="utf-8").write(json.dumps(doc, ensure_ascii=False))
        made += 1
    print(f"✓ backfill：{made} 個快照")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
