# -*- coding: utf-8 -*-
"""Yahoo chart／spark 同 NEL 掃描池。前端唔直接打行情。失敗保留舊 cache。"""
from __future__ import annotations

import csv
import io
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 (RS-Leader-Tracker; cache)"}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(HERE, "data", "cache")
NEL_INDEX = "https://api.github.com/repos/i-manage-risk/NEL/contents/outputs"
NEL_CSV = "https://i-manage-risk.github.io/NEL/outputs/filtered_universe_{date}.csv"

_lock = threading.Lock()


def _get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def yahoo_symbol(ticker: str) -> str:
    return ticker.replace(".", "-")


def chart(ticker: str, interval: str, range_: str) -> dict:
    sym = urllib.parse.quote(yahoo_symbol(ticker))
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{sym}?interval={interval}&range={range_}&includePrePost=false&events=div%7Csplit"
    )
    last_err = None
    for attempt in range(3):
        try:
            raw = _get(url)
            data = json.loads(raw.decode("utf-8"))
            result = (data.get("chart") or {}).get("result")
            if not result:
                err = (data.get("chart") or {}).get("error")
                raise RuntimeError(str(err or "empty chart"))
            return _bars(ticker, result[0], interval)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"{ticker} {interval} 失敗：{last_err}")


def _bars(ticker: str, result: dict, interval: str) -> dict:
    ts = result.get("timestamp") or []
    quote = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    meta = result.get("meta") or {}
    rows = []
    for i, t in enumerate(ts):
        o = _at(quote.get("open"), i)
        h = _at(quote.get("high"), i)
        l = _at(quote.get("low"), i)
        c = _at(quote.get("close"), i)
        v = _at(quote.get("volume"), i)
        if c is None:
            continue
        dt = datetime.fromtimestamp(int(t), ET)
        rows.append({
            "t": int(t),
            "et": dt.isoformat(),
            "date": dt.date().isoformat(),
            "o": o, "h": h, "l": l, "c": c, "v": v,
        })
    return {
        "ticker": ticker,
        "interval": interval,
        "source": "Yahoo Finance chart API",
        "delayed": True,
        "currency": meta.get("currency"),
        "exchange": meta.get("exchangeName"),
        "regularMarketPrice": meta.get("regularMarketPrice"),
        "regularMarketTime": meta.get("regularMarketTime"),
        "bars": rows,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
    }


def _at(arr, i):
    if not arr or i >= len(arr):
        return None
    v = arr[i]
    if v is None:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if x != x:
        return None
    return x


def cache_path(ticker: str, interval: str) -> str:
    safe = ticker.replace("^", "_").replace("/", "_")
    return os.path.join(CACHE, interval, f"{safe}.json")


def load_cache(ticker: str, interval: str) -> Optional[dict]:
    path = cache_path(ticker, interval)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def save_cache(payload: dict) -> None:
    path = cache_path(payload["ticker"], payload["interval"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)
    os.replace(tmp, path)


def fetch_one(ticker: str, interval: str, range_: str, max_age_sec: int) -> dict:
    cached = load_cache(ticker, interval)
    if cached and cached.get("bars"):
        try:
            fetched = datetime.fromisoformat(cached["fetchedAt"])
            age = (datetime.now(timezone.utc) - fetched).total_seconds()
            if age <= max_age_sec:
                cached["fromCache"] = True
                return cached
        except (KeyError, ValueError, TypeError):
            pass
    try:
        fresh = chart(ticker, interval, range_)
        save_cache(fresh)
        fresh["fromCache"] = False
        return fresh
    except Exception as exc:  # noqa: BLE001
        if cached and cached.get("bars"):
            cached["fromCache"] = True
            cached["staleError"] = str(exc)
            return cached
        return {
            "ticker": ticker,
            "interval": interval,
            "bars": [],
            "error": str(exc),
            "source": "Yahoo Finance chart API",
            "delayed": True,
        }


def fetch_many(tickers: List[str], interval: str, range_: str, max_age_sec: int, workers: int = 8) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(fetch_one, t, interval, range_, max_age_sec): t for t in tickers}
        for fut in as_completed(futs):
            t = futs[fut]
            try:
                out[t] = fut.result()
            except Exception as exc:  # noqa: BLE001
                cached = load_cache(t, interval)
                if cached:
                    cached["staleError"] = str(exc)
                    out[t] = cached
                else:
                    out[t] = {"ticker": t, "interval": interval, "bars": [], "error": str(exc)}
    return out


