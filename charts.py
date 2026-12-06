#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""charts.py — 迷你 K 線牆（一次過睇哂所有領導股嘅圖）

Desmond 2026-10-11 要求：「透過 Layer1+2 每天選股…可以可視化地一次過睇哂所有圖」。

做法：一批過用 yfinance 下載 OHLC（90 日），再純 Python 畫迷你 K 線 SVG（冇 CDN，
file:// 同 Pages 都開得）。一支 56×64px，直接 inline 落 HTML，唔係外鏈圖片。

設計契約
--------
- 唯讀：只寫自己嘅 cache/；唔會改任何實盤常數。
- 快取：`data/charts_ohlc.pkl`，1 日內唔重複下載（跟 rs_select.fetch 同一 freshness）。
- 出錯降級：yfinance 限流 / 冇咗某隻 → 嗰格顯示「—」，唔會拖死成頁。
"""
import datetime
import io
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = os.path.join(DATA, "charts_ohlc.pkl")

UP = "#3b82f6"   # Stock Wall 款式：升 = 藍
DN = "#ec4899"   # 跌 = 粉紅
GRID = "#24365a"


def log(*a):
    print(*a, flush=True)



def _us_open():
    """美股 regular session 開緊？（09:30–16:00 ET）"""
    try:
        from zoneinfo import ZoneInfo
        n = datetime.datetime.now(ZoneInfo("America/New_York"))
    except Exception:                                        # noqa: BLE001
        return False
    if n.weekday() >= 5:
        return False
    m = n.hour * 60 + n.minute
    return 9 * 60 + 30 <= m < 16 * 60

def fetch(tickers, maxage_days=1):
    """一批過下載 OHLC。命中快取（1 日內）就直接用。"""
    import pandas as pd
    import yfinance as yf
    tickers = sorted(set(t for t in tickers if t))
    if os.path.exists(CACHE):
        try:
            d = pd.read_pickle(CACHE)
            have = set(d.columns.get_level_values(0))
            last = d.index[-1].date()
            need = set(tickers) - have
            if not need and (datetime.date.today() - last).days <= maxage_days:
                # ★ 同日開市中：快取超過 30 分鐘就要重抓，否則 22:40 同 04:45
                #   兩次 rebuild 會用同一份早上嘅價，EXT 就會停留喺舊值。
                _fresh = True
                if (datetime.date.today() - last).days == 0 and _us_open():
                    try:
                        _fresh = (time.time() - os.path.getmtime(CACHE)) < 1800
                    except OSError:
                        _fresh = False
                if _fresh:
                    log(f"  圖表快取命中（{len(have)} 隻，至 {last}）")
                    return d
                log("  開市中，快取過期 → 重新下載")
        except Exception:                                    # noqa: BLE001
            pass
    if not tickers:
        return None
    log(f"  yfinance 下載 {len(tickers)} 隻 OHLC…")
    end = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    # ★ 2026-10-20 修 bug：原本 hardcode start="2026-07-01" 只有 77 日，
    #   令 6月/1年 表現、52週距高 永遠算唔到（stats_lookup 出 None）。
    #   改抓 2 年，令所有週期都有數。
    d = yf.download(tickers, period="2y", end=end, interval="1d",
                    auto_adjust=False, progress=False, group_by="ticker", threads=True)
    if d is None or d.empty:
        return None
    os.makedirs(DATA, exist_ok=True)
    d.to_pickle(CACHE)
    log(f"  下載完成：{len(set(d.columns.get_level_values(0)))} 隻，最後 {d.index[-1].date()}")
    return d


def adr_pct(ohlc, n=14):
    import pandas as pd
    try:
        h, l, c = ohlc["High"], ohlc["Low"], ohlc["Close"]
        tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()],
                       axis=1).max(axis=1)
        a = tr.rolling(n).mean()
        return float((a.iloc[-1] / c.iloc[-1] * 100)) if c.iloc[-1] else None
    except Exception:                                        # noqa: BLE001
        return None


def render_mini(ohlc, n=40, w=58, h=64, spy=None):
    """畫一支迷你 K 線 SVG。回傳 (svg, adr)。"""
    import numpy as np
    try:
        f = ohlc.dropna(subset=["Open", "High", "Low", "Close"]).tail(n)
    except Exception:                                        # noqa: BLE001
        return None, None
    if len(f) < 5:
        return None, None
    o, hh, ll, c = f["Open"], f["High"], f["Low"], f["Close"]
    # EMA 要用「全條歷史」種子再切尾部；喺 tail(40) 上 rolling(50) 只會得到 NaN
    # （原本條 SMA50 就係咁：計足咁耐，但一次都冇畫過）。
    full_c = ohlc["Close"].dropna()
    e10 = full_c.ewm(span=10, adjust=False).mean().reindex(f.index)
    e20 = full_c.ewm(span=20, adjust=False).mean().reindex(f.index)
    sma50 = (full_c.rolling(50).mean().reindex(f.index)
             if len(full_c) >= 50 else None)
    lo = float(ll.min())
    hi = float(hh.max())
    rg = (hi - lo) or 1
    pad = 2
    pw = w - 2 * pad
    ph = h - 2 * pad
    bw = max(1.0, pw / len(f) * 0.6)
    out = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'xmlns="http://www.w3.org/2000/svg">']

    def X(i):
        return pad + (i + 0.5) / len(f) * pw

    def Y(v):
        return pad + (1 - (v - lo) / rg) * ph

    # MA 線：50SMA 淡、20EMA 紫、10EMA 黃（顏色同「主題」卡片一致）
    def _line(series, colour, width, op):
        if series is None:
            return
        pts = []
        for i, (idx, v) in enumerate(series.items()):
            if not math.isfinite(v):
                pts.append("")
                continue
            pts.append(f"{X(i):.0f},{Y(v):.0f}")
        if sum(1 for q in pts if q) > 1:
            out.append(f'<polyline points="{" ".join(q for q in pts if q)}" '
                       f'fill="none" stroke="{colour}" stroke-width="{width}" '
                       f'opacity="{op}"/>')

    _line(sma50, "#8ea0bf", 1, 0.28)
    _line(e20, "#a78bfa", 1, 0.85)
    _line(e10, "#f5c542", 1, 0.95)
    # K 線
    for i in range(len(f)):
        x = X(i)
        col = UP if c.iloc[i] >= o.iloc[i] else DN
        out.append(f'<line x1="{x:.0f}" y1="{Y(hh.iloc[i]):.0f}" '
                   f'x2="{x:.0f}" y2="{Y(ll.iloc[i]):.0f}" stroke="{col}" '
                   f'stroke-width="1"/>')
        yo, yc = Y(o.iloc[i]), Y(c.iloc[i])
        top, bot = min(yo, yc), max(yo, yc)
        hhpx = max(1.0, bot - top)
        out.append(f'<rect x="{x - bw/2:.0f}" y="{top:.0f}" width="{bw:.0f}" '
                   f'height="{hhpx:.0f}" fill="{col}"/>')
    # NHBP（new high before price）：RS 線創 20 日新高、價格未創新高 → 底部藍點。
    # 只喺有 SPY 嘅時候畫，否則靜靜略過（唔會用假數據頂）。
    if spy is not None:
        try:
            sp = spy.reindex(full_c.index).ffill()
            if sp.notna().sum() > len(full_c) * 0.9 and len(full_c) > 25:
                rs = (full_c / sp).dropna()
                rh = rs.rolling(21, min_periods=21).max().shift(1)
                ph = full_c.rolling(21, min_periods=21).max().shift(1)
                fl = (rs >= rh) & (full_c < ph)
                for i, ts in enumerate(f.index):
                    if bool(fl.get(ts, False)):
                        out.append(f'<circle cx="{X(i):.0f}" cy="{h - 3}" r="1.3" '
                                   f'fill="#3b82f6"/>')
        except Exception:                                    # noqa: BLE001
            pass
    out.append("</svg>")
    return "".join(out), adr_pct(f)


def build_grid(tickers, max_cells=48):
    """回傳 [(ticker, svg, adr)]，逐隻降級唔會炸。"""
    df = fetch(tickers)
    if df is None:
        return []
    # SPY 一次，用嚟計 NHBP（RS 線新高）藍點；失敗就照畫圖、唔畫點。
    spy = None
    try:
        dsp = fetch(["SPY"])
        if dsp is not None and "SPY" in set(dsp.columns.get_level_values(0)):
            spy = dsp["SPY"]["Close"].dropna()
    except Exception:                                        # noqa: BLE001
        spy = None
    grid = []
    for t in tickers:
        if t not in set(df.columns.get_level_values(0)):
            continue
        try:
            svg, adr = render_mini(df[t], spy=spy)
        except Exception:                                    # noqa: BLE001
            svg, adr = None, None
        grid.append((t, svg, adr))
        if len(grid) >= max_cells:
            break
    return grid


def rs_lookup(tickers, bench="SPY"):
    """RS-Daily/Weekly（跟 Google Sheet「RS Master」公式）：

        ratio = GOOGLEFINANCE(股) ÷ GOOGLEFINANCE(基準)   ——  每日/每週比率
        SPARKLINE column：普通=lightgreen，最高=blue，最低=red

    我哋用 yfinance OHLC 快取計同一條 ratio。回傳
    {ticker: {"d": [50 日比率], "w": [每週比率], "d_last": 最新日, "w_last": 最新週}}。
    """
    import numpy as np
    import pandas as pd
    tickers = sorted(set([bench] + [t for t in tickers if t]))
    df = fetch(tickers)
    if df is None:
        return {}
    cols = set(df.columns.get_level_values(0))
    if bench not in cols:
        return {}
    try:
        spy = df[bench]["Close"].dropna()
    except Exception:                                        # noqa: BLE001
        return {}
    out = {}
    for t in tickers:
        if t == bench or t not in cols:
            continue
        try:
            c = df[t]["Close"].dropna()
            j = pd.concat([c, spy], axis=1, keys=["c", "s"]).dropna()
            ratio = j["c"] / j["s"]
            daily = ratio.tail(50).astype(float).tolist()
            wk = ratio.resample("W").last().dropna().astype(float).tolist()
            out[t] = {"d": daily, "w": wk,
                      "d_last": daily[-1] if daily else None,
                      "w_last": wk[-1] if wk else None}
        except Exception:                                    # noqa: BLE001
            continue
    return out


def rs_svg(vals, w=52, h=28):
    """迷你 column sparkline：普通淺綠、最高藍、最低紅（跟 Google SPARKLINE）。"""
    import numpy as np
    vals = [float(v) for v in (vals or []) if v is not None]
    if len(vals) < 2:
        return ""
    a = np.array(vals)
    hi = float(a.max()); lo = float(a.min()); rg = (hi - lo) or 1.0
    n = len(a)
    bw = max(1.0, (w - 2) / n * 0.72)
    out = [f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'xmlns="http://www.w3.org/2000/svg">']
    for i, v in enumerate(a):
        x = 1 + (i + 0.5) / n * (w - 2)
        hh = max(1.0, (v - lo) / rg * (h - 3))
        col = "#3b82f6" if abs(v - hi) < 1e-9 else ("#f87171" if abs(v - lo) < 1e-9 else "#86efac")
        out.append(f'<rect x="{x - bw/2:.0f}" y="{h - hh:.0f}" width="{bw:.0f}" '
                   f'height="{hh:.0f}" fill="{col}"/>')
    out.append("</svg>")
    return "".join(out)


def rs_col(t):
    """RS-D / RS-W 兩格迷你圖 ＋ 最新值。"""
    d = t.get("d") or []; w = t.get("w") or []
    dv = f'{t["d_last"]:.3f}' if t.get("d_last") is not None else "—"
    wv = f'{t["w_last"]:.3f}' if t.get("w_last") is not None else "—"
    return (f'<td>{rs_svg(d)}<div class="dim" style="font-size:10px">{dv}</div></td>'
            f'<td>{rs_svg(w)}<div class="dim" style="font-size:10px">{wv}</div></td>')


def grid_html(grid, cell_w=72, meta=None):
    """一行 HTML：每格 = 迷你圖 ＋ 代號 ＋ EXT/ADR%。成格 click 開 TradingView。

    meta = screener_meta(...)；A+ 綠框＋徽章，EXT >4 紅、其餘綠。
    """
    meta = meta or {}
    gname = ("A+", "A", "B", "C")
    cells = []
    for t, svg, adr in grid:
        url = f"https://www.tradingview.com/chart/?symbol={t}"
        m = meta.get(t) or {}
        g = m.get("g")
        ext = m.get("ext")
        cls = "cand aplus" if g == 0 else "cand"
        badge = (f'<span class="gr g{g}">{gname[g]}</span>'
                 if isinstance(g, int) and g <= 1 else "")
        if ext is None:
            ext_html = '<span class="dim">EXT —</span>'
        else:
            ec = "ext-hot" if ext > 4 else "ext-ok"
            ext_html = f'<span class="{ec}">EXT {ext:.1f}</span>'
        adr_html = f'<span>ADR {adr:.0f}%</span>' if adr else ""
        if svg:
            cells.append(
                f'<a class="{cls}" href="{url}" target="_blank" rel="noopener" '
                f'title="{t} — 開 TradingView"><div class="mini">{svg}</div>'
                f'<div class="tk">{t}{badge}</div>'
                f'<div class="dim" style="font-size:9.5px;line-height:1.35">'
                f'{ext_html}<br>{adr_html}</div></a>')
        else:
            cells.append(f'<a class="cand" href="{url}" target="_blank" rel="noopener" '
                         f'title="{t} — 開 TradingView"><div class="mini" '
                         f'style="color:#5f708c;font-size:10.5px">—</div>'
                         f'<div class="tk">{t}</div></a>')
    return ('<div class="chartwall">' + "".join(cells) + "</div>")


# ── 等級（同 budget_gate.py 完全同一條式，唔可以喺呢頁另立一套） ──
_GRADE_CACHE = {}


def screener_meta(tickers):
    """{ticker: {"g":0-3, "ext":.., "rs":..}}，讀 data/screener.json。

    門檻：A+ = RS≥90 ∧ 0≤EXT≤4 ∧ 距52高≥−10 ∧ TIGHT≥45（budget_gate 定義）
          A  = RS≥80 ∧ 0≤EXT≤4 ∧ 距52高≥−15
          B  = RS≥70 ∧ EXT≤5
    讀唔到 = 唔參與（唔會當 C，亦唔會當 A+）。
    """
    global _GRADE_CACHE
    if not _GRADE_CACHE:
        p = os.path.join(DATA, "screener.json")
        try:
            with open(p, encoding="utf-8") as f:
                rows = json.load(f).get("rows") or []
        except (OSError, ValueError):
            rows = []
        for r in rows:
            t = r.get("t")
            if not t:
                continue
            rs, ax = r.get("rs"), r.get("atrx")
            d52, tg = r.get("d52w"), r.get("tight")
            if rs is None or ax is None:
                continue
            if rs >= 90 and 0 <= ax <= 4 and d52 is not None and d52 >= -10                     and tg is not None and tg >= 45:
                g = 0
            elif rs >= 80 and 0 <= ax <= 4 and (d52 is None or d52 >= -15):
                g = 1
            elif rs >= 70 and ax <= 5:
                g = 2
            else:
                g = 3
            _GRADE_CACHE[t] = {"g": g, "ext": round(float(ax), 2),
                               "rs": int(rs)}
    return {t: _GRADE_CACHE[t] for t in tickers if t in _GRADE_CACHE}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    # 自測：用交易台 web 嘅 market_scan.json 頭 12 隻
    import json
    p = os.path.join(DATA, "market_scan.json")
    if not os.path.exists(p):
        print("冇 market_scan.json")
        sys.exit(1)
    d = json.load(io.open(p, encoding="utf-8"))
    tk = [r["symbol"] for r in d.get("nel", [])][:12]
    g = build_grid(tk)
    print(f"{len(g)} 格 OK")
    for t, svg, adr in g[:4]:
        print(t, "ADR", adr, "svg", len(svg), "chars")


def stats_lookup(tickers, maxage_days=1):
    """★ 2026-10-20 Desmond：「全部列表都要咁做」

    一個股票嘅「標準統計」：表現、延伸、ADR、成交額、距 52 週高。
    用**同一份**價格數據算（同 rs_lookup 共用快取），唔另外抓。

    回傳 {ticker: {"close","perf":{1w,1m,3m,6m,1y},"extension","adr",
                   "dvol","off52w"}}
    任何一格算唔到 = None（唔會用 0 填，EDGE-016）。
    """
    import numpy as np
    import pandas as pd
    tk = sorted({t for t in tickers if t})
    if not tk:
        return {}
    df = fetch(tk, maxage_days=maxage_days)
    if df is None:
        return {}
    cols = set(df.columns.get_level_values(0))
    out = {}
    for t in tk:
        if t not in cols:
            continue
        try:
            sub = df[t]
            c = sub["Close"].dropna()
            if len(c) < 25:
                continue
            h = sub["High"].reindex(c.index).ffill()
            lo = sub["Low"].reindex(c.index).ffill()
            vol = sub["Volume"].reindex(c.index)
            px = float(c.iloc[-1])

            def ret(n):
                return ((px / float(c.iloc[-1 - n]) - 1) * 100
                        if len(c) > n else None)

            tr = pd.concat([h - lo, (h - c.shift()).abs(),
                            (lo - c.shift()).abs()], axis=1).max(axis=1)
            atr = (float(tr.rolling(14).mean().iloc[-1])
                   if len(tr) >= 14 and pd.notna(tr.rolling(14).mean().iloc[-1])
                   else None)
            sma50 = (float(c.rolling(50).mean().iloc[-1])
                     if len(c) >= 50 else None)
            adr = (float(((h - lo) / c).tail(20).mean() * 100)
                   if len(c) >= 20 else None)
            dv = (float((c * vol).tail(10).mean())
                  if vol.notna().any() else None)
            off52 = ((px / float(c.tail(252).max()) - 1) * 100
                     if len(c) >= 60 else None)
            ext = ((px - sma50) / atr
                   if (sma50 and atr and atr > 0) else None)
            out[t] = {"close": px,
                      "perf": {"1w": ret(5), "1m": ret(21), "3m": ret(63),
                               "6m": ret(126), "1y": ret(252)},
                      "extension": ext, "adr": adr, "dvol": dv,
                      "off52w": off52}
        except Exception:                                    # noqa: BLE001
            continue
    return out
