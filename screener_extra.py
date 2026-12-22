# -*- coding: utf-8 -*-
"""screener_extra.py — 喺 screener_cache.py 之後跑，補齊 Stock Screener 需要嘅欄位。

做四件事，全部只讀既有產物、唔改 screener_cache.py：
  ① 公司名（TradingView description，一次 query）
  ② 風控欄位：止蝕價／止蝕類別／風險%（3% 上限，10 日低點只在更緊且 <0.60 ATR 才用）
  ③ tag：HTF、沙灘球（讀 trading-os/output/*.json）
  ④ 輸出 Stock Wall 圖表包（45 根日線，delta 編碼）＋ 最近 6 個交易日快照

輸出
  data/screener.json            原地補充欄位（唔刪任何舊欄位）
  data/wall_series.json         Stock Wall 用
  data/screener_hist/<date>.json 日期切換用

⚠ 缺失唔等於 0：冇數就唔寫該欄（前端顯示 —）。
"""
from __future__ import annotations

import bisect
import io
import json
import os
import sys
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SCREENER = os.path.join(DATA, "screener.json")
OHLC = os.path.join(DATA, "screener_ohlc.pkl")
WALL = os.path.join(DATA, "wall_series.json")
HIST = os.path.join(DATA, "screener_hist")
TO = r"C:\Users\rain0\trading-os"
HTF = os.path.join(TO, "output", "htf_flag.json")
BB = os.path.join(TO, "output", "beachball.json")

WALL_BARS = 45
HIST_DAYS = 6
MIN_BARS = 60
STOP_PCT = 0.03          # 同 daily_plan.STOP_PCT
LOD_MAX_ATR = 0.60       # 同 daily_plan.LOD_MAX_ATR


def log(*a):
    print(*a, flush=True)


def _jload(p, d):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return d


def _names(tickers):
    try:
        from tradingview_screener import Query, col
        _, df = (Query().set_markets("america")
                 .select("name", "description")
                 .where(col("type") == "stock",
                        col("exchange").isin(["NASDAQ", "NYSE", "AMEX"]),
                        col("close") > 3)
                 .limit(20000)).get_scanner_data()
        m = {str(r["name"]).upper(): (r.get("description") or "")
             for r in df.to_dict("records")}
        hit = sum(1 for t in tickers if m.get(t))
        return {t: m.get(t, "") for t in tickers}, f"公司名 {hit}/{len(tickers)}"
    except Exception as e:                                     # noqa: BLE001
        return {}, f"⚠ 公司名拿唔到：{type(e).__name__}"


def _tag_src():
    h, b = {}, {}
    for r in (_jload(HTF, {}) or {}).get("rows") or []:
        t = str(r.get("ticker") or "").upper()
        if t:
            h[t] = str(r.get("rule") or r.get("tag") or "")
    for r in (_jload(BB, {}) or {}).get("rows") or []:
        t = str(r.get("ticker") or "").upper()
        if t:
            b[t] = r.get("ball")
    return h, b