def spark(tickers: List[str]) -> Dict[str, dict]:
    """批次 spark 報價。失敗嘅代號唔填假價。"""
    out: Dict[str, dict] = {}
    for i in range(0, len(tickers), 20):
        chunk = tickers[i:i + 20]
        symbols = ",".join(yahoo_symbol(t) for t in chunk)
        url = (
            "https://query1.finance.yahoo.com/v7/finance/spark"
            f"?symbols={urllib.parse.quote(symbols)}&range=1d&interval=5m"
        )
        try:
            data = json.loads(_get(url).decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            for t in chunk:
                out[t] = {"ticker": t, "error": str(exc)}
            continue
        by_sym = {}
        for item in ((data.get("spark") or {}).get("result") or []):
            by_sym[item.get("symbol")] = item
        for t in chunk:
            item = by_sym.get(yahoo_symbol(t))
            if not item or not item.get("response"):
                out[t] = {"ticker": t, "error": "spark 無回應"}
                continue
            resp = item["response"][0]
            meta = resp.get("meta") or {}
            out[t] = {
                "ticker": t,
                "price": meta.get("regularMarketPrice"),
                "time": meta.get("regularMarketTime"),
                "source": "Yahoo Finance spark",
                "delayed": True,
            }
        time.sleep(0.05)
    return out


def latest_nel_universe() -> dict:
    """NEL 公開 scan file。bucket／shelf 欄位原檔冇，標未提供。"""
    os.makedirs(CACHE, exist_ok=True)
    meta_path = os.path.join(CACHE, "nel_universe.json")
    try:
        listing = json.loads(_get(NEL_INDEX + "?per_page=100").decode("utf-8"))
        dates = []
        if isinstance(listing, list):
            for item in listing:
                name = item.get("name") or ""
                if name.startswith("filtered_universe_") and name.endswith(".csv"):
                    dates.append(name[len("filtered_universe_"):-4])
        # GitHub contents 只回一頁；用已知頁面再試最近日期
        dates = sorted(set(dates))
        chosen = None
        raw = None
        # 由新到舊試，最多向前 14 個已知名
        candidates = list(reversed(dates))
        if not candidates:
            candidates = []
        # 另外直接試今日附近：用 HEAD 式下載
        for date in candidates[:8]:
            try:
                raw = _get(NEL_CSV.format(date=date))
                if raw.startswith(b"name,"):
                    chosen = date
                    break
            except Exception:
                continue
        probed = _nel_fallback("probe")
        if probed.get("rows") and (chosen is None or (probed.get("date") or "") > chosen):
            return probed
        if chosen is None:
            raise RuntimeError("NEL contents 未搵到可用 CSV")
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
        payload = {
            "date": chosen,
            "source": NEL_CSV.format(date=chosen),
            "n": len(rows),
            "bucketField": None,
            "shelfField": None,
            "rows": rows,
            "fetchedAt": datetime.now(timezone.utc).isoformat(),
        }
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        return payload
    except Exception as exc:  # noqa: BLE001
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as fh:
                old = json.load(fh)
            old["staleError"] = str(exc)
            return old
        # 最後後備：逐日回退
        return _nel_fallback(str(exc))


def _nel_fallback(reason: str) -> dict:
    from datetime import date, timedelta
    last_err = reason
    today = date.today()
    for i in range(0, 21):
        d = today - timedelta(days=i)
        # 亦試未來幾日標籤（NEL 用下一交易日做檔名）
        for delta in (0, 1, 2, 3, 4):
            dd = d + timedelta(days=delta)
            label = dd.isoformat()
            try:
                raw = _get(NEL_CSV.format(date=label))
            except Exception as exc:  # noqa: BLE001
                last_err = str(exc)
                continue
            if not raw.startswith(b"name,"):
                continue
            rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
            payload = {
                "date": label,
                "source": NEL_CSV.format(date=label),
                "n": len(rows),
                "bucketField": None,
                "shelfField": None,
                "rows": rows,
                "fetchedAt": datetime.now(timezone.utc).isoformat(),
                "note": "contents API 失敗，改用日期回退",
            }
            path = os.path.join(CACHE, "nel_universe.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False)
            return payload
    return {"date": None, "rows": [], "n": 0, "error": last_err, "source": "NEL filtered_universe"}
