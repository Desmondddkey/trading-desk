# -*- coding: utf-8 -*-
"""theme_stage_page.py — 「主題」tab（四階段 S1–S4）呈現層。

Data 由 stage_theme.py 產生（唯一實作），呢個模組只讀 data/stage_theme.json。
缺失一律顯示 —（Missing ≠ Zero）。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "stage_theme.json")

C_S1 = "#6b7280"
C_S2 = "#3b82f6"
C_S3 = "#c8a63a"
C_S4 = "#ec4899"
HCOL = {"Strong": "#3ddc97", "Healthy": "#7DBE8A", "Neutral": "#f5c542", "Weak": "#ff8b8b"}
HZH = {"Strong": "強", "Healthy": "健", "Neutral": "中", "Weak": "弱"}

PERF = os.path.join(HERE, "data", "theme_perf.json")
JSF = os.path.join(HERE, "theme_stage_page.js")
PCSS = """
.thp-pills{display:flex;gap:6px;margin:0 0 10px;flex-wrap:wrap}
.thp-pill{appearance:none;background:rgba(148,163,184,.12);border:1px solid rgba(148,163,184,.28);
  border-radius:999px;padding:4px 11px;font-size:12.5px;font-weight:800;color:inherit;
  text-decoration:none;cursor:pointer;opacity:.62}
.thp-pill.on{opacity:1;border-color:rgba(59,130,246,.75);background:rgba(59,130,246,.18)}
.thp-list{display:none}
.thp-list.on{display:block}
.thp-row{display:flex;align-items:center;gap:6px;padding:3px 0;
  border-bottom:1px solid rgba(148,163,184,.08)}