def _ohlc(df):
    c = df["Close"].astype(float)
    h = df["High"].astype(float)
    l = df["Low"].astype(float)
    v = df["Volume"].astype(float) if "Volume" in df else None
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr14 = float(tr.rolling(14).mean().iloc[-1])
    atr50 = float(tr.tail(50).mean())
    if not (atr14 > 0 and atr50 > 0):
        return None
    px = float(c.iloc[-1])
    sma50 = float(c.tail(50).mean())
    e21 = float(c.ewm(span=21, adjust=False).mean().iloc[-1])
    sma200 = float(c.tail(200).mean()) if len(c) >= 200 else None
    s50_prev = float(c.iloc[-70:-20].tail(50).mean()) if len(c) >= 70 else None
    box = float(h.tail(10).max() - l.tail(10).min())
    o = {
        "close": round(px, 2),
        "atr_usd": round(atr14, 3),
        "atr_pct": round(atr14 / px * 100, 2),
        "adr": round(atr50 / px * 100, 2),
        "atrx": round((px - sma50) / atr14, 2),
        "d21": round((px - e21) / atr14, 2),
        "box_atr": round(box / atr50, 2),
        "tight": round(max(0.0, min(100.0, 100.0 * (1 - (box / atr50) / 6.0))), 1),
        "pivot": round(float(h.tail(20).max()), 2),
        "low10": round(float(l.tail(10).min()), 2),
        "hi52": round(float(c.tail(252).max()), 2),
        "above50": 1 if px > sma50 else 0,
        "ma50_up": 1 if s50_prev and sma50 > s50_prev else 0,
        "chg1d": round(px / float(c.iloc[-2]) * 100 - 100, 2) if len(c) >= 2 else None,
    }
    o["dist_pivot"] = round((px / o["pivot"] - 1) * 100, 2)
    o["d52w"] = round((px / o["hi52"] - 1) * 100, 2)
    o["newhi"] = 1 if o["d52w"] >= -0.5 else 0
    # ── iain 6：EMA 多頭排列（9>21>50）＋ Pocket Pivot（2026-11-15）──
    e9 = float(c.ewm(span=9, adjust=False).mean().iloc[-1])
    e21v = float(c.ewm(span=21, adjust=False).mean().iloc[-1])
    o["ema9"] = round(e9, 2)
    o["d9"] = round((px - e9) / atr14, 2)
    o["ema21"] = round(e21v, 2)
    o["stack"] = 1 if (px > e9 > e21v > sma50) else 0
    pocket, pdays = 0, None
    if len(c) >= 12 and v is not None:
        prev_c = float(c.iloc[-2])
        vols = [float(x) for x in v.iloc[-12:-1]]
        if vols and float(v.iloc[-1]) > max(vols) and px > prev_c:
            if (px - e21v) / atr14 <= 2.0 and px <= o["pivot"] * 1.005:
                pocket, pdays = 1, 0
        if not pocket:
            for k in range(1, 4):
                i = len(c) - 1 - k
                if i < 12:
                    break
                vv = [float(x) for x in v.iloc[i - 10:i]]
                if vv and float(v.iloc[i]) > max(vv) and float(c.iloc[i]) > float(c.iloc[i - 1]):
                    if (float(c.iloc[i]) - e21v) / atr14 <= 2.0:
                        pocket, pdays = 1, k
                        break
    o["pocket"] = pocket
    o["pocket_days"] = pdays
    o["stage"] = ("?" if sma200 is None else
                  "UP" if (px > sma50 > sma200 and o["ma50_up"]) else
                  "DOWN" if (px < sma50 and sma200 and px < sma200) else "MIXED")
    # 止蝕：3% 係上限；10 日低點只在（低於入場 + 緊過 3% + 距入場 < 0.60 ATR）才替代
    pct_stop = px * (1 - STOP_PCT)
    stop, kind = pct_stop, "3%"
    if pct_stop < o["low10"] < px and (px - o["low10"]) / atr14 < LOD_MAX_ATR:
        stop, kind = o["low10"], "LOD"
    o["stop"] = round(stop, 2)
    o["stop_pct"] = round((px - stop) / px * 100, 2)
    o["stop_kind"] = kind
    pf = {}
    for n, dd in ((5, "1w"), (21, "1m"), (63, "3m"), (126, "6m"), (252, "1y")):
        if len(c) > n:
            pf[dd] = round(float(c.iloc[-1] / c.iloc[-1 - n] - 1) * 100, 1)
    o["perf"] = pf
    if v is not None and len(v) >= 10:
        o["dvol_m"] = round(float(px * v.tail(10).mean()) / 1e6, 1)
    return o


def _rsw(df, spy_c):
    if spy_c is None or df is None:
        return None
    c = df["Close"].astype(float)
    ex = {}
    for k, dd in ((63, "3m"), (126, "6m"), (189, "9m"), (252, "12m")):
        if len(c) > k and len(spy_c) > k:
            ex[dd] = ((float(c.iloc[-1] / c.iloc[-1 - k] - 1))
                      - float(spy_c.iloc[-1] / spy_c.iloc[-1 - k] - 1)) * 100
    if len(ex) < 4:
        return None
    return 0.4 * ex["3m"] + 0.2 * ex["6m"] + 0.2 * ex["9m"] + 0.2 * ex["12m"]


