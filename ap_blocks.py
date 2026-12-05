# -*- coding: utf-8 -*-
"""ap_blocks.py — A+ 區塊雷達（每日記錄邊個行業出現 A+）

為咩要有呢個檔（Desmond 2026-12-05）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
「幫我由星期一起記錄邊個區塊出現到 A+，我想將呢個爆發既區做成我既 EDGE，
  並每週六話返比我知。」

第一性原理：A+ 唔會由一個行業孤立出現。當一個行業同時有幾隻 A+，
代表資金正在同一個方向流入 —— 呢個係「區塊爆發」嘅可觀察證據，
而單一隻 A+ 可能只係個別消息。所以要記錄嘅單位係【行業 × 日期】，
唔係個股。

做三件事：
  1. 每日由 data/screener.json 計出 A+（同 budget_gate 同一條式）
  2. 按 industry 分組，append 落 data/ap_blocks.jsonl（同一日重跑會覆寫，唔會重複）
  3. --report 印本週報告（每週六 cron 用）

A+ 定義（唯一一把尺，唔准另寫一套）：
    rs >= 90  AND  0 <= atrx <= 4  AND  d52w >= -10  AND  tight >= 45
"""
from __future__ import annotations

import io
import json
import os
import sys
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SCREENER = os.path.join(HERE, "data", "screener.json")
LEDGER = os.path.join(HERE, "data", "ap_blocks.jsonl")

RS_MIN = 90.0
ATRX_MIN, ATRX_MAX = 0.0, 4.0
D52W_MIN = -10.0
TIGHT_MIN = 45.0
MIN_BLOCK_N = 2          # 一個行業 ≥2 隻 A+ 才算「區塊」；1 隻只係個股

_WD = "一二三四五六日"


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def is_aplus(r: dict) -> bool:
    rs = _num(r.get("rs"))
    ext = _num(r.get("atrx"))
    d52 = _num(r.get("d52w"))
    tg = _num(r.get("tight"))
    if rs is None or ext is None or d52 is None or tg is None:
        return False
    return (rs >= RS_MIN and ATRX_MIN <= ext <= ATRX_MAX
            and d52 >= D52W_MIN and tg >= TIGHT_MIN)


def build_snapshot() -> dict:
    d = json.load(io.open(SCREENER, encoding="utf-8"))
    rows = d.get("rows") or []
    day = (d.get("as_of") or "")[:10]
    blocks: dict[str, dict] = {}
    ap = []
    for r in rows:
        if not is_aplus(r):
            continue
        t = r.get("t")
        ind = r.get("industry") or r.get("sector") or "未分類"
        ap.append(t)
        b = blocks.setdefault(ind, {"n": 0, "t": []})
        b["n"] += 1
        b["t"].append(t)
    for b in blocks.values():
        b["t"].sort()
    return {
        "date": day,
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "universe": len(rows),
        "aplus": len(ap),
        "blocks": dict(sorted(blocks.items(), key=lambda kv: -kv[1]["n"])),
    }