.thp-nm{flex:0 0 40%;font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.q1{color:#3ddc97}.q2{color:#3b82f6}.q3{color:#f5c542}.q4{color:#ec4899}
html[data-theme="light"] .q1{color:#0f7a52}
html[data-theme="light"] .q2{color:#1d4ed8}
html[data-theme="light"] .q3{color:#8a6d00}
html[data-theme="light"] .q4{color:#c2185b}
.thp-bw{flex:1 1 auto;position:relative;height:9px;display:flex;align-items:center}
.thp-mid{position:absolute;left:50%;top:-1px;bottom:-1px;width:1px;background:currentColor;
  opacity:.18}
.thp-bar{position:absolute;height:8px;border-radius:2px}
.thp-v{flex:0 0 58px;text-align:right;font-size:12px;font-weight:800;
  font-variant-numeric:tabular-nums}
.thc-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:4px}
.thc-card{display:block;text-decoration:none;color:inherit;border:1px solid rgba(148,163,184,.18);
  border-radius:10px;padding:7px 8px 6px;background:rgba(148,163,184,.04)}
.thc-card:hover{border-color:rgba(59,130,246,.5)}
.thc-top{display:flex;justify-content:space-between;align-items:baseline;gap:6px}
.thc-tk{font-size:13px;font-weight:800;letter-spacing:.01em}
.thc-rs{font-size:13px;font-weight:800;color:#3b82f6;font-variant-numeric:tabular-nums}
.thc-svg{width:100%;height:78px;display:block;margin:4px 0 3px}
.thc-star{color:#f5c542;font-size:13px;margin-left:4px;line-height:1}
.thc-px{font-size:10.5px;opacity:.7;font-variant-numeric:tabular-nums}
.thc-px2{font-size:10px;opacity:.6;font-variant-numeric:tabular-nums;margin-top:1px}
"""

CSS = """
.ths-bar{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:2px 0 10px}
.ths-bar span{display:block;height:100%}
.ths-chips{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;margin:0 0 12px}
.ths-chip{border:1px solid rgba(148,163,184,.25);border-radius:10px;padding:7px 6px 6px;
  background:rgba(148,163,184,.06)}
.ths-chip .k{font-size:10.5px;letter-spacing:.06em;opacity:.6;font-weight:800}
.ths-chip .v{font-size:19px;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}
.ths-chip .n{font-size:10.5px;opacity:.55;font-variant-numeric:tabular-nums}
.ths-svg{display:block;width:100%;height:auto;margin:2px 0 4px}
.ths-lg{display:flex;gap:14px;font-size:11.5px;opacity:.72;margin:0 0 2px}
.ths-lg i{display:inline-block;width:16px;height:2.5px;border-radius:2px;vertical-align:3px;
  margin-right:5px}
.ths-rd{font-size:13.5px;line-height:1.55;margin:10px 0 0}
.ths-tbl{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums;
  table-layout:fixed}
.ths-tbl th{text-align:left;font-size:10px;letter-spacing:.03em;opacity:.6;font-weight:700;
  padding:5px 3px;border-bottom:1px solid rgba(148,163,184,.3);white-space:nowrap}
.ths-tbl td{padding:4px 3px;border-bottom:1px solid rgba(148,163,184,.1);white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis}
.ths-tbl col.c-g{width:auto}
.ths-hb{font-size:11px;font-weight:800;letter-spacing:.02em}
.ths-dn{opacity:.45}
.thi-row{padding:5px 0;border-bottom:1px solid rgba(148,163,184,.1)}
.thi-seg{float:right;display:inline-flex;gap:4px;font-weight:600}
.thi-b{font:inherit;font-size:11px;padding:1px 8px;border-radius:999px;cursor:pointer;
  background:transparent;color:inherit;opacity:.55;border:1px solid rgba(148,163,184,.35)}
.thi-b.on{opacity:1;border-color:#3b82f6;color:#3b82f6}
.thi-l1{display:flex;align-items:center;gap:7px}
.thi-nm{flex:1 1 auto;font-size:12.5px;font-weight:600;overflow:hidden;
  text-overflow:ellipsis;white-space:nowrap}
.thi-bw{flex:0 0 62px;height:7px;border-radius:4px;background:rgba(148,163,184,.18);
  overflow:hidden}
.thi-bf{display:block;height:100%;border-radius:4px}
.thi-v{flex:0 0 36px;text-align:right;font-size:12px;font-weight:800;
  font-variant-numeric:tabular-nums}
.thi-l2{font-size:10.5px;opacity:.55;margin-top:2px;font-variant-numeric:tabular-nums}
"""


def _j(p):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _svg(hist):
    """兩條線：S2%（藍）同 S4%（粉），60 個交易日，固定 0–100 軸。"""
    if len(hist) < 5:
        return ""
    W, H, PL, PR, PT, PB = 320, 108, 4, 4, 6, 14
    n = len(hist)
    def x(i):
        return PL + (W - PL - PR) * i / max(1, n - 1)
    def y(v):
        return PT + (H - PT - PB) * (1 - v / 100.0)
    def line(key, col):
        pts = " ".join(f"{x(i):.1f},{y(h[key]):.1f}" for i, h in enumerate(hist))
        return (f'<polyline fill="none" stroke="{col}" stroke-width="1.6" '
                f'stroke-linejoin="round" points="{pts}"/>')
    grid = "".join(
        f'<line x1="{PL}" x2="{W-PR}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
        f'stroke="currentColor" stroke-opacity=".12" stroke-width="1"/>'
        for v in (0, 50, 100))
    lbl = (f'<text x="{PL}" y="{H-3}" font-size="8" fill="currentColor" opacity=".45">'
           f'{hist[0]["d"][5:]}</text>'
           f'<text x="{W-PR}" y="{H-3}" font-size="8" fill="currentColor" opacity=".45" '
           f'text-anchor="end">{hist[-1]["d"][5:]}</text>')
    return (f'<svg class="ths-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="none" '
            f'role="img" aria-label="S2 同 S4 百分比走勢">'
            f'{grid}{line("s4", C_S4)}{line("s2", C_S2)}{lbl}</svg>')


def _scatter(d) -> str:
    """主題輪動圖：X = 1W 超額（vs 全池中位數），Y = 1M 超額。
    右上=已確認領導；右下=剛轉強（最早機會）；左上=轉弱；左下=弱。"""
    themes = d.get("themes") or []
    bench = d.get("bench") or {}
    b1w = bench.get("1W") or 0.0
    b1m = bench.get("1M") or 0.0
    pts = []
    for t in themes:
        r = t.get("r") or {}
        if r.get("1W") is None or r.get("1M") is None:
            continue
        pts.append((t["name"], t["n"], float(r["1W"]) - float(b1w),
                    float(r["1M"]) - float(b1m)))
    if len(pts) < 4:
        return ""
    W, H = 340, 258
    PL, PR, PT, PB = 30, 10, 10, 18
    xs = [p[2] for p in pts]
    ys = [p[3] for p in pts]
    x0 = min(min(xs) - 6, -6)
    x1 = max(max(xs) + 6, 6)
    y0 = min(min(ys) - 6, -6)
    y1 = max(max(ys) + 6, 6)

    def X(v):
        return PL + (W - PL - PR) * (v - x0) / (x1 - x0)

    def Y(v):
        return PT + (H - PT - PB) * (1 - (v - y0) / (y1 - y0))

    def col(x, y):
        if x > 0 and y > 0:
            return "#3ddc97"          # 已確認（1W＋ 1M＋）
        if x > 0:
            return "#3b82f6"          # 剛轉強（1W 好、1M 未）
        if y > 0:
            return "#f5c542"          # 轉弱（1M 好、1W 差）
        return "#ec4899"              # 弱

    out = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block" '
           f'role="img" aria-label="主題輪動圖">']
    # 象限底色
    out.append(f'<rect x="{X(0):.1f}" y="{PT}" width="{W-PR-X(0):.1f}" '
               f'height="{Y(0)-PT:.1f}" fill="#3ddc97" opacity=".07"/>')
    out.append(f'<rect x="{X(0):.1f}" y="{Y(0):.1f}" width="{W-PR-X(0):.1f}" '
               f'height="{H-PB-Y(0):.1f}" fill="#3b82f6" opacity=".07"/>')
    out.append(f'<rect x="{PL}" y="{PT}" width="{X(0)-PL:.1f}" '
               f'height="{Y(0)-PT:.1f}" fill="#f5c542" opacity=".06"/>')
    out.append(f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="{PT}" y2="{H-PB}" '
               f'stroke="currentColor" stroke-opacity=".22" stroke-width="1"/>')
    out.append(f'<line x1="{PL}" x2="{W-PR}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" '
               f'stroke="currentColor" stroke-opacity=".22" stroke-width="1"/>')
    out.append(f'<text x="{PL}" y="{H-5}" font-size="7.5" fill="currentColor" opacity=".5">'
               f'1W 超額 {x0:.0f}%</text>')
    out.append(f'<text x="{W-PR}" y="{H-5}" font-size="7.5" fill="currentColor" opacity=".5" '
               f'text-anchor="end">{x1:.0f}%</text>')
    out.append(f'<text x="2" y="{PT+7}" font-size="7.5" fill="currentColor" opacity=".5">'
               f'1M +{y1:.0f}%</text>')
    out.append(f'<text x="2" y="{H-PB-3}" font-size="7.5" fill="currentColor" opacity=".5">'
               f'{y0:.0f}%</text>')

    # ① ② ③ = 綜合排名最高三個（1W 超額 + 1M 超額，兩條軸等權）。
    # 兩軸都係超額，所以排名 = 距離原點喺「強」方向嘅距離，唔會偏袒單一週期。
    _top3 = sorted(pts, key=lambda p: -(p[2] + p[3]))[:3]
    _rank = {p[0]: i + 1 for i, p in enumerate(_top3)}
    _gl = {1: "①", 2: "②", 3: "③"}

    placed = []
    for name, n, xv, yv in sorted(pts, key=lambda p: -p[1]):
        cx, cy = X(xv), Y(yv)
        r = 3.6 + 7.4 * min(1.0, (n / 25.0) ** 0.5)
        c = col(xv, yv)
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{c}" '
                   f'fill-opacity=".75" stroke="{c}" stroke-width="1" '
                   f'data-thm="{name}" style="cursor:pointer"><title>{name}｜'
                   f'1W {xv+b1w:+.1f}%｜1M {yv+b1m:+.1f}%｜{n} 隻</title></circle>')
        # 只標「值得標」嘅點；密集區其餘點靠 tooltip + 下方列表，
        # 全部標會疊成一團（實測 21 個標籤喺原點附近疊死）。
        _g = _gl.get(_rank.get(name))
        if abs(xv) < 10 and abs(yv) < 5 and not _g:
            continue
        lx, ly = cx + r + 2.0, cy + 2.6
        for i in range(5):
            hit = any(abs(ly - py) < 7.8 and abs(lx - px) < 50 for px, py in placed)
            if not hit:
                break
            ly = cy + 2.6 + (9.0 if i % 2 == 0 else -9.0) * ((i // 2) + 1)
        placed.append((lx, ly))
        _disp = (f'{_g} {name}' if _g else name)
        _wgt = ' font-weight="700"' if _g else ''
        _op = ".96" if _g else ".82"
        out.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="7.6" fill="currentColor" '
                   f'opacity="{_op}"{_wgt} data-thm="{name}" '
                   f'style="cursor:pointer">{_disp}</text>')
    out.append("</svg>")
    return "".join(out)


def perf_html() -> str:
    """主題表現榜（Today／1W／1M／3M／YTD）—— 面板最頂。"""
    d = _j(PERF)
    if d.get("status") != "OK" or not d.get("themes"):
        return ('<div class="nxt-block"><h3>主題表現</h3>'
                '<p class="nxt-note" style="margin:0">— 未取得數據（唔會當 0）。</p></div>')
    periods = d.get("periods") or []
    themes = d["themes"]
    bch = d.get("bench") or {}
    bench1w = float(bch.get("1W") or 0.0)
    bench1m = float(bch.get("1M") or 0.0)

    def _qcls(t) -> str:
        """同輪動圖同一個四象限規則（X = 1W 超額、Y = 1M 超額）。
        回 CSS class 而唔係 inline hex：淺色主題要另一組深色，寫死 hex 會變隱形字。"""
        r = t.get("r") or {}
        if r.get("1W") is None or r.get("1M") is None:
            return ""
        x = float(r["1W"]) - bench1w
        y = float(r["1M"]) - bench1m
        if x > 0 and y > 0:
            return "q1"               # 已確認
        if x > 0:
            return "q2"               # 剛轉強
        if y > 0:
            return "q3"               # 轉弱
        return "q4"                   # 弱
    default = "1M" if "1M" in periods else (periods[0] if periods else "")
    pills, lists = [], []
    for p in periods:
        vals = [(t, t["r"].get(p)) for t in themes]
        vals = [(t, v) for t, v in vals if v is not None]
        vals.sort(key=lambda kv: -kv[1])
        mx = max((abs(v) for _, v in vals), default=0.0) or 1.0
        rows = []
        for t, v in vals:
            w = abs(float(v)) / mx * 50.0
            col = C_S2 if v >= 0 else C_S4
            pos = (f"left:50%;width:{w:.1f}%" if v >= 0
                   else f"right:50%;width:{w:.1f}%")
            nm = t["name"]
            rows.append(
                f'<div class="thp-row" data-thm="{nm}" title="{nm}｜{t["n"]} 隻">'
                f'<span class="thp-nm {_qcls(t)}">{nm}</span>'
                f'<span class="thp-bw"><i class="thp-mid"></i>'
                f'<i class="thp-bar" style="{pos};background:{col}"></i></span>'
                f'<span class="thp-v" style="color:{col}">{float(v):+.2f}%</span></div>')
        on = " on" if p == default else ""
        pills.append(f'<a href="#" class="thp-pill{on}" data-p="{p}">{p}</a>')
        lists.append(f'<div class="thp-list{on}" data-p="{p}">' + "".join(rows) + "</div>")

    js = "<script>" + io.open(JSF, encoding="utf-8").read() + "</script>"
    name_to_top = {t["name"]: (t.get("top") or []) for t in themes}
    # 行業成員用 IND: 前綴，避免同名（例如 Software 主題 vs Packaged Software 行業）
    for g in d.get("industries") or []:
        name_to_top["IND:" + g["name"]] = g.get("members") or []
    data_json = json.dumps(name_to_top, ensure_ascii=False, separators=(",", ":"))
    scatter = _scatter(d)
    return (_ers() + '<div class="nxt-block" id="thp-wrap"><h3>主題表現（成員回報中位數）</h3>'
            f'<div class="thp-pills">{"".join(pills)}</div>'
            f'{"".join(lists)}'
            f'<p class="nxt-note">{d.get("as_of", "—")}｜{len(themes)} 個主題'
            f'（{len(d.get("dropped") or [])} 個成員不足 {d.get("min_n", 5)} 隻唔顯示）'
            f'｜池 {d.get("universe", "—")} 隻。中位數＝一隻暴漲唔會蓋過成個主題。'
            f'<br><span style="color:#3ddc97">綠</span> 已確認｜'
            f'<span style="color:#3b82f6">藍</span> 剛轉強｜'
            f'<span style="color:#f5c542">黃</span> 轉弱｜'
            f'<span style="color:#ec4899">粉</span> 弱（同輪動圖同一個四象限）。</p>'
            '</div>'
            + (f'<div class="nxt-block"><h3>主題輪動圖（X 1W 超額／Y 1M 超額）</h3>'
               f'{scatter}'
               f'<p class="nxt-note">右上 <b>已確認</b>（1W＋1M 都贏大市）｜右下 '
               f'<b>剛轉強</b>（最早，1W 先動、1M 未）｜左上 <b>轉弱</b>（1M 仲好但 1W 已跌）｜'
               f'左下 弱。泡泡大細 = 成員數。超額 = 減全池中位數'
               f'（1W {bench1w:+.1f}%／1M {bench1m:+.1f}%）。'
               f'<br><b>① ② ③</b> = 綜合排名頭三（1W 超額 + 1M 超額，兩軸等權）。'
               f'只標偏離大市最多嘅主題；其餘點撳落去或睇下表。</p>'
               f'<div id="thp-detail" style="display:none;margin-top:8px"></div></div>'
               if scatter else '')
            + f'<script type="application/json" id="thp-data">{data_json}</script>'
            + js)


def _ers() -> str:
    try:
        import etf_rs_block as _ers
        return _ers.block()
    except Exception:                                        # noqa: BLE001
        return ""


def panel_html() -> str:
    d = _j(SRC)
    head = ('<div class="nxt-block"><h3>主題 · 四階段 S1–S4</h3>')
    if d.get("status") != "OK" or not d.get("rows"):
        return ('<section class="nxt-panel" id="panel-theme">' + _ers() +
                '<div class="nxt-block"><h3>主題 · 四階段 S1–S4</h3>'
                '<p class="nxt-note" style="margin:0">— 未取得數據（唔會當 0）。</p></div></section>')

    p, c = d.get("pct") or {}, d.get("counts") or {}
    order = [("S1", C_S1), ("S2", C_S2), ("S3", C_S3), ("S4", C_S4)]
    bar = "".join(f'<span style="width:{p.get(k, 0)}%;background:{col}"></span>'
                  for k, col in order)
    chips = "".join(
        f'<div class="ths-chip"><div class="k" style="color:{col}">{k}</div>'
        f'<div class="v" style="color:{col}">{p.get(k, "—")}%</div>'
        f'<div class="n">{c.get(k, "—")} 隻</div></div>' for k, col in order)

    hist = d.get("history") or []
    s2_now = p.get("S2") or 0
    s4_now = p.get("S4") or 0
    if s4_now >= 55:
        rd = (f'S4 <b>{s4_now}%</b> 過半 → 大市仍然向下，'
              f'S2 只有 {s2_now}%。呢個環境嘅默認動作係<b>唔加倉</b>，'
              f'唔係揀邊隻股。')
    elif s2_now >= 40:
        rd = f'S2 <b>{s2_now}%</b> 主導 → 推進階段，可以正常做突破。'
    else:
        rd = (f'S2 {s2_now}%／S4 {s4_now}% → 分裂市：'
              f'只做自己行業 S2 最高嗰兩三個，其餘唔做。')
    if len(hist) >= 11:
        dd = hist[-1]["s2"] - hist[-11]["s2"]
        rd += (f'<br>S2 線 10 日 <b>{dd:+.1f}pp</b>'
               f'（{"改善" if dd > 0.5 else "轉差" if dd < -0.5 else "橫行"}）。')
    elif len(hist) >= 2:
        dd = hist[-1]["s2"] - hist[0]["s2"]
        rd += f'<br>S2 線期內 <b>{dd:+.1f}pp</b>。'

    rows = []
    for _i, r in enumerate(d["rows"]):
        col = HCOL.get(r.get("health"), "currentColor")
        lb = HZH.get(r.get("health"), "—")
        d2 = r.get("d_s2")
        d2s = "—" if d2 is None else f'{d2:+.0f}pp'
        s2 = r.get("s2") or 0
        g = r["group"]
        rows.append(
            f'<div class="thi-row" data-thm="IND:{g}" data-rank="{_i + 1}" '
            f'style="cursor:pointer{";display:none" if _i >= 5 else ""}" '
            f'title="{g}｜撳睇最強個股">'
            f'<div class="thi-l1">'
            f'<span class="thi-nm" style="color:{col}">{g}</span>'
            f'<span class="thi-bw"><i class="thi-bf" '
            f'style="width:{min(100, s2)}%;background:{C_S2}"></i></span>'
            f'<span class="thi-v" style="color:{C_S2}">{s2}%</span></div>'
            f'<div class="thi-l2">N {r.get("n", "—")} 隻 · '
            f'S1 {r.get("s1", "—")}% · S3 {r.get("s3", "—")}% · '
            f'<span style="color:{C_S4}">S4 {r.get("s4", "—")}%</span> · '
            f'ΔS2 {d2s} · <b style="color:{col}">{lb}</b></div></div>')

    import leadership_panel as _mlp
    _ml_html = _mlp.html()
    import market_conditions_panel as _mcp
    _mc_html = _mcp.html()
    _tabs = ('<div class="ml-tabs">'
             '<button class="ml-b on" data-ml="0">主題</button>'
             '<button class="ml-b" data-ml="1" title="Market Leadership">Leadership</button>'
             '<button class="ml-b" data-ml="2" title="Market Conditions">Conditions</button>'
             '<button class="ml-b" data-ml="3">RS Alpha</button><button class="ml-b" data-ml="4">位置</button><button class="ml-b" data-ml="5">高低</button><button class="ml-b" data-ml="6">JS RS</button></div>')
    h = ['<section class="nxt-panel" id="panel-theme">',
         '<style>' + _mlp.CSS + '</style>',
         '<div id="mlPanel" style="display:none">' + _ml_html + '</div>',
         '<div id="mcPanel" style="display:none">' + _mc_html + '</div>',
         '<div id="raPanel" style="display:none">' + __import__("rs_alpha_panel").html() + '</div>',
         '<div id="lmPanel" style="display:none">' + __import__("leaders_map_panel2").html_block() + '</div>',
         '<div id="hlPanel" style="display:none">' + __import__("highlow_panel").html_block() + '</div>',
         '<div id="jsrsPanel" style="display:none">' + __import__("jsrs_panel").html_block() + '</div>',
         '<div id="thPanel">',
         perf_html(), head,
         f'<p class="nxt-note" style="margin:0 0 8px">{d.get("as_of", "—")}｜'
         f'覆蓋 {d.get("covered", "—")}/{d.get("universe", "—")} 隻'
         f'（歷史不足 {d.get("universe", 0) - d.get("covered", 0)} 隻剔除）</p>',
         f'<div class="ths-bar">{bar}</div>',
         f'<div class="ths-chips">{chips}</div>',
         f'<div class="ths-lg"><span><i style="background:{C_S2}"></i>S2 推進</span>'
         f'<span><i style="background:{C_S4}"></i>S4 下跌</span></div>',
         _svg(hist),
         f'<p class="ths-rd">{rd}</p>',
         '</div>',
         '<div class="nxt-block"><h3>行業分佈（按 S2 排）'
         '<span class="thi-seg">'
         '<button class="thi-b on" data-n="5">Top 5</button>'
         f'<button class="thi-b" data-n="0">全部 {len(rows)}</button>'
         '</span></h3>',
         "".join(rows),
         '<div id="thi-detail" style="display:none;margin-top:10px"></div>',
         f'<p class="nxt-note">N = 該行業有幾多隻股（<b>家數，唔係 RS</b>）。'
         f'健 = 強/健/中/弱（S2%−S4%：≥+5／≥−15／≥−35／其餘）。'
         f'只列 ≥{d.get("def", {}).get("min_n", 5)} 隻嘅行業'
         f'（{d.get("groups_shown", "—")}/{d.get("groups_total", "—")} 個）；'
         f'N&lt;10 嘅百分比波動大。ΔS2 = 相對 20 個交易日前（pp）。'
         f'<br>撳行業名 = 該行業最強個股（按 RS）。</p></div>',
         '<div class="nxt-block"><h3>定義（可以自己覆核）</h3>'
         '<p class="nxt-note" style="margin:0">'
         'MA150（≈30 週線）＋斜率（20 日／60 日，ATR 單位）。'
         '價&gt;MA 且升 = S2；價&gt;MA 但唔升 = S3；'
         '價≤MA 且跌（或低於 MA 超過 2 ATR）= S4；其餘貼近 MA = S1。<br>'
         '健康 = S2% − S4%：≥+5 Strong、≥−15 Healthy、≥−35 Neutral、其餘 Weak。'
         '<br>呢個係按定義自建，唔係 Deepvue 原指標；我哋池係流動股 '
         f'{d.get("universe", "—")} 隻，唔可以同全美股家數直接比。</p></div>',
         '</div>',
         '<script>document.addEventListener("click",function(e){'
         'var b=e.target.closest?e.target.closest(".ml-b"):null; if(!b) return;'
         'var k=b.dataset?b.dataset.ml:null; if(k===null||k===undefined) return;'
         'var ids=["thPanel","mlPanel","mcPanel","raPanel","lmPanel","hlPanel","jsrsPanel"];'
         'ids.forEach(function(id,i){var el=document.getElementById(id);'
         'if(el) el.style.display=(String(i)===String(k))?"":"none";});'
         'document.querySelectorAll(".ml-b").forEach(function(x){'
         'x.classList.toggle("on",x===b);});'
         'window.scrollTo({top:0,behavior:"smooth"});'
         '});</script>',
         _tabs,
         '</section>']
    return "".join(h)


if __name__ == "__main__":
    print(panel_html()[:400])
