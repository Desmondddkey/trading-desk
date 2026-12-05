# -*- coding: utf-8 -*-
"""theme_perf.py — 主題表現排行榜（多期間），2026-11-27。

Desmond：「跟據片內容 RAE 出黎，放落 今日>主題 既最頂，帶有選擇 Today 1W 等」
→ 按所選期間排序嘅主題回報榜（今日／1W／1M／3M／YTD）。

★ 呢個係我哋自己嘅主題定義，唔係供應商原指標：
   成員來自 ticker_industry.json 嘅行業 + 明確寫死嘅個股名單，
   每個主題嘅成員數 (n) 會印在頁面 —— 讀者可以自己覆核邊個主題夠數。
   我哋池 = 622 隻流動股，所以成員少過 5 隻嘅主題唔顯示（噪音，唔係主題）。

期間回報 = 成員回報嘅 **中位數**（唔用平均：一隻暴漲會蓋過成個主題）
  Today 1 個交易日｜1W 5 個｜1M 21 個｜3M 63 個｜YTD 由 2025 最後一個交易日

輸出：data/theme_perf.json
用法：python theme_perf.py
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PKL = os.path.join(HERE, "data", "screener_ohlc.pkl")
IND = os.path.join(HERE, "data", "ticker_industry.json")
OUT = os.path.join(HERE, "data", "theme_perf.json")

PERIODS = [("Today", 1), ("1W", 5), ("1M", 21), ("3M", 63), ("YTD", 0)]
SCREENER = os.path.join(HERE, "data", "screener.json")
RSBOARD = os.path.join(HERE, "data", "rsboard_ohlc.pkl")   # 有 SPY，用嚟計 RS 線
MIN_N = 5              # 主題最少幾多隻成員才顯示
CANDLE_N = 30          # 每張卡顯示幾多根日 K（≈6 週）
CANDLE_TOP = 10        # 每主題只為 RS 頭 N 隻畫 K 線（全部成員都畫 = 413KB JSON）

# ── 主題定義：行業名（來自 ticker_industry.json）+ 明確個股 ──
# 個股名單只用池內存在嘅 ticker；唔存在嘅會自動剔走並計入 dropped。
THEMES = [
    ("Cybersecurity", [], ["CRWD", "PANW", "ZS", "FTNT", "OKTA", "CYBR", "TENB",
                           "QLYS", "RPD", "NET", "CHKP", "GEN", "SAIL", "VRNS"]),
    ("Semiconductors", ["Semiconductors", "Electronic Production Equipment"], []),
    ("Software", ["Packaged Software"], []),
    ("AI", [], ["NVDA", "PLTR", "MSFT", "GOOGL", "AMZN", "AVGO", "AMD", "SMCI",
                "ORCL", "NOW", "CRM"]),
    ("Quantum", [], ["IONQ", "RGTI", "QBTS", "ARQQ", "QUBT"]),
    ("Robotics", ["Industrial Machinery"], ["ISRG", "PATH", "SYM", "TER"]),
    ("Gold Miners", ["Precious Metals"], []),
    ("Silver", [], ["PAAS", "AG", "HL", "CDE", "EXK", "MAG", "ASM", "USAS"]),
    ("Energy", ["Oil & Gas Production", "Oil Refining/Marketing",
                "Oilfield Services/Equipment", "Contract Drilling"], []),
    ("Aerospace", ["Aerospace & Defense"], []),
    ("Industrials", ["Electrical Products", "Industrial Conglomerates"], []),
    ("Health Care", ["Medical/Nursing Services", "Managed Health Care", "Healthcare"], []),
    ("Medical", ["Medical Specialties", "Medical Distributors", "Medical Equipment"], []),
    ("Pharma/Biotech", ["Pharmaceuticals: Major", "Pharmaceuticals: Other"], []),
    ("Genomics", [], ["ILMN", "CRSP", "NTLA", "BEAM", "TEM", "PACB", "TXG"]),
    ("Retail", ["Specialty Stores", "Apparel/Footwear Retail", "Internet Retail",
                "Department Stores", "Home Improvement Chains"], []),
    ("Financials", ["Regional Banks", "Investment Banks", "Finance/Rental/Leasing"], []),
    ("China Internet", [], ["BABA", "JD", "PDD", "NTES", "BIDU", "TCOM", "BILI",
                            "IQ", "TME"]),
    ("Crypto Miners", [], ["MARA", "RIOT", "CLSK", "CIFR", "BITF", "HUT", "WULF",
                           "IREN"]),
    ("Solar/Clean", ["Alternative Power Generation"], ["FSLR", "ENPH", "RUN", "NXT",
                                                       "ARRY"]),
    ("Materials", ["Other Metals/Minerals", "Chemicals: Specialty",
                   "Chemicals: Major Diversified", "Construction Materials"], []),
    ("Real Estate", ["Real Estate Investment Trusts", "Real Estate Development"], []),
    ("Transports", ["Air Freight/Couriers", "Trucking", "Railroads", "Marine Shipping",
                    "Other Transportation"], []),
    ("Telecom", ["Specialty Telecommunications", "Telecommunications Equipment",
                 "Wireless Telecommunications", "Major Telecommunications"], []),
    ("Social Media", [], ["META", "SNAP", "PINS", "RDDT"]),
]


def _ret(close: pd.Series, bars: int) -> float | None:
    c = close.dropna()
    if bars == 0:                        # YTD
        if c.empty or pd.Timestamp(c.index[-1]).year < 2026:
            return None
        base = c[c.index <= pd.Timestamp("2025-12-31")]
        if base.empty:
            return None
        b = float(base.iloc[-1])
    else:
        if len(c) <= bars:
            return None
        b = float(c.iloc[-1 - bars])
    if not b or b <= 0:
        return None
    return (float(c.iloc[-1]) / b - 1) * 100


def _k(x) -> str:
    return round(float(x), 2)


def _spy_closes():
    """SPY 收市（RS 線要用）。讀 rsboard_ohlc.pkl；冇就回 None。"""
    try:
        x = pd.read_pickle(RSBOARD)
        for key in (("SPY", "Close"), ("Close", "SPY")):
            if key in x.columns:
                return x[key].dropna()
    except (OSError, ValueError):
        pass
    return None


def _candles(df, spy=None, n: int = CANDLE_N):
    """最後 n 根日 K：
    [open, high, low, close, volume(百萬), ema10, ema21, nhbp]
    nhbp = 1 代表嗰日「RS 線創 20 日新高但價格未創新高」（new high before price）。
    EMA / RS 都用全條歷史種子再切尾部。"""
    if df is None or len(df) == 0:
        return []
    d = df.dropna(subset=["Open", "High", "Low", "Close"])
    if len(d) == 0:
        return []
    c = d["Close"].astype(float)
    e10 = c.ewm(span=10, adjust=False).mean()
    e21 = c.ewm(span=20, adjust=False).mean()
    flag = pd.Series(0, index=c.index, dtype=int)
    if spy is not None and len(c) > 25:
        sp = spy.reindex(c.index).ffill()
        ok = sp.notna() & (sp > 0)
        rs = (c / sp.where(ok))
        rs_hi = rs.rolling(21, min_periods=21).max().shift(1)
        px_hi = c.rolling(21, min_periods=21).max().shift(1)
        flag[(ok) & rs.notna() & rs_hi.notna() & (rs >= rs_hi)
             & (c < px_hi)] = 1
    d2 = d.tail(n)
    out = []
    for ts, r in d2.iterrows():
        v = r.get("Volume")
        try:
            vm = round(float(v) / 1e6, 1) if v is not None and float(v) > 0 else 0
        except (TypeError, ValueError):
            vm = 0
        out.append([round(float(r["Open"]), 2), round(float(r["High"]), 2),
                    round(float(r["Low"]), 2), round(float(r["Close"]), 2), vm,
                    round(float(e10.get(ts, r["Close"])), 2),
                    round(float(e21.get(ts, r["Close"])), 2),
                    int(flag.get(ts, 0))])
    return out


LEADER_RS_MIN = 85.0   # 低過呢個分唔配叫「板塊領導股」（可調：80/85/90）


def _mark_leader(members):
    """True Leader：該組 RS 最高 **而且 RS ≥ 90** 嘅一隻，標 L=1。

    為咩要 RS ≥ 90：一組全部 RS 60 嘅股票，最高分嗰隻都唔配叫 leader；
    寧願唔標，都唔好將「矮仔裏面最高」當領導股。
    同分（已按 RS desc、1M desc 排）取第一個。
    """
    for m in members:
        if (m.get("rs") or 0) >= LEADER_RS_MIN:
            m["L"] = 1
            return members
    return members


def _members(R: dict, members, meta: dict, raw: dict, spy=None):
    """該主題最強個股 —— **按 RS rating 排**（Desmond 2026-12-04：
    「最好用 RS 黎做排名」），附 1M/1W 同 20 根日 K 供卡片顯示。"""
    out = []
    for t in sorted(members):
        rr = R.get(t) or {}
        m1 = rr.get("1M")
        if m1 is None:
            continue
        mm = meta.get(t) or {}
        out.append({"t": t, "rs": mm.get("rs"), "m": _k(m1),
                    "w": _k(rr["1W"]) if rr.get("1W") is not None else None,
                    "d": mm.get("d52"), "x": mm.get("atrx"),
                    "e": mm.get("pivot"), "s": mm.get("stop")})
    # RS 優先；冇 RS 嘅排在後面，再用 1M 決定次序
    out.sort(key=lambda x: (-(x["rs"] if x["rs"] is not None else -1), -x["m"]))
    _mark_leader(out)
    # 只有 RS 頭 CANDLE_TOP 隻有 K 線：其餘卡片照列（RS/1M/52高/ATRX），
    # 全部畫 = 413KB JSON，手機唔值得。
    for row in out[:CANDLE_TOP]:
        row["c"] = _candles(raw.get(row["t"]), spy)
    return out


def compute() -> dict:
    try:
        raw = pd.read_pickle(PKL)
    except (OSError, ValueError) as e:
        print(f"DATA_UNAVAILABLE: {e}")
        return {"status": "DATA_UNAVAILABLE"}
    try:
        ti = json.load(io.open(IND, encoding="utf-8"))
    except (OSError, ValueError):
        ti = {}

    closes = {}
    for t, df in raw.items():
        if df is None or len(df) == 0:
            continue
        s = df["Close"].dropna()
        if len(s) >= 2:
            closes[t] = s

    ind = {t: ((ti.get(t) or {}).get("industry") or "") for t in closes}
    as_of = max(pd.Timestamp(s.index[-1]) for s in closes.values()).strftime("%Y-%m-%d")

    # RS rating（0-99）來自 screener.json —— 同 screener 頁同一把尺，唔另計一套
    rsmap = {}
    try:
        scr = json.load(io.open(SCREENER, encoding="utf-8"))
        for r in scr.get("rows") or []:
            if r.get("t") is None:
                continue
            rsmap[r["t"]] = {
                "rs": round(float(r["rs"]), 1) if r.get("rs") is not None else None,
                "d52": round(float(r["d52w"]), 1) if r.get("d52w") is not None else None,
                "atrx": round(float(r["atrx"]), 1) if r.get("atrx") is not None else None,
                "pivot": round(float(r["pivot"]), 2) if r.get("pivot") else None,
                "stop": round(float(r["stop"]), 2) if r.get("stop") else None,
            }
    except (OSError, ValueError):
        rsmap = {}

    # 每隻股每個期間只計一次（唔好每個主題重算）
    spy = _spy_closes()
    R = {t: {label: _ret(s, bars) for label, bars in PERIODS}
         for t, s in closes.items()}

    # 大市基準 = 全池中位數（自給自足，唔靠外部指數；所有主題用同一把尺）
    bench = {}
    for label, _bars in PERIODS:
        allv = [v[label] for v in R.values() if v.get(label) is not None]
        bench[label] = _k(pd.Series(allv).median()) if allv else None

    rows, dropped = [], []
    for name, inds, tick in THEMES:
        members = {t for t in closes if ind.get(t) in inds} if inds else set()
        members |= {t for t in tick if t in closes}
        if len(members) < MIN_N:
            dropped.append({"name": name, "n": len(members)})
            continue
        r = {}
        for label, _bars in PERIODS:
            vals = [R[t][label] for t in sorted(members)
                    if R.get(t, {}).get(label) is not None]
            r[label] = _k(pd.Series(vals).median()) if vals else None
        rows.append({"name": name, "n": len(members), "r": r,
                     "top": _members(R, members, rsmap, raw, spy)})

    # 行業層成員（畀「撳行業名睇最強個股」用）。唔包 K 線：
    # 522 隻 × 16 根 = +150KB，唔值得；卡片冇 c 就會自動唔畫圖。
    grp = {}
    for t in closes:
        g = ind.get(t) or "未分類"
        grp.setdefault(g, []).append(t)
    inds = []
    for g, mem in grp.items():
        if len(mem) < MIN_N:
            continue
        members = []
        for t in sorted(mem):
            rr = R.get(t) or {}
            if rr.get("1M") is None:
                continue
            mm = rsmap.get(t) or {}
            members.append({"t": t, "rs": mm.get("rs"), "m": _k(rr["1M"]),
                            "w": _k(rr["1W"]) if rr.get("1W") is not None else None,
                            "d": mm.get("d52"), "x": mm.get("atrx")})
        members.sort(key=lambda x: (-(x["rs"] if x["rs"] is not None else -1), -x["m"]))
        _mark_leader(members)
        if members:
            inds.append({"name": g, "n": len(members), "members": members})
    inds.sort(key=lambda x: -x["n"])

    return {
        "status": "OK",
        "as_of": as_of,
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "periods": [p for p, _ in PERIODS],
        "universe": len(closes),
        "min_n": MIN_N,
        "bench": bench,
        "themes": rows,
        "industries": inds,
        "dropped": dropped,
    }


def main() -> int:
    d = compute()
    if d.get("status") != "OK" or not d.get("themes"):
        print("⚠ theme_perf：DATA_UNAVAILABLE（唔寫檔、唔當 0）")
        return 1
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))  # 機器讀，唔要 indent（indent 令 16 根 K 每根一行，檔案大一倍）
    by1m = sorted(d["themes"], key=lambda x: -(x["r"].get("1M") or -999))
    print(f"✓ 主題表現 {d['as_of']}｜{len(d['themes'])} 個主題"
          f"（{len(d['dropped'])} 個成員不足 {MIN_N} 隻唔顯示）")
    for r in by1m[:4]:
        print(f"   {r['name']:<16} n={r['n']:<3} 1M {r['r'].get('1M')}%")
    for r in by1m[-3:]:
        print(f"   {r['name']:<16} n={r['n']:<3} 1M {r['r'].get('1M')}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
