# -*- coding: utf-8 -*-
"""market_conditions_panel.py — 把 market_conditions.json 畫成 TraderLion 式面板"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "market_conditions.json")

C_UP, C_DN, C_MID = "#3b82f6", "#ec4899", "#94a3b8"

CSS = """
.mc-wrap{font-size:12px}
.mc-head{display:flex;align-items:center;gap:10px;margin:0 0 10px}
.mc-head h3{margin:0;font-size:15px;font-weight:800}
.mc-tag{padding:2px 8px;border-radius:5px;font-size:11px;font-weight:700}
.mc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-bottom:14px}
.mc-cell{border:1px solid rgba(148,163,184,.22);border-radius:8px;padding:7px 9px}
.mc-k{opacity:.6;font-size:11px}
.mc-v{font-size:15px;font-weight:800;font-variant-numeric:tabular-nums}
.mc-d{font-size:10.5px;opacity:.65}
.mc-sec{font-size:11.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;
  color:#8b9bb0;margin:14px 0 6px}
.mc-q{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px}
.mc-qc{border:1px solid rgba(148,163,184,.22);border-radius:8px;padding:7px 9px}
.mc-qt{text-decoration:none;color:inherit;font-weight:800;font-size:12.5px}
.mc-qr{font-variant-numeric:tabular-nums;font-size:11.5px}
.mc-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.mc-li{border:1px solid rgba(148,163,184,.22);border-radius:8px;padding:8px 10px}
.mc-lh{font-size:11px;opacity:.6;margin-bottom:4px}
.mc-lr a.mc-ln{text-decoration:none;color:inherit}
.mc-lr{display:flex;justify-content:space-between;gap:8px;font-variant-numeric:tabular-nums;padding:1px 0}
.mc-note{font-size:11px;opacity:.55;margin-top:12px;line-height:1.6}
@media(max-width:700px){.mc-grid{grid-template-columns:repeat(2,1fr)}}
"""


def _tag(v):
    if v is None:
        return ("—", C_MID)
    if v >= 60:
        return ("Positive", C_UP)
    if v >= 40:
        return ("Neutral", C_MID)
    return ("Negative", C_DN)


def _pn(v):
    if v is None:
        return ("—", C_MID)
    if v > 0:
        return (f"{v:+.2f}%", C_UP)
    if v < 0:
        return (f"{v:.2f}%", C_DN)
    return ("0.00%", C_MID)


def _load():
    try:
        return json.load(io.open(SRC, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return None


def html():
    d = _load()
    if not d:
        return '<div class="mc-note">DATA_UNAVAILABLE — 未跑 market_conditions.py</div>'

    br = d.get("breadth") or {}
    perf = d.get("perf") or {}
    dist = d.get("dist") or {}

    cells = []
    for k, label in (("above20", "SMA 20"), ("above50", "SMA 50"), ("above200", "SMA 200")):
        v = br.get(k)
        tg, col = _tag(v)
        prev = br.get(k + "_prev")
        dd = "" if (v is None or prev is None) else f"（前值 {prev}%）"
        cells.append(f'<div class="mc-cell"><div class="mc-k">{label} 之上</div>'
                     f'<div class="mc-v" style="color:{col}">'
                     f'{"—" if v is None else f"{v}%"}</div>'
                     f'<div class="mc-d">{tg} {dd}</div></div>')

    greens = sum(1 for k in ("above20", "above50", "above200")
                 if (br.get(k) or 0) >= 60)
    _m1 = (d.get("perf") or {}).get("m1")
    _dist = (d.get("dist") or {}).get("n25") or 0
    # 任何一項否決就唔准 Positive：distribution ≥5（Correction）或 1M < −3%
    if _dist >= 5 or (_m1 is not None and _m1 <= -3):
        head_tag = ("Negative", C_DN)
    elif greens >= 2 and (_m1 is None or _m1 > 0):
        head_tag = ("Positive", C_UP)
    elif greens == 0:
        head_tag = ("Negative", C_DN)
    else:
        head_tag = ("Neutral", C_MID)

    p = [f'<style>{CSS}</style><div class="mc-wrap">']
    p.append(f'<div class="mc-head"><h3>Market Conditions</h3>'
             f'<span class="mc-tag" style="background:{head_tag[1]}22;color:{head_tag[1]}">'
             f'{head_tag[0]}</span>'
             f'<span style="opacity:.55">數據日 {d.get("as_of")}</span></div>')

    p.append('<div class="mc-sec">Breadth & Trend（S&P500 之上）</div>')
    p.append(f'<div class="mc-grid">{"".join(cells)}</div>')

    p.append('<div class="mc-sec">Market Performance（SPY）</div>')
    pc = []
    for k, label in (("ytd", "YTD"), ("w1", "1W"), ("m1", "1M"), ("y1", "1Y"),
                     ("off52", "距 52 週高")):
        s, col = _pn(perf.get(k))
        pc.append(f'<div class="mc-cell"><div class="mc-k">{label}</div>'
                  f'<div class="mc-v" style="color:{col}">{s}</div></div>')
    vix = d.get("vix")
    vcol = C_DN if (vix or 0) >= 25 else (C_UP if (vix or 0) < 15 else C_MID)
    pc.append(f'<div class="mc-cell"><div class="mc-k">VIX</div>'
              f'<div class="mc-v" style="color:{vcol}">{vix if vix else "—"}</div></div>')
    p.append(f'<div class="mc-grid">{"".join(pc)}</div>')

    st = dist.get("state") or "—"
    scol = C_DN if st == "Correction" else C_UP
    p.append('<div class="mc-sec">Distribution Days</div>')
    p.append(f'<div class="mc-grid"><div class="mc-cell">'
             f'<div class="mc-k">25 個交易日內</div>'
             f'<div class="mc-v" style="color:{scol}">{dist.get("n25", "—")}</div>'
             f'<div class="mc-d">{st}（≥5 = Correction）</div></div>'
             f'<div class="mc-cell"><div class="mc-k">最近幾次</div>'
             f'<div class="mc-d">{"、".join(dist.get("days") or []) or "—"}</div></div></div>')

    qs = d.get("quotes") or []
    if qs:
        p.append('<div class="mc-sec">主要指數／資產</div><div class="mc-q">')
        for q in qs:
            s, col = _pn(q.get("chg"))
            side = "21EMA 上" if q.get("above21") else "21EMA 下"
            vr = q.get("vol_ratio")
            vrs = "" if vr is None else f' · 量 {vr:+.1f}%'
            p.append(f'<div class="mc-qc"><a class="mc-qt" href="https://www.tradingview.com/chart/?symbol={q["t"]}" target="_blank" rel="noopener">{q["t"]}</a>'
                     f'<div class="mc-qr">{q.get("px")}</div>'
                     f'<div class="mc-qr" style="color:{col}">{s}</div>'
                     f'<div class="mc-d">{side}{vrs}</div></div>')
        p.append('</div>')

    inds = d.get("inds") or {}
    if inds.get("d_up"):
        p.append('<div class="mc-sec">Industry Leaders & Laggards（ETF 池）</div>'
                 '<div class="mc-list">')
        for key, title in (("d_up", "Daily Leaders"), ("d_dn", "Daily Laggards"),
                           ("w_up", "Weekly Leaders"), ("w_dn", "Weekly Laggards")):
            rows = inds.get(key) or []
            if not rows:
                continue
            inner = "".join(
                f'<div class="mc-lr"><a class="mc-ln" href="https://www.tradingview.com/chart/?symbol={r["t"]}" target="_blank" rel="noopener">{r["t"]}</a>'
                f'<span style="color:{(C_UP if (r.get("1d") or 0) > 0 else C_DN)}">'
                f'{(r.get("1d") if key.startswith("d") else r.get("1w")):+.2f}%</span></div>'
                for r in rows)
            p.append(f'<div class="mc-li"><div class="mc-lh">{title}</div>{inner}</div>')
        p.append('</div>')

    mv = d.get("movers") or []
    if mv:
        p.append('<div class="mc-sec">Market Movers（升幅）</div><div class="mc-list"><div class="mc-li">')
        for r in mv:
            p.append(f'<div class="mc-lr"><a class="mc-ln" href="https://www.tradingview.com/chart/?symbol={r["t"]}" target="_blank" rel="noopener">{r["t"]}</a>'
                     f'<span style="color:{C_UP}">{r.get("chg", 0):+.2f}%</span></div>')
        p.append('</div></div>')

    p.append(f'<p class="mc-note">{d.get("na", "")}<br>'
             f'Distribution rule：{dist.get("rule", "")}<br>'
             f'Breadth tag：≥60 Positive／40–59 Neutral／&lt;40 Negative；'
             f'Market Conditions tag：distribution ≥5 或 1M ≤ −3% 一律 Negative；否則 三條廣度 ≥2 條 ≥60 且 1M>0 = Positive；0 條 ≥60 = Negative；其餘 Neutral。</p>')
    p.append('</div>')
    return "".join(p)


if __name__ == "__main__":
    print(html()[:300])
