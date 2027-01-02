# -*- coding: utf-8 -*-
"""四個進場 playbook。狀態只可以係 Armed／Triggered／Extended／Invalid／Blocked。"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from zoneinfo import ZoneInfo

from .formulas import ema, fnum, price_at_ext

ET = ZoneInfo("America/New_York")


def _missing(bars) -> bool:
    return not bars or len(bars) < 8


def session_bars(bars5: List[dict], session: str) -> List[dict]:
    out = []
    for b in bars5 or []:
        if b.get("date") != session:
            continue
        dt = datetime.fromisoformat(b["et"])
        minutes = dt.hour * 60 + dt.minute
        if 9 * 60 + 30 <= minutes < 16 * 60:
            out.append(b)
    return out


def macd_cross_up(closes: List[float], fast=6, slow=20, signal=10) -> List[bool]:
    ef = ema(closes, fast)
    es = ema(closes, slow)
    macd = []
    for a, b in zip(ef, es):
        macd.append(None if a is None or b is None else a - b)
    sig = ema(macd, signal)
    flags = [False] * len(closes)
    for i in range(1, len(closes)):
        if None in (macd[i], macd[i - 1], sig[i], sig[i - 1]):
            continue
        if macd[i - 1] <= sig[i - 1] and macd[i] > sig[i]:
            flags[i] = True
    return flags


def ema_cross_up(closes, fast=6, slow=20) -> List[bool]:
    ef = ema(closes, fast)
    es = ema(closes, slow)
    flags = [False] * len(closes)
    for i in range(1, len(closes)):
        if None in (ef[i], ef[i - 1], es[i], es[i - 1]):
            continue
        if ef[i - 1] <= es[i - 1] and ef[i] > es[i]:
            flags[i] = True
    return flags


def confirm_620(closes: List[float]) -> Optional[int]:
    """EMA6/20 上穿同 MACD(6,20,10) 上穿，相距 ≤6 支 bar。回傳確認 bar index。"""
    if len(closes) < 30:
        return None
    a = ema_cross_up(closes, 6, 20)
    b = macd_cross_up(closes, 6, 20, 10)
    last = None
    for i in range(len(closes)):
        if not (a[i] or b[i]):
            continue
        j0 = max(0, i - 6)
        if a[i] and any(b[j] for j in range(j0, i + 1)):
            last = i
        elif b[i] and any(a[j] for j in range(j0, i + 1)):
            last = i
    return last


def avwap(daily: List[dict], lookback: int = 60) -> Optional[float]:
    window = daily[-lookback:]
    if len(window) < 10:
        return None
    lows = [(i, fnum(b.get("l"))) for i, b in enumerate(window)]
    lows = [(i, v) for i, v in lows if v is not None]
    if not lows:
        return None
    anchor = min(lows, key=lambda x: x[1])[0]
    num = den = 0.0
    for b in window[anchor:]:
        h, l, c, v = fnum(b.get("h")), fnum(b.get("l")), fnum(b.get("c")), fnum(b.get("v"))
        if None in (h, l, c, v):
            continue
        num += ((h + l + c) / 3.0) * v
        den += v
    if den == 0:
        return None
    return num / den


def _base_block(row, settings) -> Optional[str]:
    if (row.get("bars") or 0) < 50:
        return "數據不足（<50 日歷史）"
    if row.get("adr") is None:
        return "ADR 未知"
    if row["adr"] < settings["adrMin"]:
        return f"ADR {row['adr']:.2f}% 低過下限 {settings['adrMin']}%"
    if row.get("rsWeak") is True:
        return "RS 弱（RS1M≤0 且 RS3M≤0）"
    if row.get("rsWeak") is None:
        return "RS 未知"
    if row.get("stack") == "Lag":
        return "EMA stack Lag"
    if row.get("stack") is None:
        return "EMA stack 未知"
    return None


def _stop_ok(entry, stop, adr, settings, strict=False) -> tuple[bool, str]:
    if entry is None or stop is None or entry <= 0:
        return False, "入場或 stop 未知"
    stop_pct = abs(entry - stop) / entry * 100.0
    if strict:
        if stop_pct > 1.0:
            return False, f"1CM stop {stop_pct:.2f}% > 1%"
        if adr is None or stop_pct > 0.25 * adr:
            return False, "1CM stop 超過 0.25×ADR"
        return True, f"stop {stop_pct:.2f}%"
    if stop_pct > settings["stopMaxPct"]:
        return False, f"stop {stop_pct:.2f}% 超過上限 {settings['stopMaxPct']}%"
    if adr is None or stop_pct > settings["stopAdrMult"] * adr:
        return False, f"stop {stop_pct:.2f}% 超過 {settings['stopAdrMult']}×ADR"
    return True, f"stop {stop_pct:.2f}%"


def _chase(price, entry, adr) -> bool:
    if None in (price, entry, adr) or price == 0:
        return False
    # 現價離入場位 > 0.75×ADR。ADR 係百分比，轉做價距。
    return abs(price - entry) > 0.75 * (adr / 100.0) * price


def _result(name, status, missing, **extra):
    out = {"playbook": name, "status": status, "missing": missing}
    out.update(extra)
    return out


def martin(row, daily, bars5, settings) -> dict:
    name = "Martin Luk Pullback"
    why = _base_block(row, settings)
    if why:
        return _result(name, "Blocked", [why])
    if row.get("adv") is None or row["adv"] <= 100_000_000:
        return _result(name, "Blocked", ["平均美元成交未高過 US$100M"])
    if row.get("ext") is not None and row["ext"] > 4:
        return _result(name, "Extended", ["EXT>4 唔追"])
    if row.get("distEma21Atr") is not None and row["distEma21Atr"] > 2.5:
        return _result(name, "Extended", ["價高過 21EMA 2.5 ATR"])
    bars = session_bars(bars5, row["session"])
    if _missing(bars):
        return _result(name, "Blocked", ["5 分鐘數據不足"])
    support_candidates = []
    for label, level, rising in (
        ("9EMA", row.get("ema9"), row.get("ema9Rising")),
        ("21EMA", row.get("ema21"), row.get("ema21Rising")),
        ("AVWAP", avwap(daily), True),
    ):
        if level and rising:
            support_candidates.append((label, level))
    if not support_candidates:
        return _result(name, "Blocked", ["未有上升支持（9EMA／21EMA／AVWAP）"])
    # 揀最近支持
    px = row["price"]
    label, support = min(support_candidates, key=lambda x: abs(px - x[1]))
    closes = [b["c"] for b in bars]
    conf = confirm_620(closes)
    trigger_i = None
    for i in range(1, len(bars)):
        prev_c, c = bars[i - 1]["c"], bars[i]["c"]
        low = bars[i]["l"]
        near = (low is not None and abs(low - support) / support <= 0.01) or (
            support * 0.99 <= c <= support * 1.03
        )
        reclaim = prev_c <= support * 1.002 and c > support
        if near and reclaim:
            trigger_i = i
    if row.get("atr14") and px < support - 0.5 * row["atr14"]:
        return _result(name, "Invalid", ["跌穿支持 >0.5 ATR，轉睇 PBA"], support=support, supportName=label)
    if trigger_i is None and conf is None:
        return _result(
            name, "Armed",
            ["未見盤中 reclaim 支持，亦未見 620 上穿"],
            support=support, supportName=label, entry=support,
        )
    i = trigger_i if trigger_i is not None else conf
    entry = bars[i]["c"]
    stop = min(bars[i]["l"], support) * 0.999
    if bars[-1]["c"] < support * 0.995 and trigger_i is not None:
        return _result(name, "Invalid", ["reclaim 後再失守支持 0.5%"], entry=entry, stop=stop)
    ok, why_stop = _stop_ok(entry, stop, row.get("adr"), settings)
    missing = []
    if row.get("stack") != "Lead":
        missing.append("EMA stack 非 Lead，Mediocre 降級，唔計正式觸發")
    if not ok:
        missing.append(why_stop)
    if _chase(px, entry, row.get("adr")):
        missing.append("現價離入場位 >0.75×ADR，追價唔合格")
    confirmed = trigger_i is not None or conf is not None
    status = "Triggered" if confirmed and not missing else "Armed"
    if row.get("stack") != "Lead":
        status = "Blocked"
    return _result(
        name, status, missing,
        entry=entry, stop=stop, support=support, supportName=label,
        triggerTs=bars[i]["et"], formal=status == "Triggered",
    )


def pba(row, daily, bars5, settings) -> dict:
    name = "PBA Jay 針底"
    why = _base_block(row, settings)
    if why:
        return _result(name, "Blocked", [why])
    if row.get("ext") is not None and row["ext"] > 4:
        return _result(name, "Extended", ["EXT>4 唔接針"])
    bars = session_bars(bars5, row["session"])
    if _missing(bars) or len(bars) < 8:
        return _result(name, "Blocked", ["5 分鐘數據不足"])
    mult = settings["wickBodyMult"]
    adr = row.get("adr") or 0
    pin = None
    supports = [x for x in (row.get("ema9"), row.get("ema21"), avwap(daily), row.get("priorLow")) if x]
    for i in range(6, len(bars)):
        b = bars[i]
        o, h, l, c = b["o"], b["h"], b["l"], b["c"]
        if None in (o, h, l, c) or h <= l:
            continue
        body = abs(c - o)
        lower = min(o, c) - l
        rng = h - l
        if body <= 0:
            body = rng * 0.01
        if lower < mult * body:
            continue
        if lower < 0.4 * rng:
            continue
        if (c - l) / rng < 0.40:
            continue
        wick_pct = lower / c * 100.0
        if wick_pct < max(0.3, adr * 0.06):
            continue
        prev_lows = [bars[j]["l"] for j in range(i - 6, i) if bars[j]["l"] is not None]
        if not prev_lows or l >= min(prev_lows):
            continue
        touched = False
        for s in supports:
            if s * 0.955 <= l <= s * 1.01 and c >= s * 0.998:
                touched = True
                break
        undercut = l < min(prev_lows) and c > min(prev_lows)
        if not (touched or undercut):
            continue
        pin = (i, b)
    if pin is None:
        return _result(name, "Armed", ["未確認唔准估底：未見合格針底"])
    i, b = pin
    # 再跌穿針底
    later = bars[i + 1:]
    if any(x["l"] is not None and x["l"] < b["l"] for x in later):
        return _result(name, "Invalid", ["再跌穿針底"], pinLow=b["l"], pinTs=b["et"])
    trigger = None
    window = bars[i + 1:i + 7]
    closes = [x["c"] for x in bars]
    conf = confirm_620(closes)
    for x in window:
        if x["c"] is not None and x["c"] > b["h"]:
            trigger = x
            break
    if trigger is None and conf is not None and conf > i:
        trigger = bars[conf]
    entry = b["h"]
    stop = b["l"] * 0.999
    if trigger is None:
        return _result(name, "Armed", ["針底已現，未喺其後 6 支 bar 收市破針底高位，亦未見 620 上穿"],
                       entry=entry, stop=stop, pinTs=b["et"])
    ok, why_stop = _stop_ok(trigger["c"], stop, row.get("adr"), settings)
    missing = []
    if row.get("stack") != "Lead":
        missing.append("EMA stack 非 Lead，唔計正式觸發")
    if not ok:
        missing.append(why_stop)
    if _chase(row["price"], trigger["c"], row.get("adr")):
        missing.append("追價唔合格")
    status = "Triggered" if not missing else "Blocked"
    return _result(name, status, missing, entry=trigger["c"], stop=stop, triggerTs=trigger["et"], pinTs=b["et"])


def jeff(row, bars5, settings, rvol_proj, pace30) -> dict:
    name = "Jeff Sun M30 Reclaim"
    if (row.get("bars") or 0) < 50:
        return _result(name, "Blocked", ["數據不足（<50 日歷史）"])
    if row.get("rsWeak") is not False:
        return _result(name, "Blocked", ["RS 弱或未知"])
    if row.get("ext") is not None and row["ext"] > 4:
        return _result(name, "Extended", ["EXT>4"])
    if row.get("loose") is True:
        return _result(name, "Blocked", ["未收緊（loose）"])
    if row.get("sma50") and row.get("price") and row["price"] < row["sma50"]:
        return _result(name, "Invalid", ["跌穿 50MA"])
    bars = session_bars(bars5, row["session"])
    if len(bars) < 7:
        return _result(name, "Blocked", ["5 分鐘數據不足，未到可判斷時段"])
    first = bars[0]
    first_high = first["h"]
    orh = None
    # 30 分鐘 ORH = 頭 6 支 5 分鐘 bar 最高，同首支 high 分開標
    highs = [b["h"] for b in bars[:6] if b["h"] is not None]
    if len(highs) == 6:
        orh = max(highs)
    dipped = False
    trigger = None
    for i, b in enumerate(bars):
        if b["l"] is not None and first_high is not None and b["l"] < first_high:
            dipped = True
        if i >= 6 and dipped and b["c"] is not None and first_high is not None and b["c"] > first_high:
            # 真 reclaim：之前曾跌穿，而且觸發前唔係一直企上
            trigger = b
            break
    lod = min(b["l"] for b in bars if b["l"] is not None)
    missing = []
    rvol_ok = (rvol_proj is not None and rvol_proj >= settings["rvolMin"]) or (
        pace30 is not None and pace30 >= settings["rvolMin"]
    )
    if not rvol_ok:
        missing.append("RVOL（projected 或首 30 分鐘 pace）未達門檻")
    if trigger is None:
        missing.append("未見 10:00 ET 後真 reclaim 首支 high")
        return _result(
            name, "Armed", missing,
            firstHigh=first_high, orh30=orh, lod=lod, entry=first_high, stop=lod,
        )
    entry = trigger["c"]
    stop = lod
    if row.get("atr14") and abs(entry - lod) > 0.60 * row["atr14"]:
        missing.append("LoD 距入場 >60% ATR")
    ok, why_stop = _stop_ok(entry, stop, row.get("adr"), settings)
    if not ok:
        missing.append(why_stop)
    if _chase(row["price"], entry, row.get("adr")):
        missing.append("追價唔合格")
    status = "Triggered" if not missing else "Armed"
    return _result(
        name, status, missing,
        entry=entry, stop=stop, firstHigh=first_high, orh30=orh, lod=lod, triggerTs=trigger["et"],
    )


def chartmaster(row, daily, bars5, settings) -> dict:
    name = "1ChartMaster 緊貼 MA"
    note = "未驗證，日線／5 分鐘 proxy"
    why = _base_block(row, settings)
    if why:
        return _result(name, "Blocked", [why], note=note)
    if row.get("adv") is None or row["adv"] <= 100_000_000:
        return _result(name, "Blocked", ["平均美元成交未高過 US$100M"], note=note)
    ext = row.get("ext")
    if ext is None:
        return _result(name, "Blocked", ["EXT 未知"], note=note)
    if ext < 0:
        return _result(name, "Invalid", ["EXT<0 跌穿 MA"], note=note)
    if ext > 7:
        return _result(name, "Extended", ["EXT>7 橙區分批賣，唔開新倉"], note=note)
    if ext >= 4:
        return _result(name, "Extended", ["EXT≥4 唔追"], note=note)
    ma, atr = row.get("sma50"), row.get("atr14")
    if ma is None or atr is None:
        return _result(name, "Blocked", ["50MA 或 ATR 未知"], note=note)
    trigger = ma + 0.1 * atr
    stop = ma - 0.05 * atr
    target = price_at_ext(ma, atr, 7)
    target_r = None
    if target and trigger != stop:
        target_r = (target - trigger) / (trigger - stop)
    plan = {
        "entry": trigger, "stop": stop, "target": target, "targetR": target_r, "note": note,
    }
    if 2 < ext <= 4:
        return _result(name, "Extended", ["EXT 2–4 黃區未夠緊，等回落"], **plan)
    if not (0 <= ext <= 2):
        return _result(name, "Blocked", ["EXT 唔喺 0–2 綠區"], **plan)
    # 今日低位回踩 50MA
    low = daily[-1]["l"] if daily else None
    pulled = low is not None and low <= ma * 1.005
    bars = session_bars(bars5, row["session"])
    reclaimed = False
    trig_bar = None
    if pulled:
        for b in bars:
            if b["c"] is not None and b["c"] > trigger:
                # 要喺回踩之後。日線低位已回踩，5 分鐘收市重上 trigger。
                reclaimed = True
                trig_bar = b
                break
    missing = []
    ok, why_stop = _stop_ok(trigger, stop, row.get("adr"), settings, strict=True)
    if not ok:
        missing.append(why_stop)
    if target_r is None or target_r < 3:
        missing.append("計劃 R:R 未達 3")
    if row.get("stack") != "Lead":
        missing.append("EMA stack 非 Lead，唔計正式觸發")
    if not pulled:
        missing.append("今日低位未回踩 50MA（≤MA×1.005）")
    elif not reclaimed:
        missing.append("回踩後 5 分鐘收市未重上 trigger")
    status = "Triggered" if not missing else "Armed"
    extra = dict(plan)
    if trig_bar:
        extra["triggerTs"] = trig_bar["et"]
    return _result(name, status, missing, **extra)


def evaluate_all(row, daily, bars5, settings, rvol_proj, pace30) -> List[dict]:
    return [
        martin(row, daily, bars5, settings),
        pba(row, daily, bars5, settings),
        jeff(row, bars5, settings, rvol_proj, pace30),
        chartmaster(row, daily, bars5, settings),
    ]
