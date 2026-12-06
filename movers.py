# -*- coding: utf-8 -*-
"""movers.py — 每日 Top Movers + 每隻嘅 catalyst（Desmond 2026-12-06）

「我想做一個新頁專門針對 top mover 要包含每隻既catalyst」

資料：
  ① 升幅 → TradingView screener（全美股，價 >3、成交額 ≥$20M，按 1 日變動排序）
  ② Catalyst → Yahoo Finance 每隻股票 RSS（`feeds.finance.yahoo.com/rss/2.0/headline?s=…`）
     同一條 feed 就係你截圖見到嘅「Samsung $15b 洽購」級別消息，唔需要付費新聞 API
  ③ RS／EXT／距52高 → data/screener.json（同 Scanner 同一把尺；唔喺池就標 —）

輸出 data/movers.json。冇新聞 = headlines 空 array（唔會作假）。
"""
from __future__ import annotations

import io
import json
import os
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "movers.json")
SCREENER = os.path.join(HERE, "data", "screener.json")

TOP_N = 25
MIN_DVOL = 20e6
MIN_PRICE = 3.0
UA = {"User-Agent": "Mozilla/5.0"}
NEWS_N = 2
CACHE_MIN = 30


def log(*a):
    print(*a, flush=True)


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None


def _etf(name: str) -> bool:
    n = (name or "").upper()
    return any(k in n for k in ("ETF", "2X", "3X", "INVERSE", "BEAR", "BULL", "LEVERAGED", "TRUST"))


def top_movers() -> list[dict]:
    from tradingview_screener import Query, col
    cols = ["name", "description", "close", "change", "average_volume_30d_calc", "type", "sector", "industry"]
    q = (Query().set_markets("america").select(*cols)
         .where(col("type").isin(["stock", "fund"]), col("close") > MIN_PRICE)
         .order_by("change", ascending=False).limit(400))
    _, df = q.get_scanner_data()
    out = []
    for _, r in df.iterrows():
        px, chg = _num(r.get("close")), _num(r.get("change"))
        av = _num(r.get("average_volume_30d_calc"))
        if px is None or chg is None or not av:
            continue
        dvol = px * av
        if dvol < MIN_DVOL:
            continue
        name = str(r.get("description") or "")
        out.append({"t": str(r.get("ticker") or "").split(":")[-1],
                    "name": name, "px": round(px, 2), "chg": round(chg, 2),
                    "dvol_m": round(dvol / 1e6),
                    "etf": bool(r.get("type") == "fund") or _etf(name),
                    "sector": r.get("sector"),
                    "industry": r.get("industry")})
        if len(out) >= TOP_N:
            break
    return out


ZHCACHE = os.path.join(HERE, "data", "news_zh_cache.json")


def _zh(text: str) -> str:
    """英文標題 → 繁中（Google 免費端點），帶本地 cache 避免重複翻譯。"""
    if not text:
        return ""
    try:
        cache = json.load(io.open(ZHCACHE, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    key = text[:120]
    if key in cache:
        return cache[key]
    try:
        import urllib.parse
        url = ("https://translate.googleapis.com/translate_a/single"
               "?client=gtx&sl=en&tl=zh-TW&dt=t&q=" + urllib.parse.quote(text))
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                     timeout=12).read()
        data = json.loads(raw)
        zh = "".join(seg[0] for seg in (data[0] or [])).strip()
    except Exception:                                          # noqa: BLE001
        return ""
    if zh:
        cache[key] = zh
        try:
            io.open(ZHCACHE, "w", encoding="utf-8").write(
                json.dumps(cache, ensure_ascii=False))
        except OSError:
            pass
    return zh


def news(t: str) -> list[dict]:
    url = (f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={t}"
           "&region=US&lang=en-US")
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA),
                                     timeout=12).read()
        root = ET.fromstring(raw)
    except Exception:                                          # noqa: BLE001
        return []
    items = []
    for it in root.findall(".//item")[:NEWS_N]:
        title = (it.findtext("title") or "").strip()
        if not title:
            continue
        items.append({"title": title[:220],
                      "title_zh": _zh(title)[:220],
                      "link": (it.findtext("link") or "").strip(),
                      "at": (it.findtext("pubDate") or "").strip()[:22]})
    return items


def main() -> int:
    mov = top_movers()
    try:
        scr = {r["t"]: r for r in json.load(io.open(SCREENER, encoding="utf-8"))["rows"]}
    except (OSError, ValueError):
        scr = {}
    for m in mov:
        r = scr.get(m["t"]) or {}
        m["rs"] = r.get("rs")
        m["ext"] = r.get("atrx")
        m["d52"] = r.get("d52w")
        m["in_pool"] = bool(r)
        m["industry"] = m.get("industry") or r.get("industry") or m.get("sector") or "—"
        m["news"] = news(m["t"])
        # A+ 同 Scanner 同一條式
        m["aplus"] = bool(
            (m["rs"] or 0) >= 90 and m["ext"] is not None and 0 <= m["ext"] <= 4
            and m["d52"] is not None and m["d52"] >= -10
            and (r.get("tight") or 0) >= 45)
        time.sleep(0.15)
    payload = {"status": "OK" if mov else "EMPTY",
               "generated": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M"),
               "rule": f"全美股｜價 >${MIN_PRICE:.0f}｜成交額 ≥${MIN_DVOL/1e6:.0f}M｜按 1 日升幅前 {TOP_N}",
               "n": len(mov), "rows": mov}
    io.open(OUT, "w", encoding="utf-8").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    log(f"✓ top movers {len(mov)} 隻｜有新聞 {sum(1 for m in mov if m['news'])} 隻")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
