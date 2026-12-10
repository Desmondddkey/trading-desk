# -*- coding: utf-8 -*-
"""leadership_panel.py — Market Leadership（TraderLion 式），FOCUS › 主題 分頁

第一性原理：
  一隻股票只可以處於三態之一 —— 領先（stage UP）／中庸（MIXED）／落後（DOWN）。
  行業標籤 = 該行業成員中佔比最大嘅一態（同圖表規則一致，平手當中庸）。
  行業 1M = 成員 1M 回報中位數（唔用平均，避免一隻暴漲蓋過全行）。
  最強三隻 = 該行業 RS 最高三隻（同 Scan 同一把尺 0–99）。

顏色跟 DeepVue：領先藍 #3b82f6、中庸灰 #94a3b8、落後粉紅 #ec4899。
每次 build 由 data/screener.json 重算 → 盤前／盤後 build 自動更新，唔需要額外 cron。
"""
from __future__ import annotations

import io
import json
import os
from collections import defaultdict
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "screener.json")
OUT = os.path.join(HERE, "data", "leadership.json")

C_LEAD, C_MID, C_LAG = "#3b82f6", "#94a3b8", "#ec4899"
MIN_N = 5

CSS = """
.ml-tabs{gap:2px;display:flex;gap:4px;margin:10px 0 0;overflow-x:auto;white-space:nowrap;
  -webkit-overflow-scrolling:touch;scrollbar-width:none;
  position:sticky;bottom:calc(60px + env(safe-area-inset-bottom));z-index:40;
  background:rgba(148,163,184,.10);backdrop-filter:blur(10px);padding:6px 4px;border-radius:10px;
  border:1px solid rgba(148,163,184,.25)}
.ml-b{flex:0 0 auto;white-space:nowrap;padding:3px 6px;font-size:10px;border-radius:7px;border:1px solid rgba(148,163,184,.35);
  background:transparent;color:inherit;font-size:12px;cursor:pointer}
.ml-b.on{background:#2563eb;border-color:#2563eb;color:#fff}
.ml-sum{display:flex;gap:16px;font-size:12px;margin:0 0 12px;flex-wrap:wrap}
.ml-sum b{font-size:15px;display:block}
.ml-g{font-size:12px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;
  margin:14px 0 6px;color:#8b9bb0}
.ml-row{padding:7px 0;border-bottom:1px solid rgba(148,163,184,.12)}
.ml-l1{display:flex;align-items:baseline;gap:8px;font-size:12.5px}
.ml-nm{font-weight:700;flex:1;min-width:0}
.ml-n{opacity:.55;font-size:11px}
.ml-m1{font-variant-numeric:tabular-nums;font-weight:700}
.ml-bw{display:flex;height:5px;border-radius:3px;overflow:hidden;margin:5px 0 4px;
  background:rgba(148,163,184,.12)}
.ml-bw i{display:block;height:100%}
.ml-ps{display:flex;gap:12px;flex-wrap:wrap;font-size:11.5px}
.ml-p{color:inherit;text-decoration:none}
.ml-p b{font-variant-numeric:tabular-nums}
.ml-note{font-size:11.5px;opacity:.6;margin-top:12px;line-height:1.6}
"""


