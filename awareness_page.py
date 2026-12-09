"""獨立頁：Situational Awareness 完整版（對照 Alex Desjardins evening lag report 版面）。

研究用途、只供人手覆核，不接任何交易通道。所有指標自建，非 Alex／Levelvue 原指標。
"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "awareness.json")

GREEN, RED, BLUE, GRAY, AMBER = "#22c55e", "#ef4444", "#38bdf8", "#64748b", "#f59e0b"


def _spark(vals, col="#94a3b8", w=92, h=22):
    if not vals:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i/(len(vals)-1)*w:.1f},{h-2-(v-lo)/rng*(h-4):.1f}" for i, v in enumerate(vals))
    return (f'<svg viewBox="0 0 {w} {h}" class="sp"><polyline points="{pts}" fill="none" '
            f'stroke="{col}" stroke-width="1.1"/></svg>')


def _mini(title, status, col, spark, sub=""):
    return (f'<div class="c"><div class="ct">{title}</div>'
            f'<div class="cs" style="color:{col}">{status}</div>'
            f'{spark}<div class="cx">{sub}</div></div>')


def _hist(h, col=GRAY):
    """直方圖：中軸 0，負值向左紅、正值向右綠，當前位置標線。"""
    W, H = 210, 74
    cnt, step, lo = h["cnt"], h["step"], h["lo"]
    mx = h["max"] or 1
    n = len(cnt)
    bw = W / n
    zero = None
    p = [f'<svg viewBox="0 0 {W} {H}" class="hist">']
    for i, c in enumerate(cnt):
        x = i * bw
        hh = c / mx * (H - 18)
        centre = lo + (i + 0.5) * step
        col2 = RED if centre < 0 else GREEN
        p.append(f'<rect x="{x:.1f}" y="{H-16-hh:.1f}" width="{bw*0.82:.1f}" height="{hh:.1f}" fill="{col2}" opacity="0.55"/>')
    if lo < 0 < lo + n * step:
        zero = (0 - lo) / (n * step) * W
        p.append(f'<line x1="{zero:.1f}" y1="0" x2="{zero:.1f}" y2="{H-16}" stroke="#475569" stroke-width=".8" stroke-dasharray="3 3"/>')
    cx = (h["cur"] - lo) / (n * step) * W
    p.append(f'<line x1="{cx:.1f}" y1="0" x2="{cx:.1f}" y2="{H-14}" stroke="#e2e8f0" stroke-width="1"/>')
    p.append(f'<text x="{min(W-4,max(4,cx)):.1f}" y="9" fill="#e2e8f0" font-size="7" text-anchor="middle">{h["cur"]:+.2f}%</text>')
    p.append("</svg>")
    return "".join(p)


def _structure(d):
    piv = d["structure"]["pivots"]
    if not piv:
        return ""
    W, H = 210, 64
    ps = [p["p"] for p in piv]
    lo, hi = min(ps), max(ps)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i/(len(piv)-1)*(W-10)+5:.1f},{H-8-(p['p']-lo)/rng*(H-20):.1f}"
                   for i, p in enumerate(piv))
    out = [f'<svg viewBox="0 0 {W} {H}" class="strc"><polyline points="{pts}" fill="none" stroke="#94a3b8" stroke-width="1.1"/>']
    labels = d["structure"]["seq"][-len(piv):]
    for i, p in enumerate(piv):
        x = i / (len(piv) - 1) * (W - 10) + 5
        y = H - 8 - (p["p"] - lo) / rng * (H - 20)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{"#22c55e" if p["k"]=="H" else "#ef4444"}"/>')
        out.append(f'<text x="{x:.1f}" y="{y-5:.1f}" fill="#8fa1b6" font-size="5.8" text-anchor="middle">{labels[i]}</text>')
    out.append("</svg>")
    return "".join(out)


def _big(d):
    s = d["series"]
    px, e21, s50 = s["px"], s["e21"], s["s50"]
    W, H = 980, 300
    lo = min([v for v in px + [x for x in s50 if x] + e21])
    hi = max([v for v in px + [x for x in s50 if x] + e21])
    pad = (hi - lo) * 0.06
    lo -= pad
    hi += pad
    n = len(px)
    sx = lambda i: 8 + i / (n - 1) * (W - 16)
    sy = lambda v: H - 18 - (v - lo) / (hi - lo) * (H - 30)
    p = [f'<svg viewBox="0 0 {W} {H}" class="big">']

    def band(idx0, idx1):
        top = [(sx(i), sy(max(e21[i], s50[i] or e21[i]))) for i in range(idx0, idx1) if s50[i]]
        bot = [(sx(i), sy(min(e21[i], s50[i] or e21[i]))) for i in range(idx1 - 1, idx0 - 1, -1) if s50[i]]
        if len(top) > 1 and len(bot) > 1:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in top + bot)
            p.append(f'<polygon points="{pts}" fill="#3b82f6" opacity="0.045"/>')

    band(0, n)
    for i in range(1, n):
        col = GREEN if px[i] >= e21[i] else RED
        p.append(f'<line x1="{sx(i-1):.1f}" y1="{sy(px[i-1]):.1f}" x2="{sx(i):.1f}" y2="{sy(px[i]):.1f}" stroke="{col}" stroke-width="1.5"/>')
    for arr, col, wdt in ((e21, BLUE, 1.0), (s50, "#94a3b8", 1.2)):
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(arr) if v is not None)
        p.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wdt}" opacity=".9"/>')
    for frac in (0.15, 0.5, 0.85):
        v = lo + (hi - lo) * frac
        p.append(f'<text x="10" y="{sy(v):.1f}" fill="#54637a" font-size="7">{v:.0f}</text>')
    st = d["structure"]
    if st.get("last_hi"):
        y = sy(st["last_hi"])
        p.append(f'<line x1="8" y1="{y:.1f}" x2="{W-8}" y2="{y:.1f}" stroke="#64748b" stroke-width=".7" stroke-dasharray="5 4"/>')
        p.append(f'<text x="12" y="{y-4:.1f}" fill="#7c8ba1" font-size="8">LAST SWING HIGH {st["last_hi"]}</text>')
    if st.get("last_lo"):
        y = sy(st["last_lo"])
        p.append(f'<line x1="8" y1="{y:.1f}" x2="{W-8}" y2="{y:.1f}" stroke="#64748b" stroke-width=".7" stroke-dasharray="5 4"/>')
        p.append(f'<text x="12" y="{y-4:.1f}" fill="#7c8ba1" font-size="8">LAST SWING LOW {st["last_lo"]}</text>')
    p.append("</svg>")
    return "".join(p)


def _strips(d):
    st = d["strips"]
    names = [("daily", "DAILY"), ("weekly", "WEEKLY"), ("system", "SYSTEM"), ("cycle", "CYCLE")]
    out = []
    for key, lab in names:
        cells = "".join(
            f'<i class="{"on" if v else ("off" if v is not None else "na")}"></i>' for v in st[key])
        out.append(f'<div class="row"><span class="rl">{lab}</span><span class="rc">{cells}</span></div>')
    return "".join(out)


def _ext(d):
    e = d["ext"]
    v = e["v"]
    W, H = 980, 90
    lo, hi = -3.5, 3.5
    sx = lambda i: 8 + i / (len(v) - 1) * (W - 16)
    sy = lambda y: H - 10 - (y - lo) / (hi - lo) * (H - 18)
    p = [f'<svg viewBox="0 0 {W} {H}" class="extc">']
    for g in (2.0, -2.0):
        p.append(f'<line x1="8" y1="{sy(g):.1f}" x2="{W-8}" y2="{sy(g):.1f}" stroke="#ef4444" stroke-width=".6" opacity=".45" stroke-dasharray="4 4"/>')
        p.append(f'<text x="{W-10}" y="{sy(g)-3:.1f}" fill="#ef4444" font-size="7" text-anchor="end" opacity=".6">{g:+.1f}</text>')
    p.append(f'<line x1="8" y1="{sy(0):.1f}" x2="{W-8}" y2="{sy(0):.1f}" stroke="#334155" stroke-width=".7"/>')
    for i, val in enumerate(v):
        col = GREEN if val >= 0 else RED
        p.append(f'<rect x="{sx(i):.1f}" y="{min(sy(val),sy(0)):.1f}" width="2.4" height="{abs(sy(val)-sy(0))+0.6:.1f}" fill="{col}" opacity=".75"/>')
    p.append("</svg>")
    return "".join(p)


def build():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return ("Situational", f'<p>awareness 未載入：{type(e).__name__}</p>')

    r = d["risk"]
    g = r
    pos = sum(1 for x in (g["g5"], g["g10"], g["g21"], g["g63"]) if x > 0)
    risk_lab = "RISK ON" if pos >= 3 else ("RISK OFF" if pos <= 1 else "MIXED")
    risk_col = GREEN if pos >= 3 else (RED if pos <= 1 else AMBER)

    liq = r.get("liq") or {}
    gro = r.get("growth") or {}
    cre = r.get("credit") or {}
    vol = r.get("vol") or {}
    br = r.get("breadth") or {}

    liq_word = "Tightening" if (liq.get("slope") or 0) < 0 else "Loosening"
    gro_word = "Lagging" if (gro.get("slope") or 0) < 0 else "Leading"
    cre_word = "Easing" if (cre.get("slope") or 0) >= 0 else "Tightening"
    vol_word = "In Correction" if (vol.get("gap") or 0) > 0 else "Calm"

    def kv(k, v, col="#dbe4ef"):
        return f'<div class="kv"><span>{k}</span><b style="color:{col}">{v}</b></div>'

    gaps = "".join(kv(f"{n}D", f"{g[f'g{n}']:+.2f}%", GREEN if g[f'g{n}'] > 0 else RED)
                   for n in (5, 10, 21, 63))
    subs = (_mini("LIQUIDITY", liq_word, RED if liq_word == "Tightening" else GREEN,
                  _spark(liq.get("spark")), f"IWM {liq.get('gap',0):+.2f}% vs 10DMA")
            + _mini("BREADTH OF STRENGTH", "Weakening" if (br.get("d5") or 0) < 0 else "Strengthening",
                    RED if (br.get("d5") or 0) < 0 else GREEN, _spark(br.get("series")),
                    f"{br.get('now','—')}% >20MA · 5D {br.get('d5','—')}")
            + _mini("GROWTH LEADERSHIP", gro_word, RED if gro_word == "Lagging" else GREEN,
                    _spark(gro.get("spark")), f"QQQ/SPY {gro.get('gap',0):+.2f}% vs 20DMA")
            + _mini("CREDIT", cre_word, GREEN if cre_word == "Easing" else RED,
                    _spark(cre.get("spark")), f"HYG/IEF {cre.get('gap',0):+.2f}% vs 20DMA")
            + _mini("VOLATILITY", vol_word, RED if vol_word == "In Correction" else GREEN,
                    _spark(vol.get("spark")), f"VIX {vol.get('gap',0):+.2f}% vs 10DMA"))

    seq = d["structure"]["seq"]
    st_lab = "".join(seq[-2:]) if seq else "—"

    body = f"""<style>
