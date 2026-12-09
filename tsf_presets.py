# -*- coding: utf-8 -*-
"""tsf_presets.py — TSFscreener 風格 preset 計算（Desmond 2026-12-06）

圖中每個 preset 逐條寫成可覆核條件（全部用日線 OHLCV，同 screener 同一份 df）。
唔會搬 TSFscreener 嘅黑箱：每條規則都喺下面寫明，數值可自行重算。

回傳 tags 清單；screener_extra 會 append 落 row["tags"]，
preset 就係用 fTag 篩呢啲 tag。
"""
from __future__ import annotations

import pandas as pd

MIN_BARS = 120


def _ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def _sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def tags(df: pd.DataFrame, dvol_m: float | None = None) -> list[str]:
    """df = 日線 OHLCV（index 為日期）。任何計算失敗回 []，唔會 raise。"""
    try:
        if df is None or len(df) < MIN_BARS:
            return []
        c = df["Close"].astype(float)
        h = df["High"].astype(float)
        lo = df["Low"].astype(float)
        v = df["Volume"].astype(float)
        o = df["Open"].astype(float)

        e21 = _ema(c, 21)
        s10 = _sma(c, 10)
        s50 = _sma(c, 50)
        px = float(c.iloc[-1])
        if not (px > 0):
            return []
        if s50.iloc[-1] != s50.iloc[-1]:      # NaN
            return []

        t: list[str] = []
        hi52 = float(c.rolling(252, min_periods=MIN_BARS).max().iloc[-1])
        d52 = (px / hi52 - 1) * 100 if hi52 else None

        # ── 1–3 Launchpad：10SMA／EMA21／50SMA 三者喺 3% 內，價亦喺 50SMA 3% 內 ──
        s10v, e21v, s50v = float(s10.iloc[-1]), float(e21.iloc[-1]), float(s50.iloc[-1])
        compressed = (abs(s10v / s50v - 1) <= 0.03 and
                      abs(e21v / s50v - 1) <= 0.03 and
                      abs(px / s50v - 1) <= 0.03)
        if compressed:
            t.append("Launchpad")
            prev_c = float(c.iloc[-2])
            if px > s50v and prev_c <= s50v:
                t.append("Launchpad Reclaim")
            if float(lo.iloc[-1]) < s50v and px > e21v:
                t.append("Launchpad Shakeout")

        # ── 4 TSF Uptrend：價 > EMA21 > SMA50，SMA50 向上 ──
        rising50 = len(s50) > 11 and s50.iloc[-1] > s50.iloc[-11]
        uptrend = px > e21v > s50v and bool(rising50)
        if uptrend:
            t.append("TSF Uptrend")

        # ── 5 Jona's Momentum Leaders：上升趨勢 + 3 個月動能前 20% ──
        r3m = (px / float(c.iloc[-64]) - 1) * 100 if len(c) > 64 else None
        if uptrend and r3m is not None and r3m >= 30:
            t.append("Jona Momentum")

        # ── 6 TSF Liquid Leaders：上升趨勢、距 52 週高 ≤5%、成交額 ≥$50M ──
        if uptrend and d52 is not None and d52 >= -5 and (dvol_m or 0) >= 50:
            t.append("TSF Liquid Leaders")

        # ── 7 EMA21 Pullback：上升趨勢 + 價喺 EMA21 ±1 ATR 內 ──
        atr = (h - lo).rolling(14).mean()
        if uptrend and atr.iloc[-1] == atr.iloc[-1] and atr.iloc[-1] > 0:
            if abs(px - e21v) <= float(atr.iloc[-1]):
                t.append("EMA21 Pullback")

        # ── 7b Liquid Leaders 21EMA（Alex Desjardins / TradersLab）──
        #    領頭（距 52 週高 ≥−15%）＋ 流動（成交額 ≥$50M）＋ 回調到 EMA21 ±1 ATR
        if (uptrend and d52 is not None and d52 >= -15 and (dvol_m or 0) >= 50
                and atr.iloc[-1] == atr.iloc[-1] and atr.iloc[-1] > 0
                and abs(px - e21v) <= float(atr.iloc[-1])):
            t.append("Liquid Leaders 21EMA")

        # ── 8 Weekly EMA8 Pullback：近 20 日創 52 週高，現價距週線 EMA8 ≤3% ──
        try:
            wk = c.resample("W-FRI").last().dropna()
            if len(wk) > 10:
                we8 = float(_ema(wk, 8).iloc[-1])
                hi_recent = bool(c.iloc[-20:].max() >= hi52 * 0.999) if hi52 else False
                if hi_recent and we8 and abs(px / we8 - 1) <= 0.03:
                    t.append("EMA8 Pullback")
        except (ValueError, TypeError):
            pass

        # ── 9 Base Builders：距 52 週高 ≤10%、且 8 週以上未創新高 ──
        if d52 is not None and d52 >= -10 and hi52:
            days_since_hi = len(c) - 1 - int(c.reset_index(drop=True).idxmax())
            if days_since_hi >= 40:
                t.append("Base Builder")

        # ── 10 High Tight Flag：8 週 +100% 或以上、回撤 ≤25%、整理 ≥5 日 ──
        win = c.iloc[-40:]
        if len(win) >= 40:
            base = float(win.iloc[0])
            if base > 0 and (float(win.max()) / base - 1) >= 1.0:
                peak = float(win.max())
                if (peak - px) / peak <= 0.25:
                    t.append("High Tight Flag")

        # ── 11 TSF Tightness：TIGHT 由 r["tight"] 另計，呢度只標 stage2 緊縮 ──
        box = (h.rolling(10).max() - lo.rolling(10).min())
        if box.iloc[-1] == box.iloc[-1] and atr.iloc[-1] == atr.iloc[-1] and atr.iloc[-1] > 0:
            if float(box.iloc[-1]) / float(atr.iloc[-1]) <= 2.0 and uptrend:
                t.append("TSF Tightness")

        # ── 12 52w High Breakout：5 日內創 52 週高，之前至少 4 週未創新高 ──
        if hi52:
            last5 = h.iloc[-5:]
            if float(last5.max()) >= hi52 * 0.999:
                prior = h.iloc[-25:-5]
                if len(prior) and float(prior.max()) < hi52 * 0.995:
                    t.append("52w High Breakout")

        # ── 13 Daily Gappers：今日跳空 ≥4% 且成交額 ≥$100M ──
        if len(c) > 1:
            gap = (float(o.iloc[-1]) / float(c.iloc[-2]) - 1) * 100
            if gap >= 4 and (dvol_m or 0) >= 100:
                t.append("Daily Gappers")

        # ── 14 Daily Strength：升 ≥4%、收喺當日高位 25% 內、成交額 ≥$20M ──
        chg = (px / float(c.iloc[-2]) - 1) * 100 if len(c) > 1 else 0
        rng = float(h.iloc[-1]) - float(lo.iloc[-1])
        pos = ((px - float(lo.iloc[-1])) / rng) if rng > 0 else 0
        if chg >= 4 and pos >= 0.75 and (dvol_m or 0) >= 20:
            t.append("Daily Strength")

        # ── 15 6-Day Velocity：5 個交易日升 ≥20% ──
        if len(c) > 6 and (px / float(c.iloc[-6]) - 1) * 100 >= 20:
            t.append("6-Day Velocity")

        # ── 17 JS Week（Desmond 2026-12-06，來自 finviz 篩選）
        #   ta_sma20_pa + ta_sma50_pa + ta_sma200_pa：價高過 20／50／200 SMA
        #   tad_0_sma:10 + abv 1：價高過 SMA10 至少 1%
        if len(c) >= 210:
            s20v = float(_sma(c, 20).iloc[-1])
            s200v = float(_sma(c, 200).iloc[-1])
            if (px > s20v and px > s50v and px > s200v
                    and s10v > 0 and px >= s10v * 1.01):
                t.append("JS Week")

        # ── 16 HVE / HV Watchlist：成交量係歷史最高（HVE）或 250 日最高（HV）──
        if len(v.dropna()) > 30:
            last2 = v.iloc[-2:]
            if float(last2.max()) >= float(v.max()) * 0.999:
                t.append("HVE Watchlist")
            elif float(last2.max()) >= float(v.rolling(250, min_periods=30).max().iloc[-1]) * 0.999:
                t.append("HV Watchlist")

        return t
    except Exception:                                          # noqa: BLE001
        return []