def _load():
    try:
        return json.load(io.open(SRC, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return {}


def compute():
    d = _load()
    rows = d.get("rows") or []
    by = defaultdict(list)
    for r in rows:
        ind = (r.get("industry") or r.get("sector") or "—").strip()
        st = (r.get("stage") or "?").upper()
        if st not in ("UP", "MIXED", "DOWN"):
            continue
        m1 = (r.get("perf") or {}).get("1m")
        by[ind].append({"t": r.get("t"), "rs": r.get("rs"), "st": st,
                        "m1": m1 if isinstance(m1, (int, float)) else None})

    out = []
    for ind, ms in by.items():
        n = len(ms)
        if n < MIN_N:
            continue
        n_up = sum(1 for m in ms if m["st"] == "UP")
        n_mid = sum(1 for m in ms if m["st"] == "MIXED")
        n_dn = sum(1 for m in ms if m["st"] == "DOWN")
        pct = [round(100 * x / n) for x in (n_up, n_mid, n_dn)]
        # 最大餘數法，三格合計必須 100
        diff = 100 - sum(pct)
        if diff:
            k = max(range(3), key=lambda i: (100 * (n_up, n_mid, n_dn)[i] / n) - pct[i])
            pct[k] += diff
        label = ("Leading", "Mediocre", "Lagging")[pct.index(max(pct))]
        m1s = [m["m1"] for m in ms if m["m1"] is not None]
        top3 = sorted([m for m in ms if m["rs"] is not None], key=lambda m: -m["rs"])[:3]
        out.append({"ind": ind, "n": n, "pct": pct, "label": label,
                    "m1": round(median(m1s), 2) if m1s else None,
                    "top3": [{"t": m["t"], "rs": m["rs"]} for m in top3]})

    out.sort(key=lambda r: (r["label"], -(r["m1"] if r["m1"] is not None else -999)))
    counts = {"Leading": sum(1 for r in out if r["label"] == "Leading"),
              "Mediocre": sum(1 for r in out if r["label"] == "Mediocre"),
              "Lagging": sum(1 for r in out if r["label"] == "Lagging")}
    payload = {"as_of": d.get("as_of"), "industries": out, "counts": counts,
               "basis": "stock stage: UP=leading, MIXED=mediocre, DOWN=lagging；"
                        "行業標籤=最大佔比（平手當 Mediocre）；1M=成員中位數；"
                        "最強三隻=該行業 RS 最高"}
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return payload


def html(payload=None):
    d = payload or compute()
    inds = d.get("industries") or []
    if not inds:
        return '<div class="ml-note">DATA_UNAVAILABLE — 未取得行業資料</div>'
    c = d.get("counts") or {}
    total = sum(c.values()) or 1
    s = ['<div class="ml-wrap">']
    s.append('<div class="ml-sum">'
             f'<span><b style="color:{C_LEAD}">{100*c.get("Leading",0)/total:.1f}%</b>'
             f'Leading（{c.get("Leading",0)}）</span>'
             f'<span><b style="color:{C_MID}">{100*c.get("Mediocre",0)/total:.1f}%</b>'
             f'Mediocre（{c.get("Mediocre",0)}）</span>'
             f'<span><b style="color:{C_LAG}">{100*c.get("Lagging",0)/total:.1f}%</b>'
             f'Lagging（{c.get("Lagging",0)}）</span>'
             f'<span style="opacity:.55">數據日 {d.get("as_of")}</span></div>')

    for label, col in (("Leading", C_LEAD), ("Mediocre", C_MID), ("Lagging", C_LAG)):
        grp = [r for r in inds if r["label"] == label]
        if not grp:
            continue
        s.append(f'<div class="ml-g" style="color:{col}">{label} · {len(grp)}</div>')
        for r in grp:
            m1 = r.get("m1")
            m1s = "—" if m1 is None else f"{m1:+.2f}%"
            m1c = "" if m1 is None else ("color:#22c55e" if m1 > 0 else "color:#ef4444")
            ps = "".join(
                f'<a class="ml-p" href="https://www.tradingview.com/chart/?symbol={p["t"]}" '
                f'target="_blank" rel="noopener">{p["t"]} <b>{p["rs"]}</b></a>'
                for p in r.get("top3") or [])
            pups, pmid, pdn = r["pct"]
            s.append(
                f'<div class="ml-row"><div class="ml-l1">'
                f'<span class="ml-nm">{r["ind"]}</span>'
                f'<span class="ml-n">{r["n"]} 隻</span>'
                f'<span class="ml-m1" style="{m1c}">{m1s}</span></div>'
                f'<div class="ml-bw">'
                f'<i style="width:{pups}%;background:{C_LEAD}"></i>'
                f'<i style="width:{pmid}%;background:{C_MID}"></i>'
                f'<i style="width:{pdn}%;background:{C_LAG}"></i></div>'
                f'<div class="ml-ps">{ps}</div></div>')
    s.append('<p class="ml-note">'
             f'股票三態：UP = 領先、MIXED = 中庸、DOWN = 落後（同主題頁 stage 同一條式）。'
             f'行業標籤 = 最大佔比（平手當 Mediocre）。1M = 成員 1M 回報中位數。'
             f'每行右邊三隻 = 該行業 <b>RS 最高三隻</b>（0–99，同 Scan 同一把尺）。'
             f'只列 ≥{MIN_N} 隻嘅行業。數字由每次 build 重算，隨盤前／盤後更新。</p>')
    s.append("</div>")
    return "".join(s)


if __name__ == "__main__":
    p = compute()
    print(f"✓ leadership: {len(p['industries'])} 個行業 → {OUT}")
    for r in p["industries"][:6]:
        print(" ", r["label"], r["ind"], r["pct"], r["m1"],
              [x["t"] for x in r["top3"]])