.aw{{--bg:#0a0e14;--bd:#1c2430;--fg:#dbe4ef;--dim:#7c8ba1}}
.aw .grid5{{display:grid;grid-template-columns:1.35fr .85fr .85fr .85fr .95fr;gap:8px;align-items:start}}
.aw .awc{{background:#0d131b;border:1px solid var(--bd);border-radius:8px;padding:7px}}
.aw .c{{background:#0d1520;border:1px solid var(--bd);border-radius:5px;padding:4px 5px}}
.aw .ct{{font-size:7px;letter-spacing:.06em;color:#8fa1b6;line-height:1.2}}
.aw .cs{{font-size:9px;font-weight:700;margin:1px 0 2px;line-height:1.15}}
.aw .cx{{font-size:6.6px;color:#6b7b90;line-height:1.25}}
.aw .kv{{display:flex;justify-content:space-between;font-size:9px;color:#93a4ba;padding:1px 0}}
.aw .kv b{{font-variant-numeric:tabular-nums}}
.aw .sp{{width:100%;height:18px;display:block;margin:2px 0}}
.aw .hist,.aw .strc{{width:100%;height:auto;display:block}}
.aw .big,.aw .extc{{width:100%;height:auto;display:block}}
.aw .row{{display:flex;align-items:center;gap:6px;margin:2px 0}}
.aw .rl{{flex:0 0 46px;font-size:7px;color:#6b7b90;letter-spacing:.05em}}
.aw .rc{{flex:1 1 auto;display:flex;gap:1px}}
.aw .rc i{{flex:1 1 0;height:6px;border-radius:1px;display:block}}
.aw .rc i.on{{background:#22c55e}}
.aw .rc i.off{{background:#ef4444}}
.aw .rc i.na{{background:#1c2430}}
.aw .hd{{display:flex;justify-content:space-between;align-items:baseline;margin:0 0 6px}}
.aw .hd b{{font-size:19px;font-weight:700}}
.aw .hd i{{font-style:normal;font-size:9px;color:#6b7b90;letter-spacing:.1em}}
.aw .stats{{display:flex;gap:10px;font-size:9px;margin:6px 0 0;flex-wrap:wrap}}
.aw .stats span{{color:#6b7b90}}
.aw .stats b{{font-variant-numeric:tabular-nums}}
html[data-theme="light"] .aw .awc{{background:#fff;border-color:#e3e8f0}}
html[data-theme="light"] .aw .c{{background:#f8fafc;border-color:#e3e8f0}}
html[data-theme="light"] .aw .ct{{color:#64748b}}
html[data-theme="light"] .aw .cx{{color:#94a3b8}}
html[data-theme="light"] .aw .kv{{color:#475569}}
html[data-theme="light"] .aw .hd b{{color:#0f172a}}
html[data-theme="light"] .aw .hd i{{color:#94a3b8}}
html[data-theme="light"] .aw .stats span{{color:#94a3b8}}
html[data-theme="light"] .aw .rl{{color:#94a3b8}}
html[data-theme="light"] .aw .big text,html[data-theme="light"] .aw .extc text{{fill:#64748b}}
@media(max-width:900px){{
 .aw .grid5{{grid-template-columns:1fr 1fr}}
 .aw .hd b{{font-size:15px}}
}}
</style>
<div class="aw">
<div class="hd"><b>Situational Awareness</b><i>{d['as_of']} · EVENING LAG REPORT · 自建指標</i></div>
<div class="grid5">
  <div class="awc">
    <div style="border:1px solid {risk_col}66;border-radius:6px;padding:5px 6px;background:{risk_col}12">
      <div style="font-size:7.5px;letter-spacing:.08em;color:#8fa1b6">MARKET RISK</div>
      <div style="font-size:13px;font-weight:800;color:{risk_col};letter-spacing:.04em">{risk_lab}</div>
      <div class="kv"><span>距 5/10/21/63 日 SMA</span></div>
      {gaps}
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-top:5px">{subs}</div>
  </div>
  <div class="awc"><div class="ct">DAILY</div>
    <div class="cs" style="color:{RED if d['daily']['gap']<0 else GREEN}">
      {'DOWNSIDE EXTENDED' if d['daily']['gap'] < -0.5 else ('UPSIDE EXTENDED' if d['daily']['gap'] > 0.5 else 'IN RANGE')}</div>
    {_hist(d['daily']['hist'])}
    <div class="cx">距 10 日 SMA {d['daily']['gap']:+.2f}% · PRICE TIGHTEST {d['daily']['tight_pct']}% IN THE YEAR</div>
  </div>
  <div class="awc"><div class="ct">WEEKLY</div>
    <div class="cs" style="color:{RED if d['weekly']['gap']<0 else GREEN}">
      {'DOWNSIDE EXTENDED' if d['weekly']['gap'] < -2 else ('UPSIDE EXTENDED' if d['weekly']['gap'] > 2 else 'IN RANGE')}</div>
    {_hist(d['weekly']['hist'])}
    <div class="cx">距 10 週 SMA {d['weekly']['gap']:+.2f}%</div>
  </div>
  <div class="awc"><div class="ct">STRUCTURE</div>
    <div class="cs" style="color:{GREEN if st_lab=='HH' else RED}">{'HIGHER HIGHS · HIGHER LOWS' if st_lab=='HH' else ('LOWER HIGHS · LOWER LOWS' if 'LL' in st_lab else 'MIXED')}</div>
    {_structure(d)}
    <div class="cx">LAST SWING HIGH {d['structure'].get('last_hi','—')}｜LOW {d['structure'].get('last_lo','—')}</div>
  </div>
  <div class="awc"><div class="ct">BREADTH</div>
    <div class="cs" style="color:{RED if (br.get('d5') or 0)<0 else GREEN}">
      {'LOWER HIGHS · LOWER LOWS' if (br.get('d5') or 0) < 0 else 'HIGHER HIGHS · HIGHER LOWS'}</div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:3px 6px">
      {kv('5D', f"{br.get('d5','—')}")}{kv('10D', f"{br.get('d10','—')}")}
      {kv('21D', f"{br.get('d21','—')}")}{kv('NOW', f"{br.get('now','—')}%")}
    </div>
    {_spark(br.get('series'), '#94a3b8', 210, 30)}
    <div class="cx">{'NOTHING STRETCHED' if abs(br.get('d5') or 0) < 3 else 'STRETCHED'}</div>
  </div>
</div>

<div class="awc" style="margin-top:8px">
  <div class="ct">QQQ vs 21EMA &amp; 50SMA · 1 YEAR</div>
  {_big(d)}
  <div class="stats">
    <span>TODAY <b style="color:{GREEN if d['stats']['today']>=0 else RED}">{d['stats']['today']:+.2f}%</b></span>
    <span>5DAY <b>{d['stats']['d5']:+.2f}%</b></span>
    <span>10DAY <b>{d['stats']['d10']:+.2f}%</b></span>
    <span>15DAY <b>{d['stats']['d15']:+.2f}%</b></span>
    <span>FROM 52W <b style="color:{RED}">{d['stats']['from52w']:+.2f}%</b></span>
  </div>
  <div style="margin-top:6px">{_strips(d)}</div>
  <div class="ct" style="margin-top:8px">EXTENDED（距 10 日 SMA，±2 ATR 界）</div>
  {_ext(d)}
</div>
</div>"""
    return ("Situational Awareness", body)