def _rs_pct(rows):
    vals = sorted(r["_rsw"] for r in rows if r.get("_rsw") is not None)
    nv = len(vals)
    for r in rows:
        w = r.pop("_rsw", None)
        if w is not None and nv:
            r["rs"] = int(round(100 * bisect.bisect_left(vals, w) / max(1, nv - 1)))


_IND_RS = {}


def _ind_rs_map() -> dict:
    """行業 → RS（0–100）。讀最新一份 output/industry_rs_*.json。"""
    global _IND_RS
    if _IND_RS:
        return _IND_RS
    import glob
    try:
        fs = sorted(glob.glob(os.path.join(HERE, "output", "industry_rs_*.json")))
        if fs:
            d = _jload(fs[-1], {}) or {}
            for x in d.get("rows") or []:
                ind = (x.get("industry") or "").strip()
                if ind and x.get("rs") is not None:
                    _IND_RS[ind] = float(x["rs"])
    except Exception:                                        # noqa: BLE001
        pass
    return _IND_RS



def _peg_members():
    """PEG 清單（peg_page 同一份季度凍結名單，唔另設一套）。"""
    try:
        with io.open(os.path.join(DATA, "peg_quarter.json"), encoding="utf-8") as f:
            return set(json.load(f).get("members") or [])
    except (OSError, ValueError):
        return set()



# ── YOYO Ball（2026-12-06 Desmond：加 setup 入 Scanner）──
# 規則同 trading-os/yoyo_ball.py 一模一樣（MACD 6/20/9 柱轉向 + 9/21EMA 交叉
# + 之前 20 日曾經過熱 2 ATR + RVOL ≥ 1.5），唔另設一套數。
YOYO_FAST, YOYO_SLOW, YOYO_SIG, YOYO_EXT, YOYO_RVOL = 6, 20, 9, 2.0, 1.5



def _stage(df):
    """S1–S4（同 stage_theme.py 同一條式）：MA150 + ATR 斜率，dist<-2ATR 當下跌。"""
    try:
        if df is None or len(df) < 170:
            return None
        c = df["Close"].astype(float)
        h = df["High"].astype(float)
        l = df["Low"].astype(float)
        ma = c.rolling(150).mean()
        atr = (h - l).rolling(14).mean()
        a = float(atr.iloc[-1])
        if not (a > 0) or ma.iloc[-1] != ma.iloc[-1]:
            return None
        s20 = (float(ma.iloc[-1]) - float(ma.iloc[-21])) / a
        s60 = (float(ma.iloc[-1]) - float(ma.iloc[-61])) / a
        trend = 0.6 * s20 + 0.4 * s60
        px = float(c.iloc[-1])
        dist = (px - float(ma.iloc[-1])) / a
        up = trend > 0.4
        dn = trend < -0.4
        if px > float(ma.iloc[-1]):
            return "S2" if up else "S3"
        return "S4" if (dn or dist < -2) else "S1"
    except Exception:                                        # noqa: BLE001
        return None


def _yoyo(df, window=3):
    """回傳 True = 最近 window 根日線出現過 YOYO 多頭訊號。"""
    if df is None or len(df) < 80:
        return False
    c = df["Close"].astype(float)
    if "Volume" not in df.columns:
        return False
    e9 = c.ewm(span=9, adjust=False).mean()
    e21 = c.ewm(span=21, adjust=False).mean()
    dif = c.ewm(span=YOYO_FAST, adjust=False).mean() - c.ewm(span=YOYO_SLOW, adjust=False).mean()
    hist = dif - dif.ewm(span=YOYO_SIG, adjust=False).mean()
    tr = (df["High"] - df["Low"]).astype(float)
    atr = tr.rolling(14).mean()
    ext = (c - e21) / atr.replace(0, float("nan"))
    vol = df["Volume"].astype(float)
    rv = vol / vol.rolling(50).mean()
    hit = False
    for k in range(1, window + 1):
        i = len(c) - k
        if i < 40:
            break
        if not (hist.iloc[i - 1] < 0 <= hist.iloc[i]):
            continue
        if not (e9.iloc[i] > e21.iloc[i]):
            continue
        if float(ext.iloc[max(0, i - 20):i].min()) > -YOYO_EXT:
            continue
        if float(rv.iloc[i] or 0) < YOYO_RVOL:
            continue
        hit = True
        break
    return hit


