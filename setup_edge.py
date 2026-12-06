# -*- coding: utf-8 -*-
"""Setup Edge — 概率頁的唯一生產者。

第一性原理：
  勝率唔係「感覺」，係 P(t10_r > 0) 喺一個**明確定義**嘅樣本上量出嚟。
  所以本檔只做三件事：
    ① 一個出場基準，唯一：t10_r（Jeff Sun：拖 10EMA 至收市跌穿）
    ② 一個分母，唯一：t10_r 有數嘅單（缺失 ≠ 輸）
    ③ 一個判準，寫死：n ≥ MIN_N 且 EV > 0 → 可以做；否則「樣本不足／停」

輸出 data/setup_edge.json：
  {as_of, basis, min_n, total, coverage, rows:[{setup,q,n,win_pct,avg_win,avg_loss,ev,verdict}],
   by_setup:[...], by_q:[...]}
"""
import csv
import io
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TO = r"C:\Users\rain0\trading-os\output"
OUT = os.path.join(HERE, "data", "setup_edge.json")

BASIS = "t10_r"
MIN_N = 30
EV_MIN = 0.10
MAX_ABS_R = 10.0   # 合理性上限：10 日內 >10 ATR 幾乎一定係拆股／ATR 壞值，唔可以當真


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except Exception:                                          # noqa: BLE001
        return None


def _load():
    alerts = []
    p = os.path.join(TO, "edge_audit.csv")
    if os.path.exists(p):
        alerts = list(csv.DictReader(io.open(p, encoding="utf-8")))
    qmap = {}
    hp = os.path.join(TO, "regime_heat_history.jsonl")
    if os.path.exists(hp):
        for ln in io.open(hp, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            try:
                d = json.loads(ln)
                qmap[d["day"]] = d.get("q")
            except Exception:                                  # noqa: BLE001
                continue
    return alerts, qmap


def _stats(vals):
    n = len(vals)
    if not n:
        return None
    wins = [v for v in vals if v > 0]
    losses = [v for v in vals if v <= 0]
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    ev = sum(vals) / n
    return {"n": n,
            "win_pct": round(100 * len(wins) / n, 1),
            "avg_win": round(avg_win, 2),
            "avg_loss": round(avg_loss, 2),
            "ev": round(ev, 3),
            "best": round(max(vals), 2),
            "worst": round(min(vals), 2)}


def _verdict(s):
    if not s:
        return "無樣本"
    if s["n"] < MIN_N:
        return f"樣本不足（{s['n']}/{MIN_N}）"
    if s["ev"] <= 0:
        return "停"
    return "可以做" if s["ev"] >= EV_MIN else "邊際"


def build():
    alerts, qmap = _load()
    total = len(alerts)
    measurable = 0
    cells = defaultdict(list)
    by_setup = defaultdict(list)
    by_q = defaultdict(list)
    dropped = 0
    for a in alerts:
        v = _f(a.get(BASIS))
        if v is None:
            continue
        if abs(v) > MAX_ABS_R:          # 壞值：拆股／ATR 錯；剔走並計數，唔准靜靜當輸
            dropped += 1
            continue
        measurable += 1
        st = (a.get("setup") or "?").strip()
        q = qmap.get(a.get("day") or "", "?")
        cells[(st, q)].append(v)
        by_setup[st].append(v)
        by_q[q].append(v)

    rows = []
    for (st, q), vals in cells.items():
        s = _stats(vals)
        rows.append({"setup": st, "q": q, **(s or {}), "verdict": _verdict(s)})
    rows.sort(key=lambda r: (r["setup"], r["q"]))

    def block(d):
        out = []
        for k, vals in d.items():
            s = _stats(vals)
            out.append({"k": k, **(s or {}), "verdict": _verdict(s)})
        out.sort(key=lambda r: -(r.get("ev") or -9))
        return out

    payload = {
        "as_of": max((a.get("day") or "") for a in alerts) if alerts else None,
        "generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "basis": BASIS,
        "basis_zh": "t10_r：由警報價起，第 10 個交易日收市的 ATR 回報（Jeff Sun 拖 10EMA 基準）",
        "min_n": MIN_N,
        "ev_min": EV_MIN,
        "total": total,
        "measurable": measurable,
        "coverage_pct": round(100 * measurable / total, 1) if total else 0.0,
        "dropped_implausible": dropped,
        "q_days_available": len(qmap),
        "rows": rows,
        "by_setup": block(by_setup),
        "by_q": block(by_q),
    }
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ setup edge：{total} 單｜可量 {measurable}（{payload['coverage_pct']}%）"
          f"｜{len(rows)} 格 → {OUT}")
    return payload


if __name__ == "__main__":
    build()
