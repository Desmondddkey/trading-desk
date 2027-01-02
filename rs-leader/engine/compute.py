# -*- coding: utf-8 -*-
"""一次完整計算。所有頁共用呢份 snapshot。"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from statistics import median
from zoneinfo import ZoneInfo

from . import fetch, formulas as F, outcomes, playbooks, store, universe

ET = ZoneInfo("America/New_York")
HKT = ZoneInfo("Asia/Hong_Kong")


def now_hkt():
    return datetime.now(HKT)


def session_state(spy_bars):
    now = datetime.now(ET)
    last = spy_bars[-1]["date"] if spy_bars else None
    minutes = now.hour * 60 + now.minute
    open_now = now.weekday() < 5 and (9 * 60 + 30) <= minutes < 16 * 60
    session = now.date().isoformat() if open_now else last
    return {"session": session, "marketOpen": open_now, "lastDaily": last, "et": now.isoformat()}


def align(stock_bars, spy_bars):
    spy_by = {b["date"]: b for b in spy_bars}
    out_s, out_b = [], []
    for b in stock_bars:
        sb = spy_by.get(b["date"])
        if not sb:
            continue
        out_s.append(b)
        out_b.append(sb)
    return out_s, out_b


def cols(bars, key):
    return [b.get(key) for b in bars]


def weekly_closes(bars):
    weeks = []
    cur = None
    bucket = []
    for b in bars:
        dt = datetime.fromisoformat(b["date"])
        key = dt.isocalendar()[:2]
        if cur is None:
            cur = key
        if key != cur:
            if bucket:
                weeks.append(bucket[-1]["c"])
            bucket = [b]
            cur = key
        else:
            bucket.append(b)
    if bucket:
        weeks.append(bucket[-1]["c"])
    return weeks


def above_ema9w(bars):
    w = weekly_closes(bars)
    series = F.ema(w, 9)
    if not series or series[-1] is None or w[-1] is None:
        return None
    return w[-1] > series[-1]


def projected_and_pace(bars5, session, daily_bars):
    """盤中 projected RVOL。收市後回傳 None，改用日線 RVOL50，並標口徑。"""
    if not bars5 or not daily_bars:
        return None, None, None
    by_day = {}
    for b in bars5:
        by_day.setdefault(b["date"], []).append(b)
    today = by_day.get(session) or []
    if not today:
        return None, None, None
    # 同時段：用今日已有 bar 數
    n = len(today)
    today_cum = sum(b["v"] or 0 for b in today)
    first30 = sum(b["v"] or 0 for b in today[:6])
    prior_days = [d for d in sorted(by_day) if d < session]
    fracs = []
    same = []
    firsts = []
    daily_vol = {b["date"]: b.get("v") for b in daily_bars}
    for d in prior_days:
        bars = by_day[d]
        if len(bars) < n:
            continue
        cum = sum(b["v"] or 0 for b in bars[:n])
        full = daily_vol.get(d) or sum(b["v"] or 0 for b in bars)
        if full:
            fracs.append(cum / full)
        same.append(cum)
        firsts.append(sum(b["v"] or 0 for b in bars[:6]))
    avg50 = None
    vols = [b.get("v") for b in daily_bars]
    if len(vols) >= 51 and all(v is not None for v in vols[-51:-1]):
        avg50 = sum(vols[-51:-1]) / 50.0
    proj = None
    if fracs and avg50:
        frac = sum(fracs) / len(fracs)
        if frac > 0:
            proj = (today_cum / frac) / avg50
    same_rvol = None
    if same:
        base = sum(same) / len(same)
        if base:
            same_rvol = today_cum / base
    pace = None
    if firsts and avg50:
        # 首 30 分鐘 pace：首 30 分量相對「50 日均量 × 歷史首 30 分佔比」
        # 佔比用先前日子首 30 分 ÷ 當日全日量
        shares = []
        for d, fv in zip(prior_days, firsts):
            full = daily_vol.get(d)
            if full:
                shares.append(fv / full)
        if shares:
            expect = avg50 * (sum(shares) / len(shares))
            if expect:
                pace = first30 / expect
    return proj, same_rvol, pace


def peg_footprint(bars):
    """PEG proxy：跳空 ≥4%、收市升 ≥5% 且喺 range 上半、量 ≥前 50 日平均 3 倍、價 ≥US$5。"""
    hits = []
    if len(bars) < 52:
        return hits
    for i in range(50, len(bars)):
        prev, b = bars[i - 1], bars[i]
        if None in (prev.get("c"), b.get("o"), b.get("c"), b.get("h"), b.get("l"), b.get("v")):
            continue
        if b["c"] < 5:
            continue
        gap = b["o"] / prev["c"] - 1.0
        chg = b["c"] / prev["c"] - 1.0
        rng = b["h"] - b["l"]
        upper = rng > 0 and (b["c"] - b["l"]) / rng >= 0.5
        prior = [x.get("v") for x in bars[i - 50:i]]
        if any(v is None for v in prior):
            continue
        avg = sum(prior) / 50.0
        if gap >= 0.04 and chg >= 0.05 and upper and avg and b["v"] >= 3 * avg:
            hits.append(i)
    return hits


def hve_flags(bars):
    vols = [b.get("v") for b in bars]
    if len(vols) < 21 or vols[-1] is None:
        return None, None
    window = [v for v in vols[:-1] if v is not None]
    hve = vols[-1] > max(window) if window else None
    w252 = [v for v in vols[-253:-1] if v is not None]
    hv1 = vols[-1] > max(w252) if len(w252) >= 20 else None
    return hve, hv1


def indicator_row(ticker, stock_bars, spy_bars, meta, session):
    bars, bench = align(stock_bars, spy_bars)
    row = {
        "ticker": ticker,
        "name": meta.get("description") or meta.get("name") or ticker,
        "industry": meta.get("industry"),
        "theme": universe.theme_of(ticker, meta.get("industry")),
        "nel": bool(meta.get("nel")),
        "seed": bool(meta.get("seed")),
        "bars": len(bars),
        "session": session,
        "source": "Yahoo Finance chart API",
        "delayed": True,
    }
    if len(bars) < 2 or not bench:
        row["insufficient"] = True
        return row
    close, high, low, vol = cols(bars, "c"), cols(bars, "h"), cols(bars, "l"), cols(bars, "v")
    spy_c = cols(bench, "c")
    price = close[-1]
    prev = close[-2]
    row["price"] = price
    row["changePct"] = None if not prev else (price / prev - 1.0) * 100.0
    row["asOf"] = bars[-1]["date"]
    sma50 = F.sma(close, 50)
    sma150 = F.sma(close, 150)
    atr14s = F.atr_sma(high, low, close, 14)
    atr50s = F.atr_sma(high, low, close, 50)
    ema9 = F.ema(close, 9)
    ema21 = F.ema(close, 21)
    ema50 = F.ema(close, 50)
    row["sma50"] = sma50[-1]
    row["sma150"] = sma150[-1]
    row["atr14"] = atr14s[-1]
    row["atrPct"] = None if row["atr14"] is None or not price else row["atr14"] / price * 100.0
    row["adr"] = F.adr_pct(high, low, close)
    row["adv"] = F.avg_dollar_volume(close, vol)
    row["liquidity"] = F.liquidity_tier(row["adv"])
    row["ema9"] = ema9[-1]
    row["ema21"] = ema21[-1]
    row["ema50"] = ema50[-1]
    row["ema9Rising"] = ema9[-1] is not None and ema9[-2] is not None and ema9[-1] > ema9[-2]
    row["ema21Rising"] = ema21[-1] is not None and ema21[-2] is not None and ema21[-1] > ema21[-2]
    row["stack"] = F.ema_stack(ema9[-1], ema21[-1], ema50[-1], ema9[-2] if len(ema9) > 1 else None, ema21[-2] if len(ema21) > 1 else None)
    row["ext"] = F.ext_value(price, row["sma50"], row["atr14"])
    row["extZone"] = F.ext_zone(row["ext"])
    row["dist52"] = F.dist_52w(price, high)
    row["pivot"] = F.pivot_high(high)
    row["tight"] = F.tight_score(high, low, atr50s[-1])
    row["range10"] = F.range_10_pct(high, low, price)
    row["loose"] = F.is_loose(row["range10"], row["adr"])
    row["rvol50"] = F.rvol50(vol)
    row["above50"] = None if row["sma50"] is None else price > row["sma50"]
    sma20 = F.sma(close, 20)
    row["above20"] = None if sma20[-1] is None else price > sma20[-1]
    row["aboveEma9w"] = above_ema9w(bars)
    slope_prev = sma150[-21] if len(sma150) >= 21 else None
    row["stage"] = F.stage_of(price, row["sma150"], slope_prev, row["atr14"])
    for key, n in (("1w", 5), ("1m", 21), ("3m", 63), ("6m", 126)):
        row["ret" + key] = F.ret_n(close, n, price)
        row["spy" + key] = F.ret_n(spy_c, n, spy_c[-1])
        row["rs" + key] = F.rs_n(row["ret" + key], row["spy" + key])
    row["rsComposite"] = F.rs_composite(row["rs1m"], row["rs3m"], row["rs6m"])
    line = F.rs_line(close, spy_c)
    row["rsNH"] = F.rs_new_high(line)
    row["blueDot"] = F.blue_dot(row["rsNH"], row["dist52"])
    row["rsThrust"] = F.rs_thrust(close, spy_c)
    ad = F.alpha_days(line)
    row["alphaWeeks"] = None if ad is None else ad / 5.0
    row["rsWeak"] = F.rs_weak(row["rs1m"], row["rs3m"])
    if row["ema21"] and row["atr14"]:
        row["distEma21Atr"] = (price - row["ema21"]) / row["atr14"]
    else:
        row["distEma21Atr"] = None
    row["priorLow"] = None
    if len(low) >= 11:
        window = [x for x in low[-11:-1] if x is not None]
        row["priorLow"] = min(window) if window else None
    row["insufficient"] = len(bars) < 50
    # 舊站 ATRX，只供對賬，唔入任何判斷
    if row["sma50"] and row["atr14"]:
        row["atrxLegacy"] = (price - row["sma50"]) / row["atr14"]
    else:
        row["atrxLegacy"] = None
    pegs = peg_footprint(bars)
    row["peg"] = bool(pegs and pegs[-1] >= len(bars) - 20 and price >= bars[pegs[-1]]["l"])
    row["pegNote"] = "proxy，財報日期未接駁，唔係真 PEG"
    hve, hv1 = hve_flags(bars)
    row["hve"] = hve
    row["hv1"] = hv1
    row["hveNote"] = "歷史有限（約 2 年）" if hve else None
    return row


def apply_rs_scores(rows):
    pool = [r.get("rsComposite") for r in rows if not r.get("insufficient")]
    scored = 0
    for r in rows:
        if r.get("insufficient") or r.get("rsComposite") is None:
            r["rsScore"] = None
            continue
        r["rsScore"] = F.percentile_0_99(r["rsComposite"], pool)
        if r["rsScore"] is not None:
            scored += 1
    return scored


def finish_labels(row):
    row["grade"] = F.grade_of(row.get("ext"), row.get("rvol50"), row.get("dist52"), row.get("atrPct"))
    row["focus"] = F.focus_state(row.get("ext"), row.get("distEma21Atr"), row.get("grade"))
    # NEL 原檔冇 bucket／shelf。本地一律用自建尺，並標明。
    row["bucket"] = F.bucket_of(row.get("rsScore"), row.get("aboveEma9w"), row.get("ext"), row.get("stage") or "S0")
    row["bucketNote"] = "自建尺；NEL scan file 無 bucket／shelf 欄"
    row["shelf"] = None
    row["shelfNote"] = "NEL 未提供 shelf"
    return row


def market_gate(series):
    """series: ticker -> daily bars aligned enough."""
    parts = []
    weights = {"QQQ": 25, "SPY": 25, "HYG": 20, "IWM": 10, "RSP": 10}
    score = 0.0
    missing = []
    for t, w in weights.items():
        bars = series.get(t) or []
        closes = [b["c"] for b in bars]
        if len(closes) < 200:
            missing.append(t)
            parts.append({"ticker": t, "weight": w, "score": None, "detail": "數據不足"})
            continue
        px = closes[-1]
        s20 = F.sma(closes, 20)[-1]
        s50 = F.sma(closes, 50)[-1]
        s200 = F.sma(closes, 200)[-1]
        got = 0.0
        flags = {}
        for label, ma, frac in (("20MA", s20, 0.30), ("50MA", s50, 0.40), ("200MA", s200, 0.30)):
            ok = ma is not None and px > ma
            flags[label] = ok
            if ok:
                got += w * frac
        score += got
        parts.append({"ticker": t, "weight": w, "score": round(got, 2), "price": px, "flags": flags,
                      "ma20": s20, "ma50": s50, "ma200": s200})
    vix_bars = series.get("^VIX") or []
    vix_closes = [b["c"] for b in vix_bars]
    vix_part = {"ticker": "^VIX", "weight": 10, "score": None}
    if len(vix_closes) >= 20:
        vix = vix_closes[-1]
        if vix < 16:
            level = 1.0
        elif vix < 20:
            level = 0.7
        elif vix < 25:
            level = 0.4
        elif vix < 30:
            level = 0.15
        else:
            level = 0.0
        ma20 = F.sma(vix_closes, 20)[-1]
        trend = 1.0 if ma20 is not None and vix < ma20 else 0.3
        vscore = 10 * (level * 0.6 + trend * 0.4)
        score += vscore
        vix_part.update({"score": round(vscore, 2), "price": vix, "level": level, "trend": trend, "ma20": ma20})
    else:
        missing.append("^VIX")
        vix_part["detail"] = "數據不足"
    parts.append(vix_part)
    if missing:
        level = None
        risk = None
    elif score >= 65:
        level, risk = "GREEN", 0.4
    elif score >= 40:
        level, risk = "YELLOW", 0.2
    else:
        level, risk = "RED", 0.1
    return {
        "score": None if missing else round(score, 2),
        "level": level,
        "riskPct": risk,
        "parts": parts,
        "missing": missing,
        "formula": "QQQ25 SPY25 HYG20 IWM10 RSP10；每隻企上 200MA 30%／50MA 40%／20MA 30%。VIX 10＝水平 60%＋趨勢 40%。",
        "knownDefects": [
            "50MA 懸崖：二元格，冇距離加權",
            "200MA 格權重固定",
            "breadth 用掃描池 proxy，同全市場唔同",
            "HYG 用絕對均線位置",
        ],
        "evidence": "RED gate 有效（回測 RED avgR −1.24 差過 YELLOW −0.64）；其餘門檻係假設，未驗證。",
    }


def theme_table(rows):
    usable = [r for r in rows if r.get("ret1w") is not None and r.get("ret1m") is not None]
    pool_1w = median([r["ret1w"] for r in usable]) if usable else None
    pool_1m = median([r["ret1m"] for r in usable]) if usable else None
    groups = {}
    for r in rows:
        groups.setdefault(r.get("theme") or "未分類", []).append(r)
    themes = []
    for name, members in groups.items():
        scored = [m for m in members if m.get("ret1w") is not None and m.get("ret1m") is not None]
        if len(scored) < 3 or pool_1w is None:
            themes.append({"theme": name, "n": len(members), "insufficient": True})
            continue
        ex1w = median([m["ret1w"] for m in scored]) - pool_1w
        ex1m = median([m["ret1m"] for m in scored]) - pool_1m
        if ex1w > 0 and ex1m > 0:
            quad, qscore = "已確認", 12
        elif ex1w > 0 and ex1m <= 0:
            quad, qscore = "剛轉強", 10
        elif ex1w <= 0 and ex1m > 0:
            quad, qscore = "轉弱", 4
        else:
            quad, qscore = "弱", 0
        themes.append({
            "theme": name, "n": len(members), "nScored": len(scored),
            "excess1w": ex1w * 100, "excess1m": ex1m * 100,
            "quadrant": quad, "quadScore": qscore,
            "rankScore": (ex1w + ex1m) * 100,
            "members": [m["ticker"] for m in members],
        })
    ranked = [t for t in themes if not t.get("insufficient")]
    pool_scores = [t["rankScore"] for t in ranked]
    for t in ranked:
        members = [r for r in rows if r.get("theme") == t["theme"]]
        def ratio(pred):
            known = [m for m in members if pred(m) is not None]
            if not known:
                return None
            return sum(1 for m in known if pred(m)) / len(known)
        t["pctEma9w"] = ratio(lambda m: m.get("aboveEma9w"))
        t["pctRs70"] = ratio(lambda m: None if m.get("rsScore") is None else m["rsScore"] >= 70)
        t["breadth20"] = ratio(lambda m: m.get("above20"))
        t["rsNh"] = sum(1 for m in members if m.get("rsNH") is True)
        t["blue"] = sum(1 for m in members if m.get("blueDot") is True)
        up = [m for m in members if m.get("ret1w") is not None]
        t["up1w"] = None if not up else sum(1 for m in up if m["ret1w"] > 0) / len(up)
        pct = F.percentile_0_99(t["rankScore"], pool_scores)
        t["rankPct"] = pct
        gm = t["quadScore"]
        if pct is not None:
            gm += (pct / 99.0) * 8
        if t["pctEma9w"] is not None:
            gm += t["pctEma9w"] * 8
        if t["pctRs70"] is not None:
            gm += t["pctRs70"] * 7
        t["groupMove"] = round(gm, 2)
        breadth = (t["breadth20"] or 0) * 100
        up1w = (t["up1w"] or 0) * 100
        breakout = (
            t["groupMove"] >= 22 and breadth >= 55 and (
                t["rsNh"] >= 2 or t["blue"] >= 2
                or (t["rsNh"] >= 1 and up1w >= 60)
                or (t["groupMove"] >= 26 and breadth >= 80 and up1w >= 80)
            )
        )
        isolated = (
            t["groupMove"] < 14 or breadth < 40
            or (t["quadrant"] == "弱" and breadth < 55 and t["rsNh"] <= 1)
        )
        if breakout:
            t["verdict"] = "群組齊突破"
        elif isolated:
            t["verdict"] = "孤立無援"
        else:
            t["verdict"] = "群組形成中"
    themes.sort(key=lambda t: -(t.get("groupMove") or -1))
    return themes, pool_1w, pool_1m


def catalyst_of(row, event_day):
    if row.get("ext") is not None and row["ext"] > 4:
        return "Extended"
    ignition = bool(row.get("peg") or row.get("hve") or row.get("hv1"))
    if ignition and event_day:
        return "False Breakout · 事件量"
    if ignition:
        return "Ignition · Breakout"
    if (row.get("rsScore") or 0) >= 80 and (row.get("tight") or 0) >= 45 and row.get("ext") is not None and row["ext"] <= 4:
        return "Coiled · Setup Ready 等 Trigger"
    if row.get("tight") is not None and row["tight"] >= 45:
        return "Coiled · No Catalyst"
    return "Coiled · No Catalyst"


def hard_checks(row, pb, gate, theme, settings, event_day, rvol_used, rvol_label):
    checks = []

    def add(name, ok, weight, detail):
        checks.append({"name": name, "pass": ok, "weight": weight, "detail": detail})

    add("Market gate", gate.get("level") == "GREEN", 15, gate.get("level") or "未知")
    theme_ok = bool(theme and theme.get("quadrant") in ("已確認", "剛轉強") and (theme.get("rankScore") or 0) >= 2)
    add("Theme 支持", theme_ok, 10, None if not theme else f"{theme.get('quadrant')} rankScore {theme.get('rankScore')}")
    rs_ok = row.get("rsScore") is not None and row["rsScore"] >= 80 and row.get("rs1m") is not None and row["rs1m"] > 0
    add("RS 高", rs_ok, 15, f"RS {row.get('rsScore')} RS1M {row.get('rs1m')}")
    if row.get("tight") is not None:
        tight_ok = row["tight"] >= 45
        tight_detail = f"TIGHT {row['tight']:.1f}"
    elif row.get("range10") is not None and row.get("adr"):
        tight_ok = row["range10"] <= 3.2 * row["adr"]
        tight_detail = "無 TIGHT，改用 10 日 range≤3.2×ADR"
    else:
        tight_ok = False
        tight_detail = "Tight 未知"
    add("Tight", tight_ok, 10, tight_detail)
    if pb["playbook"].startswith("1ChartMaster"):
        ext_ok = row.get("ext") is not None and 0 <= row["ext"] <= 2
    else:
        ext_ok = row.get("ext") is not None and row["ext"] <= 4
    add("EXT", ext_ok, 10, row.get("ext"))
    stop_ok = False
    stop_detail = "未有 trigger／stop"
    if pb.get("entry") and pb.get("stop"):
        strict = pb["playbook"].startswith("1ChartMaster")
        stop_pct = abs(pb["entry"] - pb["stop"]) / pb["entry"] * 100
        if strict:
            stop_ok = stop_pct <= 1 and row.get("adr") and stop_pct <= 0.25 * row["adr"]
        else:
            stop_ok = stop_pct <= settings["stopMaxPct"] and row.get("adr") and stop_pct <= settings["stopAdrMult"] * row["adr"]
        stop_detail = f"stop {stop_pct:.2f}%"
    add("Stop", bool(stop_ok), 15, stop_detail)
    need = settings["rvolMin"] if pb["playbook"].startswith("Jeff") else 1.0
    rvol_ok = (not event_day) and rvol_used is not None and rvol_used >= need
    add("RVOL 真量", rvol_ok, 10, f"{rvol_label} {rvol_used}；事件日 {event_day}")
    liq_ok = row.get("adv") is not None and row["adv"] >= 100_000_000
    add("流動性", liq_ok, 5, row.get("adv"))
    grp_ok = bool(theme and theme.get("verdict") and theme.get("verdict") != "孤立無援")
    add("Group Move", grp_ok, 5, None if not theme else theme.get("verdict"))
    add("Catalyst／財報", None, 5, "財報日期未接駁，未知，唔當通過")
    first_nine_fail = any(c["pass"] is False for c in checks[:9])
    certainty = sum(c["weight"] for c in checks if c["pass"] is True)
    return checks, first_nine_fail, certainty


def decide_home(gate, best, liquidity_note):
    level = gate.get("level")
    if level is None:
        action = "今日唔做，現金＋stalk"
        why = "Market gate 數據不足，未知，唔開新倉"
    elif level == "RED":
        action = "今日唔做，現金＋stalk"
        why = "RED 只現金、stalk，或者清楚標明嘅 0.1% probe。高概率 Alert 唔記錄。"
    elif level == "YELLOW":
        action = "今日唔做，現金＋stalk"
        why = "YELLOW 只 stalk／減注觀察，唔出高概率 Alert。"
    elif not best:
        action = "今日唔做，現金＋stalk"
        why = "GREEN，但未有一隻過晒硬條件。掃描只係 discovery。"
    else:
        action = best["ticker"]
        why = "過晒硬條件嘅一隻。其餘掃描唔係買入訊號。"
    return {
        "做唔做": action,
        "why": why,
        "liquidity": liquidity_note,
        "best": best,
    }


def build(progress=None):
    def note(msg):
        if progress:
            progress(msg)

    settings = store.settings()
    note("讀 NEL 掃描池")
    nel = fetch.latest_nel_universe()
    nel_rows = {r["name"].strip().upper(): r for r in nel.get("rows") or [] if r.get("name")}
    seeds = universe.seed_names()
    # watchlist 可改
    for t in store.watchlist():
        if t not in seeds:
            seeds.append(t)
    pool = []
    for t in list(nel_rows) + seeds:
        if t not in pool:
            pool.append(t)
    missing_seeds = [t for t in universe.seed_names() if t not in nel_rows]
    note(f"掃描池 {len(pool)}，NEL {len(nel_rows)}，種子唔喺 NEL {len(missing_seeds)}")

    instruments = list(dict.fromkeys(pool + universe.GATE + ["SPY"]))
    note("下載日線")
    daily = fetch.fetch_many(instruments, "1d", "2y", max_age_sec=6 * 3600, workers=8)
    spy = (daily.get("SPY") or {}).get("bars") or []
    if len(spy) < 50:
        raise RuntimeError("SPY 日線不足，保留舊 snapshot")
    sess = session_state(spy)
    session = sess["session"] or spy[-1]["date"]
    event_day = F.is_quad_witching(datetime.fromisoformat(session).date())

    note("下載 5 分鐘")
    intra = fetch.fetch_many(pool, "5m", "5d", max_age_sec=240 if sess["marketOpen"] else 6 * 3600, workers=6)

    note("計指標")
    rows = []
    errors = []
    for t in pool:
        payload = daily.get(t) or {}
        bars = payload.get("bars") or []
        if payload.get("error") and not bars:
            errors.append({"ticker": t, "error": payload.get("error")})
        meta = dict(nel_rows.get(t) or {})
        meta["nel"] = t in nel_rows
        meta["seed"] = t in seeds
        if not meta.get("description"):
            meta["description"] = t
        row = indicator_row(t, bars, spy, meta, session)
        if payload.get("staleError"):
            row["staleError"] = payload["staleError"]
        rows.append(row)
    scored = apply_rs_scores(rows)
    for r in rows:
        finish_labels(r)

    gate_series = {t: (daily.get(t) or {}).get("bars") or [] for t in universe.GATE}
    gate = market_gate(gate_series)
    themes, pool_1w, pool_1m = theme_table(rows)
    theme_by = {t["theme"]: t for t in themes}

    above50 = [r for r in rows if r.get("above50") is not None]
    breadth = None if not above50 else sum(1 for r in above50 if r["above50"]) / len(above50)

    note("計 playbook")
    playbook_rows = []
    for r in rows:
        bars5 = (intra.get(r["ticker"]) or {}).get("bars") or []
        daily_bars = (daily.get(r["ticker"]) or {}).get("bars") or []
        proj, same, pace = projected_and_pace(bars5, session, daily_bars)
        r["rvolProjected"] = proj
        r["rvolSameTime"] = same
        r["rvolPace30"] = pace
        r["rvolNote"] = "5 分鐘歷史有限（5 日）；事件量唔可以單獨過 RVOL"
        if sess["marketOpen"]:
            rvol_used, rvol_label = proj, "projected RVOL"
        else:
            rvol_used, rvol_label = r.get("rvol50"), "收市日線 RVOL50"
        r["rvolUsed"] = rvol_used
        r["rvolUsedLabel"] = rvol_label
        r["catalyst"] = catalyst_of(r, event_day)
        r["earnings"] = None
        r["earningsNote"] = "財報日期未接駁，未知"
        pbs = playbooks.evaluate_all(r, daily_bars, bars5, settings, proj if sess["marketOpen"] else r.get("rvol50"), pace)
        r["playbooks"] = pbs
        theme = theme_by.get(r.get("theme"))
        for pb in pbs:
            checks, fail, certainty = hard_checks(r, pb, gate, theme, settings, event_day, rvol_used, rvol_label)
            pb["checks"] = checks
            pb["certainty"] = certainty
            pb["hardFail"] = fail
            pb["recordable"] = (not fail) and certainty >= 80 and pb["status"] in ("Armed", "Triggered") and gate.get("level") == "GREEN"
            playbook_rows.append({"ticker": r["ticker"], **pb})

    # Alert 記錄
    recorded = []
    hkt = now_hkt().strftime("%Y-%m-%d %H:%M HKT")
    brake = False  # 煞車屬 Phase 3，未實測開啟狀態
    risk = settings["riskOverride"] if settings.get("riskOverride") else gate.get("riskPct")
    for item in playbook_rows:
        if not item.get("recordable"):
            continue
        dedupe = f"{session}|{item['ticker']}|{item['playbook']}"
        row = next(r for r in rows if r["ticker"] == item["ticker"])
        entry, stop = item.get("entry"), item.get("stop")
        shares = F.shares_for(settings["capital"], risk or 0, entry, stop, brake=brake)
        tier = "near"  # 財報未知，唔可以 tier=high
        payload = {
            "checks": item["checks"],
            "certainty": item["certainty"],
            "entry": entry,
            "stop": stop,
            "shares": shares,
            "riskPct": risk,
            "tier": tier,
            "ext": row.get("ext"),
            "rsScore": row.get("rsScore"),
            "note": "Alert 時間係記錄時間（HKT），唔係觸發時刻，除非另存 trigger timestamp。",
        }
        existing = store.get_alert(dedupe)
        status = "Triggered" if item["status"] == "Triggered" else "pre-alert"
        if existing is None:
            store.insert_alert({
                "dedupe": dedupe, "session": session, "ticker": item["ticker"],
                "playbook": item["playbook"], "recorded_hkt": hkt,
                "trigger_ts": item.get("triggerTs"), "gate_level": gate.get("level"),
                "tier": tier, "status": status, "payload": payload,
            })
            recorded.append(dedupe)
        elif existing["status"] == "pre-alert" and status == "Triggered":
            store.upgrade_alert(dedupe, "Triggered", payload, item.get("triggerTs"))

    for alert in store.list_alerts():
        outcomes.open_from_alert(alert)
    outcomes.update_positions({r["ticker"]: r for r in rows}, daily, session)

    # FOCUS EXT
    focus = focus_ext(rows, session, gate.get("level"), hkt, notify=sess["marketOpen"])

    # 最佳一隻：GREEN 且 recordable。Armed 都只係 pre-alert，首屏「做邊隻」要 Triggered 先當可以做。
    triggered = [p for p in playbook_rows if p.get("recordable") and p["status"] == "Triggered"]
    triggered.sort(key=lambda p: (-(p.get("certainty") or 0), p["ticker"]))
    best = None
    if triggered:
        top = triggered[0]
        row = next(r for r in rows if r["ticker"] == top["ticker"])
        best = {
            "ticker": top["ticker"],
            "playbook": top["playbook"],
            "entry": top.get("entry"),
            "stop": top.get("stop"),
            "shares": F.shares_for(settings["capital"], risk or 0, top.get("entry"), top.get("stop")),
            "ext": row.get("ext"),
            "rsScore": row.get("rsScore"),
            "triggerTs": top.get("triggerTs"),
        }
    home = decide_home(gate, best, "流動性面板屬 Phase 3，未接駁，唔用嚟改 gate。")

    # stalk 優先序：RS≥80、EXT≤4，唔係買入
    stalk = [r for r in rows if (r.get("rsScore") or 0) >= 80 and r.get("ext") is not None and r["ext"] <= 4]
    stalk.sort(key=lambda r: (-(r.get("rsScore") or 0), r.get("ext") or 99))

    fetch_errors = [t for t, p in daily.items() if p.get("error") and not p.get("bars")]
    snap = {
        "version": 1,
        "phase": 1,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "generatedHkt": now_hkt().strftime("%Y-%m-%d %H:%M HKT"),
        "session": session,
        "market": sess,
        "eventDay": event_day,
        "eventNote": "quad witching 可計。指數調整生效日未接駁。",
        "universe": {
            "label": "掃描池 proxy，唔係全美股",
            "nelDate": nel.get("date"),
            "nelSource": nel.get("source"),
            "nelCount": len(nel_rows),
            "poolCount": len(pool),
            "seedMissingFromNel": missing_seeds,
            "seedMissingCount": len(missing_seeds),
            "nelError": nel.get("error") or nel.get("staleError"),
            "bucketShelf": "NEL 原檔無 bucket／shelf，全站用自建尺並標明",
            "counts": universe.list_counts(),
        },
        "gate": gate,
        "breadth": {
            "pctAbove50": None if breadth is None else round(breadth * 100, 2),
            "universe": "掃描池 proxy",
            "n": len(above50),
            "note": "只顯示，唔入 gate 分數，亦唔推翻 gate。",
        },
        "themes": themes,
        "poolMedian": {"ret1w": pool_1w, "ret1m": pool_1m},
        "rows": rows,
        "scored": scored,
        "eligible": sum(1 for r in rows if not r.get("insufficient")),
        "home": home,
        "stalk": [{"ticker": r["ticker"], "rsScore": r.get("rsScore"), "ext": r.get("ext"), "theme": r.get("theme"), "catalyst": r.get("catalyst")} for r in stalk[:12]],
        "focusExt": focus,
        "alerts": store.list_alerts(),
        "positions": store.list_positions(),
        "rDist": outcomes.r_distribution(store.list_positions()),
        "settings": settings,
        "watchlist": store.watchlist(),
        "errors": errors[:40],
        "fetchErrors": fetch_errors,
        "delayed": True,
        "source": "Yahoo Finance chart API（可能延遲）＋ NEL filtered_universe",
        "brake": {"on": False, "note": "大勝後煞車屬 Phase 3，未實測開啟狀態"},
        "disclaimer": "Paper trading only。唔接券商、唔落單。掃描係 discovery，唔係買入訊號。",
    }
    return snap


def focus_ext(rows, session, gate_level, hkt, notify):
    by = {r["ticker"]: r for r in rows}
    names = universe.focus_names()
    baseline = store.focus_baseline()
    first = len(baseline) == 0
    items = []
    fresh = {}
    for t in names:
        r = by.get(t)
        ext = None if not r else r.get("ext")
        if ext is None:
            band = "nodata"
        elif ext < 0:
            band = "neg"
        elif ext < 2:
            band = "green"
        elif ext < 4:
            band = "yellow"
        else:
            band = "gray"
        items.append({
            "ticker": t,
            "theme": universe.focus_theme_of(t),
            "ext": ext,
            "band": band,
            "rsScore": None if not r else r.get("rsScore"),
            "price": None if not r else r.get("price"),
        })
        fresh[t] = ext
        prev = baseline.get(t, {}).get("ext")
        if first or not notify or ext is None or prev is None:
            continue
        kind = None
        if prev >= 4 and ext < 4:
            kind = "跌入 EXT<4"
        elif prev >= 2 and ext < 2:
            kind = "強化到 EXT<2"
        if kind:
            store.insert_focus_alert({
                "session": session, "ticker": t, "kind": kind, "recorded_hkt": hkt,
                "gate_level": gate_level,
                "payload": {"ext": ext, "prev": prev, "note": "低 EXT 只係 stalk 優先序，唔係買入 alert"},
            })
    store.save_focus_baseline(session, fresh)
    below = [i for i in items if i["ext"] is not None and i["ext"] < 4]
    return {
        "n": len(names),
        "defaultFilter": "EXT<4",
        "below4": len(below),
        "items": items,
        "alerts": store.list_focus_alerts()[:50],
        "baselineSilent": first,
        "note": "FOCUS LIST 係外部名單，唔係持倉。低 EXT 只係 stalk 優先序。",
    }