import tsf_presets as _tsf


def _tags(r, htf, bb):
    t = []
    rs, d52, tg, rv = r.get("rs"), r.get("d52w"), r.get("tight"), r.get("rvol")
    dp, d21 = r.get("dist_pivot"), r.get("d21")
    if rs is not None and rs >= 90 and d52 is not None and d52 >= -10:
        t.append("領導")
    if r.get("newhi"):
        t.append("新高")
    if dp is not None and dp >= -0.3 and (rv or 0) >= 1.5:
        t.append("突破")
    if d21 is not None and -0.5 <= d21 <= 0.5 and (rs or 0) >= 75 and r.get("above50") == 1:
        t.append("回調")
    if tg is not None and tg >= 45 and d52 is not None and d52 >= -15:
        t.append("收縮")
    if r.get("rsline_newhi"):
        t.append("RS新高")
    # ── 2026-12-12 Desmond：「Scan 加返 RS Before Price」──
    #   判定唯一實作 = rs_before_price.hit()；main() 已逐隻計好寫落 r["rbp"]。
    if r.get("rbp"):
        t.append("RS Before Price")
    # ── 2026-12-05 Desmond：Inside Bar（今日高低都收窄喺昨日之內）──
    if r.get("ib"):
        t.append("IB")
    if r.get("ib2"):
        t.append("IB2")
    # ── 2026-12-06 Desmond：PEG 清單併入 Scanner（同一個 tag，preset 直接篩）──
    if r.get("t") in _peg_members():
        t.append("PEG")
    if r.get("yoyo"):
        t.append("YOYO")
    # ── 2026-12-06 Desmond：TSFscreener 18 個 preset（規則見 tsf_presets.py）──
    t.extend(r.get("_tsf") or [])
    # 行業 RS 由 industry_rs 對落（唔係自己再算一套）
    _irs = _ind_rs_map().get((r.get("industry") or "").strip())
    if _irs is not None:
        r["indrs"] = round(_irs, 0)
    # ── M.E.T.A.（J Law: Multiple Edge Trading Area，多重優勢進場點）──
    # 每多一個「獨立」優勢同時指向同一價位，機率越高；J Law 要求 3–5 個。
    # 呢度用我哋已經計好嘅訊號做 edges，唔另設一套數：
    #   ① 貼 21EMA（±0.5 ATR）      ② RS ≥90        ③ TIGHT ≥45
    #   ④ 距 52 高 ≥ −10            ⑤ 突破位 + RVOL  ⑥ Inside Bar
    #   ⑦ 板塊 RS ≥ 80（行業共振）
    _e = 0
    if d21 is not None and -0.5 <= d21 <= 0.5:
        _e += 1
    if (rs or 0) >= 90:
        _e += 1
    if (tg or 0) >= 45:
        _e += 1
    if d52 is not None and d52 >= -10:
        _e += 1
    if dp is not None and dp >= -0.3 and (rv or 0) >= 1.5:
        _e += 1
    if r.get("ib"):
        _e += 1
    if (r.get("indrs") or 0) >= 80:
        _e += 1
    r["meta_n"] = _e
    if _e >= 3:
        t.append(f"META{_e}")
        if (r.get("indrs") or 0) >= 80:
            t.append("JLAW")
    # ── IAIN6（2026-11-15，iain @ohiain 六工具蒸餾）──
    # 1) close > 9EMA > 21EMA > 50MA（多頭排列）
    # 2) 距 52 週高 ≥ −3%（貼新高）
    # 3) ADR% ≥ 3%（波動夠）
    # 4) 10 日平均成交額 ≥ $50M（流動性）
    # 5) RS ≥ 80
    # 6) ATRX ≤ 10（未過度延伸）；且 (近 3 日 pocket pivot) 或 (距 21EMA ±0.5 ATR)
    adr = r.get("adr")
    if (r.get("stack") == 1
            and d52 is not None and d52 >= -3
            and adr is not None and adr >= 3
            and (r.get("dvol_m") or 0) >= 50
            and (rs or 0) >= 80
            and r.get("atrx") is not None and r["atrx"] <= 10
            and (r.get("pocket") == 1 or (d21 is not None and -0.5 <= d21 <= 0.5))):
        t.append("IAIN6")
    if r.get("pocket") == 1:
        t.append("Pocket")
    if r["t"] in htf:
        t.append("HTF")
    if r["t"] in bb:
        t.append("沙灘球")
    return t


