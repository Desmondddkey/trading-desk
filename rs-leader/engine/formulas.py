# -*- coding: utf-8 -*-
"""全站唯一公式。缺數據回 None，唔准用 0 扮有數。"""
from __future__ import annotations

import math
from typing import Iterable, List, Optional, Sequence, Tuple

Number = Optional[float]


def _finite(x) -> bool:
    try:
        return x is not None and math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def fnum(x) -> Number:
    return float(x) if _finite(x) else None


def sma(values: Sequence[Number], n: int) -> List[Number]:
    out: List[Number] = [None] * len(values)
    if n <= 0:
        return out
    window: List[float] = []
    for i, v in enumerate(values):
        if not _finite(v):
            window = []
            continue
        window.append(float(v))
        if len(window) > n:
            window.pop(0)
        if len(window) == n:
            out[i] = sum(window) / n
    return out


def ema(values: Sequence[Number], n: int) -> List[Number]:
    """EMA，k=2/(n+1)，首值用 SMA 種子。中途缺值即斷，之後要重新累積。"""
    out: List[Number] = [None] * len(values)
    if n <= 0:
        return out
    k = 2.0 / (n + 1)
    buf: List[float] = []
    prev: Number = None
    for i, v in enumerate(values):
        if not _finite(v):
            buf = []
            prev = None
            continue
        x = float(v)
        if prev is None:
            buf.append(x)
            if len(buf) == n:
                prev = sum(buf) / n
                out[i] = prev
            elif len(buf) > n:
                buf = buf[-n:]
        else:
            prev = x * k + prev * (1.0 - k)
            out[i] = prev
    return out


def true_ranges(high: Sequence[Number], low: Sequence[Number], close: Sequence[Number]) -> List[Number]:
    out: List[Number] = [None] * len(close)
    for i in range(len(close)):
        h, l, c = fnum(high[i]), fnum(low[i]), fnum(close[i])
        if h is None or l is None or c is None:
            continue
        if i == 0 or not _finite(close[i - 1]):
            out[i] = h - l
            continue
        pc = float(close[i - 1])
        out[i] = max(h - l, abs(h - pc), abs(l - pc))
    return out


def atr_sma(high, low, close, n: int) -> List[Number]:
    return sma(true_ranges(high, low, close), n)


def last(series: Sequence[Number]) -> Number:
    for v in reversed(series):
        if _finite(v):
            return float(v)
    return None


def ret_n(closes: Sequence[Number], n: int, price: Number = None) -> Number:
    """ret(n) = 現價 ÷ n 個 session 前收市 − 1。"""
    if n <= 0 or len(closes) <= n:
        return None
    px = fnum(price) if price is not None else fnum(closes[-1])
    base = fnum(closes[-1 - n])
    if px is None or base is None or base == 0:
        return None
    return px / base - 1.0


def adr_pct(high, low, close, lookback: int = 20, minimum: int = 10) -> Number:
    vals = []
    for h, l, c in zip(high[-lookback:], low[-lookback:], close[-lookback:]):
        hh, ll, cc = fnum(h), fnum(l), fnum(c)
        if hh is None or ll is None or cc is None or cc == 0:
            continue
        vals.append((hh - ll) / cc * 100.0)
    if len(vals) < minimum:
        return None
    return sum(vals) / len(vals)


