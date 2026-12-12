"""breadth_env_panel.py — 大市 › Environment（DeepVue 風格，自建定義）。

資料：data/breadth_env.json（breadth_env2.py 產生，60 日逐日）
版面：判讀 → KPI tiles（9 格）→ Above 40D 走勢 → 最近 12 日表
池 = 本地 549 隻流動股，唔係全美股；頁面會註明，唔可以同 NEL 數字直接比。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "breadth_env.json")

CSS = """
.env-wrap{margin:0 0 4px;scroll-margin-top:70px}
.env-vd{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 10px}
.env-vd b{font-size:20px;font-weight:800}
.env-vd span{font-size:11px;opacity:.55}
.env-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
@media(max-width:760px){.env-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.env-m{background:rgba(148,163,184,.055);border:1px solid rgba(148,163,184,.12);border-radius:10px;padding:9px 10px}
.env-m .k{font-size:10px;letter-spacing:.03em;opacity:.55;font-weight:600;text-transform:uppercase}
.env-m .v{font-size:20px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1.15;margin-top:2px}
.env-m .u{font-size:10.5px;opacity:.6;font-variant-numeric:tabular-nums;margin-top:1px}
.env-up{color:#3ddc97}.env-dn{color:#ff6b6b}.env-n{color:#c9d3e0}
.env-chart{margin:12px 0 6px}
.env-chart svg{width:100%;height:132px;display:block}
.env-f{font-size:10px;opacity:.5;margin:2px 0 10px}
.env-tbl{width:100%;border-collapse:collapse;font-size:11px;font-variant-numeric:tabular-nums}
.env-tbl th{font-size:9.5px;font-weight:600;opacity:.5;text-align:right;padding:4px 6px;white-space:nowrap}
.env-tbl th:first-child,.env-tbl td:first-child{text-align:left}
.env-tbl td{text-align:right;padding:4px 6px;border-top:1px solid rgba(148,163,184,.1);white-space:nowrap}
.env-tbl tr:first-child td{font-weight:700}
"""


def _load():
    try:
        return json.load(io.open(DATA, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _tile(k, v, u="", cls="env-n"):
    return (f'<div class="env-m"><div class="k">{k}</div>'
            f'<div class="v {cls}">{v}</div><div class="u">{u}</div></div>')


def _pair(k, up, dn):
    tot = (up or 0) + (dn or 0)
    pct = (100.0 * (up or 0) / tot) if tot else 0
    return (f'<div class="env-m"><div class="k">{k}</div>'
            f'<div class="v"><span class="env-up">{up:,}</span>'
            f'<span style="opacity:.35;font-weight:600">/</span>'
            f'<span class="env-dn">{dn:,}</span></div>'
            f'<div class="u">升 / 跌　上升佔 {pct:.0f}%</div></div>')


def _spark(rows):
    pts = [(r["d"], r.get("above40")) for r in rows if r.get("above40") is not None]
    if len(pts) < 5:
        return ""
    W, H, PL, PR, PT, PB = 660, 132, 30, 8, 8, 18

    def X(i):
        return PL + i * (W - PL - PR) / max(1, len(pts) - 1)

    def Y(v):
        return PT + (100.0 - v) / 100.0 * (H - PT - PB)

    line = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts))
    area = f"{PL},{Y(0):.1f} " + line + f" {X(len(pts)-1):.1f},{Y(0):.1f}"
    last = pts[-1][1]
    col = "#3ddc97" if last >= 50 else "#ff6b6b"
    grid = "".join(
        f'<line x1="{PL}" y1="{Y(g):.1f}" x2="{W-PR}" y2="{Y(g):.1f}" stroke="#1c2430" stroke-width=".7"/>'
        f'<text x="{PL-5}" y="{Y(g)+3:.1f}" fill="#54637a" font-size="7" text-anchor="end">{g}</text>'
        for g in (0, 25, 50, 75, 100))
    ticks = "".join(
        f'<text x="{X(i):.1f}" y="{H-4}" fill="#54637a" font-size="7" text-anchor="middle">{pts[i][0][5:]}</text>'
        for i in (0, len(pts) // 3, 2 * len(pts) // 3, len(pts) - 1))
    return (f'<div class="env-chart"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">'
            f'{grid}'
            f'<line x1="{PL}" y1="{Y(50):.1f}" x2="{W-PR}" y2="{Y(50):.1f}" stroke="#f5c542" '
            f'stroke-width=".8" stroke-dasharray="4 4" opacity=".55"/>'
            f'<polygon points="{area}" fill="{col}" opacity=".09"/>'
            f'<polyline points="{line}" fill="none" stroke="{col}" stroke-width="1.6"/>'
            f'{ticks}</svg></div>')


def _table(rows, n=12):
    cols = [("d", "日期"), ("up4", "±4% 升"), ("dn4", "±4% 跌"),
            ("ratio5", "5D"), ("ratio10", "10D"), ("q_up", "季升"), ("q_dn", "季跌"),
            ("m_up", "月升"), ("m_dn", "月跌"), ("above40", ">40D")]
    head = "".join(f"<th>{h}</th>" for _, h in cols)
    body = []
    for r in list(reversed(rows))[:n]:
        cells = []
        for k, _ in cols:
            v = r.get(k)
            if k == "d":
                cells.append(f"<td>{v}</td>")
            elif k == "above40":
                c = "env-up" if (v or 0) >= 50 else "env-dn"
                cells.append(f'<td class="{c}">{v}%</td>')
            elif k in ("ratio5", "ratio10"):
                c = "env-up" if (v or 0) >= 1 else "env-dn"
                cells.append(f'<td class="{c}">{v if v is not None else "—"}</td>')
            else:
                cells.append(f"<td>{v if v is not None else '—'}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return ('<div class="nxt-hscroll"><table class="env-tbl"><thead><tr>'
            + head + "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>")


def html_block():
    d = _load()
    rows = d.get("rows") or []
    if not rows:
        return ""
    lr = rows[-1]
    a40 = lr.get("above40") or 0
    r5 = lr.get("ratio5")
    if a40 >= 55 and (r5 or 0) >= 1:
        verdict, vcol = "進攻", "#3ddc97"
    elif a40 <= 35 or (r5 is not None and r5 < 0.6):
        verdict, vcol = "防守 · 精兵", "#ff6b6b"
    else:
        verdict, vcol = "中性", "#f5c542"

    tiles = [
        _pair("Daily 4% moves", lr.get("up4"), lr.get("dn4")),
        _pair("Quarterly 25%", lr.get("q_up"), lr.get("q_dn")),
        _pair("34-session 13%", lr.get("s34_up"), lr.get("s34_dn")),
        _pair("Monthly 25%", lr.get("m_up"), lr.get("m_dn")),
        _pair("Monthly 50%", lr.get("m50_up"), lr.get("m50_dn")),
        _tile("5D ratio", f'{r5 if r5 is not None else "—"}×',
              "5 日升÷跌平均", "env-up" if (r5 or 0) >= 1 else "env-dn"),
        _tile("10D ratio", f'{lr.get("ratio10") if lr.get("ratio10") is not None else "—"}×',
              "10 日升÷跌平均", "env-up" if (lr.get("ratio10") or 0) >= 1 else "env-dn"),
        _tile("Above 40D", f"{a40}%", "站上 40 日 SMA 比例",
              "env-up" if a40 >= 50 else "env-dn"),
        _tile("SPX", f'{lr.get("spx", "—")}', f'{lr.get("spx_chg", 0):+.2f}%',
              "env-up" if (lr.get("spx_chg") or 0) >= 0 else "env-dn"),
    ]

    return (f'<style>{CSS}</style><div class="env-wrap">'
            f'<div class="env-vd"><b style="color:{vcol}">{verdict}</b>'
            f'<span>池 {d.get("pool", "—")} 隻流動股（自建，唔係全美股）｜'
            f'Above 40D {a40}%（前日 {lr.get("above40_prev", "—")}%）｜5D {r5}×</span></div>'
            f'<div class="env-grid">{"".join(tiles)}</div>'
            f'{_spark(rows)}'
            f'<p class="env-f">— Above 40D（60 日）｜虛線 50% 分界｜資料 {d.get("as_of", "—")}</p>'
            f'{_table(rows)}'
            f'<p class="env-f">自建定義：±4% 單日、±25%/63 日、±13%/34 日、±25% 與 ±50%/21 日；'
            f'ratio = 期內 up4 總和 ÷ dn4 總和；Above 40D = 收市 > 40 日 SMA。NEL 原公式未公開，數字唔可以直接比。</p>'
            f'</div>')


if __name__ == "__main__":
    h = html_block()
    print(f"kb={len(h)//1024} tiles={h.count('env-m')}")