def _enc(df, n=WALL_BARS):
    """o,h,l,c 用「同前一根收市嘅差」壓縮；第 5 個值 = 成交量（百萬股，絕對值）。"""
    d = df.tail(n)
    prev, out = None, []
    vols = d["Volume"] if "Volume" in d.columns else None
    for i, (o, h, l, c) in enumerate(zip(d["Open"], d["High"], d["Low"], d["Close"])):
        # 第一根一定要用 0（絕對值）：dec() 對第一根都係 base=0，
        # 之前用 c 做 base → 解碼出嚟變咗「相對窗口起點嘅升跌」，Y 軸會出現負數。
        base = prev if prev is not None else 0.0
        q = [round(float(x) * 100) for x in (o, h, l, c)]
        b = round(float(base) * 100)
        try:
            v = int(round(float(vols.iloc[i]) / 1e6)) if vols is not None else 0
        except (TypeError, ValueError, IndexError):
            v = 0
        out.append("%d,%d,%d,%d,%d" % (q[0] - b, q[1] - b, q[2] - b, q[3] - b, v))
        prev = c
    return ";".join(out)


def _runs(flags, minlen=5, keep=3):
    """連續 True 區段（index 清單）→ [(i0, i1), ...]，只留最後 keep 段。"""
    out, i0 = [], None
    for i, f in enumerate(flags):
        if f and i0 is None:
            i0 = i
        elif not f and i0 is not None:
            if i - i0 >= minlen:
                out.append((i0, i - 1))
            i0 = None
    if i0 is not None and len(flags) - i0 >= minlen:
        out.append((i0, len(flags) - 1))
    return out[-keep:]