def avg_dollar_volume(close, volume, lookback: int = 20) -> Number:
    vals = []
    for c, v in zip(close[-lookback:], volume[-lookback:]):
        cc, vv = fnum(c), fnum(v)
        if cc is None or vv is None:
            continue
        vals.append(cc * vv)
    if len(vals) < max(5, lookback // 2):
        return None
    return sum(vals) / len(vals)


def liquidity_tier(adv: Number) -> Optional[str]:
    if adv is None:
        return None
    if adv >= 500_000_000:
        return "Superliquid"
    if adv >= 100_000_000:
        return "Liquid"
    return "Watch"


def dist_52w(price: Number, highs: Sequence[Number], lookback: int = 252) -> Number:
    px = fnum(price)
    window = [fnum(h) for h in highs[-lookback:]]
    window = [h for h in window if h is not None]
    if px is None or len(window) < 20:
        return None
    hi = max(window)
    if hi == 0:
        return None
    return px / hi - 1.0


def pivot_high(highs: Sequence[Number], lookback: int = 20) -> Number:
    """前 20 日（唔計今日）最高。"""
    if len(highs) < 2:
        return None
    window = [fnum(h) for h in highs[-(lookback + 1):-1]]
    window = [h for h in window if h is not None]
    if len(window) < lookback:
        return None
    return max(window)


def ext_value(price: Number, sma50: Number, atr14: Number) -> Number:
    """EXT = ((價 − SMA50) ÷ SMA50) ÷ (ATR14 ÷ 價) = %Gain From MA ÷ ATR%。"""
    px, ma, atr = fnum(price), fnum(sma50), fnum(atr14)
    if px is None or ma is None or atr is None or ma == 0 or px == 0 or atr == 0:
        return None
    gain = (px - ma) / ma
    atr_pct = atr / px
    return gain / atr_pct


def ext_zone(ext: Number) -> Optional[str]:
    if ext is None:
        return None
    if ext < 0:
        return "neg"
    if ext <= 2:
        return "green"
    if ext <= 4:
        return "yellow"
    if ext <= 7:
        return "extended"
    return "orange"


def rs_n(stock_ret: Number, spy_ret: Number) -> Number:
    """RS(n) = 個股 ret(n) − SPY ret(n)，單位百分點。"""
    a, b = fnum(stock_ret), fnum(spy_ret)
    if a is None or b is None:
        return None
    return (a - b) * 100.0


def rs_composite(rs1m: Number, rs3m: Number, rs6m: Number) -> Number:
    a, b, c = fnum(rs1m), fnum(rs3m), fnum(rs6m)
    if a is None or b is None or c is None:
        return None
    return a * 0.5 + b * 0.3 + c * 0.2


def percentile_0_99(value: Number, pool: Sequence[Number]) -> Number:
    """全池百分位 0–99。只用有分數嘅樣本；樣本 < 2 則無分。"""
    v = fnum(value)
    scored = [float(x) for x in pool if _finite(x)]
    if v is None or len(scored) < 2:
        return None
    below = sum(1 for x in scored if x < v)
    equal = sum(1 for x in scored if x == v)
    # 平均名次，避免同分全部頂到 99
    rank = below + (equal - 1) / 2.0
    return max(0.0, min(99.0, rank / (len(scored) - 1) * 99.0))


def rs_line(stock_closes: Sequence[Number], spy_closes: Sequence[Number]) -> List[Number]:
    n = min(len(stock_closes), len(spy_closes))
    out: List[Number] = []
    for i in range(-n, 0):
        s, b = fnum(stock_closes[i]), fnum(spy_closes[i])
        if s is None or b is None or b == 0:
            out.append(None)
        else:
            out.append(s / b)
    return out


def rs_new_high(line: Sequence[Number], lookback: int = 252, minimum: int = 20) -> Optional[bool]:
    """RS 線高過前 lookback session 最高（唔計今日）。短歷史用上市以來，至少 20 日。"""
    if len(line) < minimum + 1 or not _finite(line[-1]):
        return None
    prior = [fnum(x) for x in line[:-1]]
    prior = [x for x in prior if x is not None]
    if len(prior) < minimum:
        return None
    window = prior[-lookback:]
    return float(line[-1]) > max(window)


def blue_dot(rs_nh: Optional[bool], dist52: Number) -> Optional[bool]:
    """藍點 NHBP：RS NH 但價仍低過 52 週高 0.5% 以上。"""
    if rs_nh is None or dist52 is None:
        return None
    return bool(rs_nh) and dist52 < -0.005


def rs_thrust(stock_closes, spy_closes, days: int = 20) -> Number:
    if len(stock_closes) < days + 1 or len(spy_closes) < days + 1:
        return None
    wins = 0
    seen = 0
    for i in range(-days, 0):
        s0, s1 = fnum(stock_closes[i - 1]), fnum(stock_closes[i])
        b0, b1 = fnum(spy_closes[i - 1]), fnum(spy_closes[i])
        if None in (s0, s1, b0, b1) or s0 == 0 or b0 == 0:
            continue
        seen += 1
        if (s1 / s0 - 1.0) > (b1 / b0 - 1.0):
            wins += 1
    if seen < days:
        return None
    return wins / seen


def alpha_days(line: Sequence[Number], ma_n: int = 20) -> Optional[int]:
    ma = sma(line, ma_n)
    if not _finite(line[-1]) or not _finite(ma[-1]):
        return None
    n = 0
    for i in range(len(line) - 1, -1, -1):
        if not _finite(line[i]) or not _finite(ma[i]):
            break
        if float(line[i]) > float(ma[i]):
            n += 1
        else:
            break
    return n


def tight_score(high, low, atr50: Number) -> Number:
    """TIGHT = clamp(100 × (1 − (10 日高低盒 ÷ ATR50) ÷ 6), 0, 100)。"""
    if atr50 is None or atr50 == 0 or len(high) < 10 or len(low) < 10:
        return None
    hs = [fnum(h) for h in high[-10:]]
    ls = [fnum(l) for l in low[-10:]]
    if any(v is None for v in hs + ls):
        return None
    box = max(hs) - min(ls)
    raw = 100.0 * (1.0 - (box / atr50) / 6.0)
    return max(0.0, min(100.0, raw))


def range_10_pct(high, low, price: Number) -> Number:
    px = fnum(price)
    if px is None or px == 0 or len(high) < 10:
        return None
    hs = [fnum(h) for h in high[-10:]]
    ls = [fnum(l) for l in low[-10:]]
    if any(v is None for v in hs + ls):
        return None
    return (max(hs) - min(ls)) / px * 100.0


def is_loose(range10: Number, adr: Number) -> Optional[bool]:
    if range10 is None or adr is None:
        return None
    return range10 > 3.2 * adr


def rvol50(volumes: Sequence[Number]) -> Number:
    """今日量 ÷ 前 50 日平均量（唔計今日）。"""
    if len(volumes) < 51 or not _finite(volumes[-1]):
        return None
    prior = [fnum(v) for v in volumes[-51:-1]]
    if any(v is None for v in prior):
        return None
    avg = sum(prior) / 50.0
    if avg == 0:
        return None
    return float(volumes[-1]) / avg


def rvol20_edge(volumes: Sequence[Number]) -> Number:
    """EDGE 專用：今日量 ÷ 20 日平均量（含今日）。Phase 1 只預備，唔顯示 EDGE。"""
    if len(volumes) < 20 or not _finite(volumes[-1]):
        return None
    window = [fnum(v) for v in volumes[-20:]]
    if any(v is None for v in window):
        return None
    avg = sum(window) / 20.0
    if avg == 0:
        return None
    return float(volumes[-1]) / avg


def stage_of(price: Number, sma150: Number, sma150_20ago: Number, atr14: Number) -> str:
    px, ma, prev, atr = fnum(price), fnum(sma150), fnum(sma150_20ago), fnum(atr14)
    if None in (px, ma, prev, atr) or atr == 0:
        return "S0"
    slope = (ma - prev) / atr
    if px > ma and slope > 0.3:
        return "S2"
    if px > ma:
        return "S3"
    if px <= ma and (slope < -0.3 or (ma - px) > 2 * atr):
        return "S4"
    return "S1"


def grade_of(ext: Number, rvol: Number, dist52: Number, atr_pct: Number) -> Optional[str]:
    if ext is None:
        return None
    if ext > 4:
        return "D"
    score = 0
    if 0 <= ext <= 2:
        score += 3
    elif 2 < ext <= 4:
        score += 2
    if rvol is not None:
        if rvol >= 2:
            score += 2
        elif rvol >= 1.2:
            score += 1
    if dist52 is not None:
        # dist52 係小數，−5% = −0.05
        if dist52 >= -0.05:
            score += 2
        elif dist52 >= -0.12:
            score += 1
    if atr_pct is not None and 2 <= atr_pct <= 8:
        score += 1
    if score >= 7:
        return "A+"
    if score >= 5:
        return "A"
    if score >= 3:
        return "B"
    return "C"


def focus_state(ext: Number, dist_ema21_atr: Number, grade: Optional[str]) -> Optional[str]:
    if ext is None:
        return None
    if ext > 4:
        return "EXTENDED"
    if dist_ema21_atr is not None and dist_ema21_atr >= 0 and grade not in (None, "C"):
        return "FOCUS"
    return "STALK"


def bucket_of(rs: Number, above_ema9w: Optional[bool], ext: Number, stage: str) -> Optional[str]:
    if rs is None or ext is None or above_ema9w is None:
        return None
    if rs >= 70 and above_ema9w and ext > -1:
        return "Leading"
    if rs < 40 or stage == "S4":
        return "Lagging"
    return "Mediocre"


def ema_stack(ema9: Number, ema21: Number, ema50: Number, ema9_prev: Number, ema21_prev: Number) -> Optional[str]:
    """Lead = 9>21>50 且 9/21 向上。Lag 自建：9<21<50 且 9/21 向下。其餘 Mediocre。"""
    vals = [fnum(x) for x in (ema9, ema21, ema50, ema9_prev, ema21_prev)]
    if any(v is None for v in vals):
        return None
    e9, e21, e50, p9, p21 = vals
    rising = e9 > p9 and e21 > p21
    falling = e9 < p9 and e21 < p21
    if e9 > e21 > e50 and rising:
        return "Lead"
    if e9 < e21 < e50 and falling:
        return "Lag"
    return "Mediocre"


def rs_weak(rs1m: Number, rs3m: Number) -> Optional[bool]:
    if rs1m is None or rs3m is None:
        return None
    return rs1m <= 0 and rs3m <= 0


def shares_for(capital: float, risk_pct: float, entry: Number, stop: Number, brake: bool = False) -> Optional[int]:
    """股數 = floor(本金 × 風險% ÷ 每股風險)，再 cap 單一倉位 ≤ 本金 25%。煞車時風險減半。"""
    if entry is None or stop is None:
        return None
    risk_ps = abs(float(entry) - float(stop))
    if risk_ps <= 0 or capital <= 0 or risk_pct <= 0:
        return None
    rp = risk_pct / 100.0
    if brake:
        rp *= 0.5
    raw = math.floor(capital * rp / risk_ps)
    cap = math.floor(capital * 0.25 / float(entry)) if entry else 0
    return max(0, min(raw, cap))


def price_at_ext(sma50: Number, atr14: Number, ext: float = 7.0) -> Number:
    """解 EXT=7：P = (MA + √(MA² + 4·EXT·MA·ATR)) / 2。EXT=7 時 4·7=28。"""
    ma, atr = fnum(sma50), fnum(atr14)
    if ma is None or atr is None or ma <= 0 or atr <= 0:
        return None
    disc = ma * ma + 4.0 * ext * ma * atr
    if disc < 0:
        return None
    return (ma + math.sqrt(disc)) / 2.0


def third_friday(year: int, month: int) -> int:
    import datetime as dt
    d = dt.date(year, month, 1)
    # Friday = 4
    shift = (4 - d.weekday()) % 7
    first_friday = 1 + shift
    return first_friday + 14


def is_quad_witching(day) -> bool:
    return day.month in (3, 6, 9, 12) and day.day == third_friday(day.year, day.month)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))