def write_snapshot(snap: dict) -> str:
    lines = []
    if os.path.exists(LEDGER):
        for ln in io.open(LEDGER, encoding="utf-8").read().splitlines():
            if not ln.strip():
                continue
            try:
                if json.loads(ln).get("date") == snap["date"]:
                    continue
            except ValueError:
                continue
            lines.append(ln)
    lines.append(json.dumps(snap, ensure_ascii=False, sort_keys=True))
    lines.sort(key=lambda s: json.loads(s).get("date", ""))
    io.open(LEDGER, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return LEDGER


def load_ledger() -> list[dict]:
    if not os.path.exists(LEDGER):
        return []
    out = []
    for ln in io.open(LEDGER, encoding="utf-8").read().splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return sorted(out, key=lambda x: x.get("date", ""))


def weekly_rows(days: int = 7, lookback_new: int = 20) -> tuple[list[dict], list[str], str]:
    """回傳 (rows, new_blocks, 期間字串)。rows 已排序，可直接寫 Notion。"""
    led = load_ledger()
    if not led:
        return [], [], ""
    win = led[-days:]
    hist = led[:-days][-lookback_new:]
    seen = set()
    for s in hist:
        for ind, b in (s.get("blocks") or {}).items():
            if b.get("n", 0) >= MIN_BLOCK_N:
                seen.add(ind)
    agg: dict[str, dict] = {}
    for s in win:
        for ind, b in (s.get("blocks") or {}).items():
            a = agg.setdefault(ind, {"days": 0, "total": 0, "last_n": 0,
                                     "last_t": [], "first": s.get("date"),
                                     "max_n": 0, "last_date": s.get("date")})
            if b.get("n", 0) >= 1:
                a["days"] += 1
            a["total"] += b.get("n", 0)
            a["max_n"] = max(a["max_n"], b.get("n", 0))
            a["last_n"] = b.get("n", 0)
            a["last_t"] = b.get("t") or []
            a["last_date"] = s.get("date")
            a["first"] = min(a["first"], s.get("date") or a["first"])
    rows = []
    for ind, a in agg.items():
        if a["max_n"] < MIN_BLOCK_N:
            continue
        rows.append({"block": ind, "days": a["days"], "total": a["total"],
                     "last_n": a["last_n"], "tickers": a["last_t"],
                     "date": a["last_date"], "first": a["first"],
                     "new": ind not in seen})
    rows.sort(key=lambda r: (-r["days"], -r["total"], -r["last_n"]))
    span = f"{win[0]['date']}~{win[-1]['date']}" if win else ""
    return rows, [r["block"] for r in rows if r["new"]], span


def weekly_report(days: int = 7, lookback_new: int = 20) -> str:
    """本週每個行業嘅 A+ 出現情況。判準事先寫死，唔准見到數才搬龍門。"""
    led = load_ledger()
    if not led:
        return "（未有 A+ 區塊記錄）"
    win = led[-days:]
    hist = led[:-days][-lookback_new:]
    seen_before = set()
    for s in hist:
        for ind, b in (s.get("blocks") or {}).items():
            if b.get("n", 0) >= MIN_BLOCK_N:
                seen_before.add(ind)

    agg: dict[str, dict] = {}
    for s in win:
        for ind, b in (s.get("blocks") or {}).items():
            a = agg.setdefault(ind, {"days": 0, "total": 0, "last_n": 0,
                                     "last_t": [], "first": s.get("date"),
                                     "max_n": 0})
            if b.get("n", 0) >= 1:
                a["days"] += 1
            a["total"] += b.get("n", 0)
            a["max_n"] = max(a["max_n"], b.get("n", 0))
            a["last_n"] = b.get("n", 0)
            a["last_t"] = b.get("t") or []
            a["first"] = min(a["first"], s.get("date") or a["first"])

    rows = [(ind, a) for ind, a in agg.items() if a["max_n"] >= MIN_BLOCK_N]
    rows.sort(key=lambda kv: (-kv[1]["days"], -kv[1]["total"], -kv[1]["max_n"]))
    new_rows = [x for x in rows if x[0] not in seen_before]

    out = [f"🎯 A+ 區塊雷達　{win[0]['date']} → {win[-1]['date']}"
           f"（{len(win)} 個交易日）",
           f"A+ 總數：{sum(s.get('aplus', 0) for s in win)}｜"
           f"最新一日 {win[-1].get('aplus', 0)} 隻｜宇宙 {win[-1].get('universe', '—')} 隻"]
    if not rows:
        out.append("本週冇任何行業出現 ≥2 隻 A+（= 冇區塊爆發，唔應該加倉）")
        return "\n".join(out)

    out.append("")
    out.append("連續出現（日數 / 累計 A+ / 最新）")
    for ind, a in rows[:10]:
        star = "🆕 " if ind in {x[0] for x in new_rows} else ""
        out.append(f"{star}{ind}｜{a['days']}/{len(win)} 日｜累計 {a['total']}｜"
                   f"最新 {a['last_n']}｜{', '.join(a['last_t'][:6])}")
    if new_rows:
        out.append("")
        out.append(f"本週新出現（之前 {lookback_new} 個交易日冇 ≥{MIN_BLOCK_N} 隻 A+）")
        for ind, a in new_rows[:6]:
            out.append(f"新 {ind}｜{a['days']} 日｜最新 {a['last_n']}｜"
                       f"{', '.join(a['last_t'][:6])}")
    out.append("")
    out.append("判讀：日數 ≥3 = 資金持續流入該行業；只有 1 日 = 單日事件，唔算 edge。")
    return "\n".join(out)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if "--report" in argv:
        n = 7
        for i, a in enumerate(argv):
            if a == "--days" and i + 1 < len(argv):
                n = int(argv[i + 1])
        print(weekly_report(n))
        return 0
    snap = build_snapshot()
    if not snap.get("date"):
        print("DATA_UNAVAILABLE：screener.json 冇 as_of", file=sys.stderr)
        return 1
    path = write_snapshot(snap)
    # 沉默合約：成功 = 冇輸出（cron 唔洗每日騷擾）
    print(f"✓ {snap['date']} A+ {snap['aplus']} 隻｜"
          f"{sum(1 for b in snap['blocks'].values() if b['n'] >= MIN_BLOCK_N)} 個行業 ≥2 隻",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
