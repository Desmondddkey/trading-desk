# -*- coding: utf-8 -*-
"""Paper 持倉 outcome。規則跟 SOP 12.2，唔係回測引擎嗰套。"""
from __future__ import annotations

from . import formulas as F
from . import store


def open_from_alert(alert: dict):
    payload = alert["payload"]
    if alert["status"] != "Triggered":
        return
    pid = alert["dedupe"]
    existing = [p for p in store.list_positions() if p["id"] == pid]
    if existing:
        return
    entry, stop = payload.get("entry"), payload.get("stop")
    if not entry or not stop or entry <= stop:
        return
    risk = entry - stop
    store.upsert_position({
        "id": pid,
        "alert_dedupe": alert["dedupe"],
        "ticker": alert["ticker"],
        "playbook": alert["playbook"],
        "status": "active",
        "payload": {
            "entry": entry,
            "stop": stop,
            "risk": risk,
            "shares": payload.get("shares"),
            "remaining": 1.0,
            "realizedR": 0.0,
            "halfTaken": False,
            "extHalfTaken": False,
            "t3": False,
            "trailArmed": False,
            "sessions": 0,
            "fee": 0.0005,
            "engine": "live 持倉：+2R 減半 → 21EMA trailing，無 +3R 封頂，無日數上限",
            "gate_level": alert["gate_level"],
        },
    })


def update_positions(rows_by_ticker, daily_by_ticker, session):
    for pos in store.list_positions():
        if pos["status"] in ("closed", "washed"):
            continue
        p = pos["payload"]
        bars = (daily_by_ticker.get(pos["ticker"]) or {}).get("bars") or []
        row = rows_by_ticker.get(pos["ticker"]) or {}
        if not bars:
            p["note"] = "缺日線，outcome 未更新"
            store.upsert_position({**pos, "payload": p})
            continue
        # 只喺入場 session 之後先推進。入場日只計新跌穿。
        entry_session = pos["id"].split("|")[0]
        after = [b for b in bars if b["date"] > entry_session]
        day = next((b for b in bars if b["date"] == session), None)
        if day is None:
            continue
        entry, stop, risk = p["entry"], p["stop"], p["risk"]
        fee_r = (p["fee"] * entry * 2) / risk if risk else 0
        # 入場日
        if session == entry_session:
            if day.get("l") is not None and day["l"] < stop * 0.998:
                p["realizedR"] = -1.0 - fee_r
                p["remaining"] = 0
                pos["status"] = "washed"
                p["exit"] = "入場日跌穿 LoD"
            store.upsert_position({**pos, "payload": p, "status": pos["status"]})
            continue
        if not after:
            continue
        p["sessions"] = len(after)
        # 跳空穿 stop 用開市價
        if day.get("o") is not None and day["o"] <= stop:
            loss = (day["o"] - entry) / risk
            p["realizedR"] += p["remaining"] * loss - fee_r
            p["remaining"] = 0
            pos["status"] = "closed"
            p["exit"] = "跳空穿 stop，用開市價"
            store.upsert_position({**pos, "payload": p, "status": pos["status"]})
            continue
        # 3-stop 階梯：一日直穿用實際
        lod = day.get("l")
        if lod is not None and lod <= stop and p["remaining"] > 0 and not p.get("halfTaken"):
            # 簡化：未到 +2R 前，收市或低位穿最終 stop 先全出。階梯價：
            s1, s2 = entry - risk / 3, entry - 2 * risk / 3
            hit = 0
            if lod <= s1:
                hit = 1
            if lod <= s2:
                hit = 2
            if lod <= stop:
                hit = 3
            if hit:
                # 已出部份唔重覆。用當日能到達嘅最深一檔，實際 R 按該檔價。
                px = [None, s1, s2, stop][hit]
                frac = min(p["remaining"], hit / 3)
                p["realizedR"] += frac * ((px - entry) / risk) - fee_r * frac
                p["remaining"] = max(0, p["remaining"] - frac)
                p["ladder"] = hit
                if p["remaining"] <= 1e-9:
                    pos["status"] = "washed" if p["sessions"] <= 3 else "closed"
                    p["exit"] = "3-stop"
                    store.upsert_position({**pos, "payload": p, "status": pos["status"]})
                    continue
        px = day.get("c")
        if px is None:
            continue
        r_now = (px - entry) / risk
        p["openR"] = r_now
        if (not p.get("halfTaken")) and day.get("h") is not None and day["h"] >= entry + 2 * risk:
            sell = p["remaining"] / 2
            p["realizedR"] += sell * 2 - fee_r * sell
            p["remaining"] -= sell
            p["halfTaken"] = True
            p["halfPrice"] = entry + 2 * risk
        if p.get("halfTaken") and (not p.get("extHalfTaken")) and row.get("ext") is not None and row["ext"] > 7:
            sell = p["remaining"] / 2
            p["realizedR"] += sell * r_now - fee_r * sell
            p["remaining"] -= sell
            p["extHalfTaken"] = True
        if p["sessions"] >= 3 and not p.get("t3"):
            p["stop"] = entry
            p["t3"] = True
            pos["status"] = "survived"
        ema21 = row.get("ema21")
        rvol = row.get("rvol50")
        if p.get("halfTaken") and r_now >= 1:
            p["trailArmed"] = True
        if p.get("trailArmed") and ema21 and px < ema21:
            if rvol is not None and rvol >= 1.5 and not row.get("eventDay"):
                p["realizedR"] += p["remaining"] * r_now - fee_r
                p["remaining"] = 0
                pos["status"] = "closed"
                p["exit"] = "收市跌穿 21EMA 兼 RVOL≥1.5"
            else:
                p["trailWatch"] = "無量跌穿，等一日收復"
        if p["remaining"] <= 1e-9:
            pos["status"] = "closed"
        store.upsert_position({**pos, "payload": p, "status": pos["status"]})


def r_distribution(positions):
    closed = [p for p in positions if p["status"] in ("closed", "washed")]
    rs = [p["payload"].get("realizedR") for p in closed if p["payload"].get("realizedR") is not None]
    if not rs:
        return {"n": 0, "note": "未有已平倉樣本，唔計 expectancy"}
    avg = sum(rs) / len(rs)
    ordered = sorted(rs, reverse=True)
    k = max(1, int(len(ordered) * 0.1))
    top = sum(ordered[:k])
    rest = sum(ordered[k:]) if len(ordered) > k else 0
    without_tail = ordered[k:]
    return {
        "n": len(rs),
        "expectancy": avg,
        "totalR": sum(rs),
        "top10Sum": top,
        "restSum": rest,
        "expectancyWithoutRightTail": None if not without_tail else sum(without_tail) / len(without_tail),
        "note": "樣本少要標。用 R 分佈，唔用每日盈虧。費用 0.05%/邊已入 R。",
    }