def _wall_extra(df, spy_c, n=WALL_BARS):
    """SMA50 / NHBP / EXT>6 (x6) / EXT<2 (x2) / RS 線值 / base 區段 / RS base 區段。"""
    try:
        c = df["Close"].astype(float)
    except (KeyError, ValueError):
        return {}
    s50 = c.rolling(50).mean().tail(n)
    x6, x2, base_r, rsbase_r, rs_out = "", "", [], [], ""
    try:
        hi = df["High"].astype(float)
        lo = df["Low"].astype(float)
        pc = c.shift(1)
        tr = (hi - lo).to_frame("a").join(
            (hi - pc).abs().to_frame("b")).join(
            (lo - pc).abs().to_frame("c")).max(axis=1)
        atr = tr.rolling(14, min_periods=14).mean()
        ext = (c - s50.reindex(c.index)) / atr
        ex = ext.tail(n)
        x6 = "".join("1" if (e == e and e > 6) else "0" for e in ex)
        x2 = "".join("1" if (e == e and e < 2) else "0" for e in ex)
        # 價格 base：10 根區間 ≤ 2.2 ATR 嘅連續段（最後 3 段）
        m = min(n, len(c))
        hh = hi.tail(m).rolling(10).max()
        ll = lo.tail(m).rolling(10).min()
        aa = atr.tail(m)
        tight = ((hh - ll) / aa <= 2.2)
        tight = [bool(v) if v == v else False for v in tight]
        base_r = _runs(tight, minlen=5, keep=3)
    except (KeyError, ValueError):
        pass
    s = ",".join("" if x != x else "%.2f" % x for x in s50)
    nb = ""
    if spy_c is not None and len(c) > 25:
        try:
            sp = spy_c.reindex(c.index).ffill()
            rs = (c / sp).dropna()
            rh = rs.rolling(21, min_periods=21).max().shift(1)
            ph = c.rolling(21, min_periods=21).max().shift(1)
            fl = ((rs >= rh) & (c < ph)).tail(n)
            nb = "".join("1" if bool(x) else "0" for x in fl)
            # RS 線（最後 n 根，以該段第一值 = 100 正規化）
            rv = rs.tail(n).astype(float)
            if len(rv):
                base = float(rv.iloc[0]) or 1.0
                rs_out = ",".join("%.1f" % (100.0 * float(v) / base) for v in rv)
                rm = rv.rolling(10).max(); rn = rv.rolling(10).min()
                rs_tight = [bool(v) if v == v else False
                            for v in ((rm - rn) / rv.rolling(10).mean() <= 0.05)]
                rsbase_r = _runs(rs_tight, minlen=5, keep=2)
        except (KeyError, ValueError):
            pass
    return {"s50": s, "nb": nb, "x6": x6, "x2": x2, "rs": rs_out,
            "base": base_r, "rsbase": rsbase_r}


