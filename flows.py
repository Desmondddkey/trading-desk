"""Flow · 機構資金儀表（重建 @mmonis「Institutional Flow」三步邏輯；自建近似）。

原三步（2026-12-11 tweet）：
  1. Is it institutional?  ① Size：滾動集群 ≥US$250K premium = 機構底線，≥US$1M = whale；
                            ② Aggression：買方主動掃 ask，唔等 bid。
  2. Is it a real bet?      剔除 hedge（長年期、深度價外 put）同 multi-leg spread（同時不同行使價／到期）。
  3. What's the context?    同一隻股連續多日出現、臨近財報、之後嘅成交改變解讀。

我方近似（yfinance 期權鏈，冇逐筆 tape，所以全部標明代數 proxy）：
  premium      = lastPrice × volume × 100（合約層）
  集群 cluster = 同一 (類型, 到期) 合計 premium ≥ 250k
  whale        = 任何單一行使價 premium ≥ 1M
  侵略性 agg   = (last − bid) / (ask − bid)，≥0.60 當「掃 ask」；缺 bid/ask 則 null
  hedge        = put ∧ DTE ≥ 60 ∧ strike ≤ 0.90 × spot
  spread 疑慮  = 同一到期 call / put premium 同時 ≥ 100k（可能係組合）
  context      = data/flows_hist.jsonl 連續出現日數；財報日 ≤14 日
輸出 data/flows.json（另 append 一日摘要到 data/flows_hist.jsonl）
"""
from __future__ import annotations

import io
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "flows.json")
HIST = os.path.join(HERE, "data", "flows_hist.jsonl")
POOL = os.path.join(HERE, "data", "screener.json")

MAX_NAMES = 55
MAX_EXPIRIES = 3
MIN_PREM = 250_000
MIN_ROW = 25_000
WHALE = 1_000_000


def _pool():
    try:
        rows = json.load(io.open(POOL, encoding="utf-8"))["rows"]
    except Exception:                                            # noqa: BLE001
        return []
    cand = [r for r in rows
            if (r.get("rs") or 0) >= 75 and (r.get("dvol_m") or 0) >= 50]
    cand.sort(key=lambda r: -(r.get("rs") or 0))
    return [r["t"] for r in cand[:MAX_NAMES]]


def _num(x, d=0.0):
    """NaN / None 一律當 0（pandas 會回 NaN）。"""
    try:
        v = float(x)
    except Exception:                                            # noqa: BLE001
        return d
    return d if v != v else v


def _scan(t):
    """回傳單一股票嘅合約層紀錄；失敗會回傳 (t, 錯誤) 供上層統計。"""
    import yfinance as yf
    exps, spot = [], None
    for attempt in range(2):
        try:
            tk = yf.Ticker(t)
            exps = list(tk.options or [])[:MAX_EXPIRIES]
            try:
                spot = _num(tk.fast_info.get("lastPrice")) or None
            except Exception:                                    # noqa: BLE001
                spot = None
            if exps:
                break
        except Exception as e:                                   # noqa: BLE001
            if attempt == 1:
                return [], f"{t}:{type(e).__name__}"
            time.sleep(1.5)
    if not exps:
        return [], f"{t}:no_options"

    out, err = [], None
    for e in exps:
        ch = None
        for attempt in range(2):
            try:
                ch = yf.Ticker(t).option_chain(e)
                break
            except Exception as ex:                              # noqa: BLE001
                err = f"{t}:{type(ex).__name__}"
                time.sleep(1.2)
        if ch is None:
            continue
        dte = (time.mktime(time.strptime(e, "%Y-%m-%d")) - time.time()) / 86400
        for kind, df in (("call", ch.calls), ("put", ch.puts)):
            if df is None or df.empty:
                continue
            for _, r in df.iterrows():
                vol = _num(r.get("volume"))
                if vol <= 0:
                    continue
                px = _num(r.get("lastPrice"))
                prem = px * vol * 100
                if prem < MIN_ROW:
                    continue
                bid, ask = _num(r.get("bid")), _num(r.get("ask"))
                agg = ((px - bid) / (ask - bid)) if ask > bid > 0 else None
                out.append({"t": t, "kind": kind, "exp": e, "dte": round(dte),
                            "strike": _num(r.get("strike")), "vol": int(vol),
                            "prem": round(prem), "agg": agg,
                            "spot": spot, "oi": int(_num(r.get("openInterest")))})
    return out, err


