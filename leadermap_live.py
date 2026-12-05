# -*- coding: utf-8 -*-
"""leadermap_live.py — RS Leader 位置圖（即時 SVG）

Desmond 2026-12-05：「rae 生成呢個圖既 logic，配合 RS Leader 個頁既資料放入去」

logic 同 rs_scan 完全一樣（唔准第二套公式）：
    X = (close − EMA21) / ATR14   ← screener.json 嘅 d21
    Y = (close − SMA50) / ATR14   ← screener.json 嘅 atrx
    顏色 = 評分 A+ 綠 / A 橙 / B 藍（C、D 唔畫：唔喺射程）
    綠框 = 買入區 X 0–2（21EMA 2 ATR）、Y 0–4
    紅虛線 = ATRX 4（過度延伸硬刪）
池 = RS ≥ 90 嘅領導股；每點都標代號（密集區用幼線連返）。
"""
from __future__ import annotations

import html as _h
import io
import json
import os

WEB = os.path.dirname(os.path.abspath(__file__))
SCREENER = os.path.join(WEB, "data", "screener.json")


def _esc(v):
    return _h.escape(str(v)) if v is not None else ""


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def live_map() -> str:
    try:
        d = json.load(io.open(SCREENER, encoding="utf-8"))
    except (OSError, ValueError):
        return ('<div class="lm-empty">⛔ <b>DATA_UNAVAILABLE</b><br>'
                '讀唔到 data/screener.json</div>')
    rows = d.get("rows") or []
    as_of = (d.get("as_of") or "")[:10]

    pool = [r for r in rows
            if (_f(r.get("rs")) or 0) >= 90
            and _f(r.get("d21")) is not None and _f(r.get("atrx")) is not None]
    if not pool:
        return ('<div class="lm-empty">⛔ <b>DATA_UNAVAILABLE</b><br>'
                'RS ≥ 90 冇一隻有 X/Y 座標。</div>')

    try:
        import charts as _c
        meta = _c.screener_meta([r["t"] for r in pool])
    except Exception:                                        # noqa: BLE001
        meta = {}

    gcol = {0: "#22c55e", 1: "#f97316", 2: "#3b82f6"}
    pts, hid = [], 0
    for r in pool:
        g = (meta.get(r["t"]) or {}).get("g")
        if g not in gcol:
            hid += 1                      # C / D（或冇評分）唔喺射程，唔畫
            continue
        pts.append((r["t"], _f(r["d21"]), _f(r["atrx"]), gcol[g]))
    if not pts:
        return ('<div class="lm-empty">⛔ <b>DATA_UNAVAILABLE</b><br>'
                'RS ≥ 90 全部係 C/D，冇嘢可畫。</div>')

    W, H = 900, 620
    PL, PR, PT, PB = 46, 14, 14, 30
    pw, ph = W - PL - PR, H - PT - PB
    xmin = min(-1.0, min(p[1] for p in pts) - 0.3)
    xmax = max(3.0, max(p[1] for p in pts) + 0.3)
    ymin, ymax = -1.0, 5.0

    def px(x):
        return PL + (x - xmin) / (xmax - xmin) * pw

    def py(y):
        return PT + ph - (y - ymin) / (ymax - ymin) * ph

    out = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block" '
           'role="img" aria-label="RS Leader 位置圖">']
    out.append(f'<rect x="{px(0):.1f}" y="{py(4):.1f}" width="{px(2) - px(0):.1f}" '
               f'height="{py(0) - py(4):.1f}" fill="rgba(34,197,94,.13)" '
               'stroke="rgba(34,197,94,.5)" stroke-dasharray="4 3" rx="3"/>')
    _tx, _ty = px(1), py(4) - 6
    out.append(f'<text x="{_tx:.1f}" y="{_ty:.1f}" font-size="11" fill="#22c55e" '
               'text-anchor="middle">買入區 X 0–2 / Y 0–4</text>')
    # 標題本身都佔位：唔預留嘅話點嘅 label 會疊上「買入區」幾隻字
    placed = [(_tx - 66, _ty - 11, _tx + 66, _ty + 3)]
    for gx in (0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        if xmin <= gx <= xmax:
            out.append(f'<line x1="{px(gx):.1f}" y1="{PT}" x2="{px(gx):.1f}" '
                       f'y2="{PT + ph}" stroke="rgba(128,128,128,.16)"/>')
            out.append(f'<text x="{px(gx):.1f}" y="{PT + ph + 15}" font-size="10" '
                       f'fill="currentColor" opacity=".55" text-anchor="middle">'
                       f'{gx:g}</text>')
    for gy in (0, 1, 2, 3, 4):
        out.append(f'<line x1="{PL}" y1="{py(gy):.1f}" x2="{PL + pw}" y2="{py(gy):.1f}" '
                   'stroke="rgba(128,128,128,.16)"/>')
        out.append(f'<text x="{PL - 7}" y="{py(gy) + 3.5:.1f}" font-size="10" '
                   'fill="currentColor" opacity=".55" text-anchor="end">'
                   f'{gy:g}</text>')
    out.append(f'<line x1="{PL}" y1="{py(4):.1f}" x2="{PL + pw}" y2="{py(4):.1f}" '
               'stroke="#dc2626" stroke-width="1.2" stroke-dasharray="6 4" opacity=".8"/>')
    out.append(f'<text x="{PL + pw - 2}" y="{py(4) - 5:.1f}" font-size="10" fill="#dc2626" '
               'text-anchor="end">ATRX 4 = 過度延伸（硬刪）</text>')
    out.append(f'<text x="{PL + pw / 2:.1f}" y="{H - 3}" font-size="11" fill="currentColor" '
               'opacity=".75" text-anchor="middle">X = 距 21EMA（ATR 單位）</text>')

    def _free(x0, y0, x1, y1):
        if x1 > W - 2 or x0 < 2 or y0 < 2 or y1 > H - 2:
            return False
        for a0, b0, a1, b1 in placed:
            if not (x1 < a0 - 1 or x0 > a1 + 1 or y1 < b0 - 1 or y0 > b1 + 1):
                return False
        return True

    for t, x, y, c in sorted(pts, key=lambda z: (z[1], z[2])):
        cx = px(max(xmin, min(xmax, x)))
        cy = py(max(ymin, min(ymax, y)))
        out.append(f'<a href="https://www.tradingview.com/chart/?symbol={_esc(t)}" '
                   'target="_blank" rel="noopener"><title>'
                   f'{_esc(t)}｜X {x:.2f}｜Y {y:.2f}</title>'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.4" fill="{c}" '
                   'fill-opacity=".95" style="cursor:pointer"/></a>')
        w = len(t) * 5.3 + 3
        cand = [(cx + 6, cy - 13, cx + 6 + w, cy - 4),
                (cx - 6 - w, cy - 13, cx - 6, cy - 4),
                (cx + 6, cy + 3, cx + 6 + w, cy + 12),
                (cx - 6 - w, cy + 3, cx - 6, cy + 12),
                (cx - w / 2, cy - 21, cx + w / 2, cy - 13),
                (cx - w / 2, cy + 10, cx + w / 2, cy + 18)]
        hit = next(((x0, y0, x1, y1) for (x0, y0, x1, y1) in cand
                    if _free(x0, y0, x1, y1)), None)
        lead = False
        if hit is None:
            for rad in (20, 30, 42, 56, 70):
                for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1)):
                    bx = cx + ax * rad + (6 if ax >= 0 else -6 - w)
                    by = cy + ay * rad - 8
                    if _free(bx, by, bx + w, by + 8):
                        hit, lead = (bx, by, bx + w, by + 8), True
                        break
                if hit:
                    break
        if hit is None:
            continue
        x0, y0, x1, y1 = hit
        placed.append((x0, y0, x1, y1))
        if lead:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x0:.1f}" '
                       f'y2="{(y0 + y1) / 2:.1f}" stroke="currentColor" '
                       'stroke-opacity=".22" stroke-width=".6"/>')
        out.append(f'<a href="https://www.tradingview.com/chart/?symbol={_esc(t)}" '
                   'target="_blank" rel="noopener">'
                   f'<text x="{x0:.1f}" y="{y1 - 2:.1f}" font-size="9.5" '
                   f'font-weight="600" fill="currentColor" opacity=".82">'
                   f'{_esc(t)}</text></a>')
    out.append('</svg>')

    n_box = sum(1 for _t, x, y, _c in pts if 0 <= x <= 2 and 0 <= y <= 4)
    return ('<div class="lm-live"><h3>今日位置圖（RS ≥ 90｜'
            f'{len(pts)} 隻｜框內 {n_box}｜已隱藏 C/D {hid}）</h3>'
            + "".join(out)
            + '<p class="crumb">綠框＝買入區（X 0–2、Y 0–4）；點色＝A+ 綠／A 橙／B 藍；'
              '紅虛線＝ATRX 4（過度延伸）。資料日 ' + _esc(as_of) +
              '｜唯讀研究用途，<b>非買入指令</b>；同 RS Daily Scan 同一條公式。</p></div>')