def main():
    t0 = time.time()
    d = _jload(SCREENER, {})
    rows = d.get("rows") or []
    if not rows:
        log("✗ 冇 data/screener.json（先跑 screener_cache.py）")
        return 1
    if not os.path.exists(OHLC):
        log("✗ 冇 data/screener_ohlc.pkl")
        return 1
    db = pd.read_pickle(OHLC) or {}
    spy = db.get("_SPY")
    spy_c = spy["Close"] if spy is not None and "Close" in spy else None
    tickers = [r["t"] for r in rows if r.get("t")]

    # ── RS Before Price（rs_before_price.hit = 唯一判定，唔准自己再寫一套）──
    rbp = set()
    _rbp = None
    if spy_c is not None:
        try:
            import rs_before_price as _rbp
        except Exception as _e:                                  # noqa: BLE001
            _rbp = None
            log(f"  ⚠ RS Before Price 判定載入失敗：{type(_e).__name__}")
        if _rbp is not None:
            for _t, _df in db.items():
                if _t.startswith("_") or "Close" not in getattr(_df, "columns", []):
                    continue
                try:
                    if _rbp.hit(_df["Close"], spy_c):
                        rbp.add(_t)
                except Exception:                                # noqa: BLE001
                    continue
        log(f"  RS Before Price {len(rbp)} 隻")

    names, msg = _names(tickers)
    log(f"  {msg}")
    htf, bb = _tag_src()
    log(f"  HTF {len(htf)} 隻｜沙灘球 {len(bb)} 隻")

    # ① ② ③：補充現有行
    for r in rows:
        t = r["t"]
        r["name"] = names.get(t, r.get("name") or "")
        df = db.get(t)
        if df is not None and len(df) >= MIN_BARS:
            o = _ohlc(df)
            if o:
                for k, v in o.items():
                    if k != "perf":
                        r[k] = v
                    else:
                        r["perf_ohlc"] = v
        df2 = db.get(t)
        if df2 is not None and len(df2) >= 3:
            try:
                hh = df2["High"].astype(float).dropna()
                ll = df2["Low"].astype(float).dropna()
                if len(hh) >= 3 and len(ll) >= 3:
                    r["ib"] = 1 if (hh.iloc[-1] <= hh.iloc[-2]
                                    and ll.iloc[-1] >= ll.iloc[-2]) else 0
                    r["ib2"] = 1 if (hh.iloc[-1] <= hh.iloc[-2] <= hh.iloc[-3]
                                     and ll.iloc[-1] >= ll.iloc[-2] >= ll.iloc[-3]) else 0
            except (KeyError, IndexError, ValueError):
                pass
        r["rbp"] = 1 if r["t"] in rbp else 0
        r["yoyo"] = _yoyo(db.get(r["t"]))
        r["_tsf"] = _tsf.tags(db.get(r["t"]), r.get("dvol_m"))
        r["tags"] = _tags(r, htf, bb)

    d["risk"] = {"stop_pct": STOP_PCT, "lod_max_atr": LOD_MAX_ATR}
    with io.open(SCREENER, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    log(f"✓ screener.json 補齊（{len(rows)} 隻）")

    # ④ Stock Wall 圖表包
    wall = {"as_of": d.get("as_of"), "bars": WALL_BARS, "tickers": {}}
    for r in rows:
        df = db.get(r["t"])
        if df is None or len(df) < 20:
            continue
        _wx = _wall_extra(df, spy_c)
        wall["tickers"][r["t"]] = {
            "n": r.get("name") or "", "s": r.get("sector") or "",
            "i": r.get("industry") or "", "c": r.get("close"),
            "chg": r.get("chg1d"), "atr": r.get("atr_pct"), "adr": r.get("adr"),
            "rs": r.get("rs"), "ax": r.get("atrx"), "tg": r.get("tight"),
            "d52": r.get("d52w"), "p": r.get("pivot"), "st": r.get("stop"),
            "tags": r.get("tags") or [],
            "stg": _stage(db.get(r["t"])),
            "k": _enc(df),
            "s50": _wx.get("s50", ""), "nb": _wx.get("nb", ""),
            "x6": _wx.get("x6", ""), "x2": _wx.get("x2", ""),
            "rsl": _wx.get("rs", ""),
            "base": _wx.get("base", []), "rsbase": _wx.get("rsbase", []),
        }
    with io.open(WALL, "w", encoding="utf-8") as f:
        json.dump(wall, f, ensure_ascii=False, separators=(",", ":"))
    log(f"✓ wall_series.json｜{len(wall['tickers'])} 隻｜{os.path.getsize(WALL)//1024} KB")

    # ⑤ 最近 6 個交易日快照（用 OHLC 重算同一條尺）
    os.makedirs(HIST, exist_ok=True)
    dates = list(spy.index[-HIST_DAYS:]) if spy is not None else []
    made = 0
    for dd_ in dates:
        day = str(dd_)[:10]
        sc = spy["Close"].loc[:dd_] if spy is not None else None
        hrows = []
        for r in rows:
            df = db.get(r["t"])
            if df is None or len(df) < MIN_BARS:
                continue
            sub = df.loc[:dd_]
            if len(sub) < MIN_BARS or sub.index[-1] != dd_:
                continue
            o = _ohlc(sub)
            if not o:
                continue
            row = {"t": r["t"], "name": r.get("name") or "",
                   "sector": r.get("sector") or "", "industry": r.get("industry") or ""}
            row.update(o)
            row["_rsw"] = _rsw(sub, sc)
            try:
                row["rbp"] = 1 if (sc is not None and "Close" in sub
                                   and _rbp is not None and _rbp.hit(sub["Close"], sc)) else 0
            except Exception:                                    # noqa: BLE001
                row["rbp"] = 0
            hrows.append(row)
        if not hrows:
            continue
        _rs_pct(hrows)
        for row in hrows:
            row.pop("perf_ohlc", None)
            row["yoyo"] = _yoyo(db.get(row["t"]))
            row["_tsf"] = _tsf.tags(db.get(row["t"]), row.get("dvol_m"))
            row["tags"] = _tags(row, htf, bb)
        with io.open(os.path.join(HIST, f"{day}.json"), "w", encoding="utf-8") as f:
            json.dump({"as_of": day, "n": len(hrows), "rows": hrows},
                      f, ensure_ascii=False, separators=(",", ":"))
        made += 1
    log(f"✓ 歷史快照 {made} 日")
    log(f"  完成 {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