def _prev_days():
    """每隻股票喺 hist 出現嘅連續日數（由今日向前數）。"""
    days = {}
    if not os.path.exists(HIST):
        return days
    try:
        recs = [json.loads(l) for l in io.open(HIST, encoding="utf-8") if l.strip()]
    except Exception:                                            # noqa: BLE001
        return days
    by_day = {}
    for r in recs:
        by_day.setdefault(r["day"], set()).update(r.get("names", []))
    keys = sorted(by_day)[-10:]
    today = time.strftime("%Y-%m-%d")
    for nm in set().union(*[by_day[k] for k in keys]) if keys else set():
        n = 0
        for d in reversed(keys):
            if nm in by_day[d]:
                n += 1
            else:
                break
        days[nm] = n if keys and keys[-1] == today else max(0, n)
    return days


def build():
    names = _pool()
    rows, errs = [], []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for part, err in ex.map(_scan, names):
            rows.extend(part)
            if err:
                errs.append(err)
    if not rows:
        raise SystemExit("冇期權數據")

    spot = {}
    for r in rows:
        if r.get("spot"):
            spot[r["t"]] = r["spot"]

    # 每隻股票彙總
    agg = {}
    for r in rows:
        a = agg.setdefault(r["t"], {"t": r["t"], "prem": 0, "clusters": 0, "whale": 0,
                                     "calls": 0, "puts": 0, "best": None, "hedges": 0,
                                     "spread_risk": False, "agg_v": []})
        a["prem"] += r["prem"]
        a["calls" if r["kind"] == "call" else "puts"] += r["prem"]
        if r["agg"] is not None:
            a["agg_v"].append(r["agg"])
        sp = spot.get(r["t"]) or 0
        if r["kind"] == "put" and r["dte"] >= 60 and sp and r["strike"] <= 0.9 * sp:
            a["hedges"] += r["prem"]
        if a["best"] is None or r["prem"] > a["best"]["prem"]:
            a["best"] = {k: r[k] for k in ("kind", "exp", "dte", "strike", "vol", "prem", "agg")}

    # 集群 = 同 (類型, 到期, 行使價) 合計 premium；whale = 同組 ≥$1M
    # 集群 = 同 (方向, 到期) 嘅合計 premium（一個到期日 = 一個集群）；whale = 單一合約日 premium ≥ $1M
    grp = {}
    for r in rows:
        k = (r["t"], r["kind"], r["exp"])
        grp[k] = grp.get(k, 0) + r["prem"]
    for t, a in agg.items():
        gs = [v for k, v in grp.items() if k[0] == t]
        a["clusters"] = sum(1 for v in gs if v >= MIN_PREM)
        a["whale"] = sum(1 for r in rows if r["t"] == t and r["prem"] >= WHALE)
        c_, p_ = a["calls"], a["puts"]
        a["spread_risk"] = (min(c_, p_) >= 500_000 and 0.7 <= (p_ / c_ if c_ else 99) <= 1.4)
        a["agg_med"] = round(sum(a["agg_v"]) / len(a["agg_v"]), 2) if a["agg_v"] else None
        a.pop("agg_v", None)
        a["net"] = a["calls"] - a["puts"]
        a["dir"] = "CALL" if a["net"] > 0 else ("PUT" if a["net"] < 0 else "—")
        score = 0
        score += min(45, (a["prem"] / 1_000_000) * 45)
        score += min(25, a["clusters"] * 6)
        score += 15 if a["whale"] else 0
        score += 15 if (a["agg_med"] or 0) >= 0.6 else 0
        a["score"] = round(min(99, score))

    consec = _prev_days()
    for a in agg.values():
        a["days"] = consec.get(a["t"], 0) + 1
        a["note"] = []
        if a["hedges"] >= 250_000:
            a["note"].append("對沖成分")
        if a["spread_risk"]:
            a["note"].append("可能組合")
        if a["whale"]:
            a["note"].append("whale")

    items = sorted(agg.values(), key=lambda x: -x["prem"])
    inst = [a for a in items if a["prem"] >= MIN_PREM]
    out = {"as_of": time.strftime("%Y-%m-%d"), "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "pool": len(names), "scanned": len(items),
           "inst": len(inst), "whales": sum(1 for a in items if a["whale"]),
           "total_prem": sum(a["prem"] for a in items),
           "rows": items[:30]}
    io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False))

    # 歷史（連續日數用）
    with io.open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps({"day": out["as_of"],
                            "names": [a["t"] for a in items if a["prem"] >= MIN_PREM]},
                           ensure_ascii=False) + "\n")

    if errs:
        print(f"⚠ 抓唔到（{len(errs)}）：" + ", ".join(errs[:8]), file=__import__("sys").stderr)
    print(f"✓ flows：{out['as_of']}｜掃 {len(names)} 隻｜有期權成交 {len(items)}｜機構級 {len(inst)}"
          f"｜whale {out['whales']}｜總 premium US${out['total_prem']:,.0f}")


if __name__ == "__main__":
    build()
