# -*- coding: utf-8 -*-
"""movers_page.py — Top Movers 頁（Desmond 2026-12-06）

每隻當日最大升幅股 + 佢嘅 catalyst（Yahoo Finance RSS）。
同時用 Scanner 同一把尺標 RS／EXT／距52高／A+，令你一眼睇到
「升得多」同「係 leader」係兩件唔同嘅事。

只讀 data/movers.json（movers.py 產生），唔上網。
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "movers.json")

CSS = """
.mv-note{opacity:.6;font-size:11.5px;margin:0 0 10px}
.mv-tbl{width:100%;border-collapse:collapse;font-size:12px}
.mv-tbl th{position:sticky;top:0;background:var(--bg,#0b1220);text-align:left;
 padding:7px 8px;font-weight:600;border-bottom:1px solid rgba(148,163,184,.28);white-space:nowrap}
.mv-tbl td{padding:7px 8px;border-bottom:1px solid rgba(148,163,184,.12);vertical-align:top}
.mv-v{font-variant-numeric:tabular-nums;white-space:nowrap}
.mv-up{color:#16a34a;font-weight:700}
.mv-tk{font-weight:800}
.mv-nm{opacity:.55;font-size:11.5px;display:block}
.mv-ind{opacity:.45;font-size:11px;display:block;margin-top:1px}
.mv-etf{font-size:10.5px;padding:1px 5px;border-radius:99px;background:rgba(239,68,68,.18);color:#ef4444}
.mv-ap{color:inherit;font-weight:800}
.mv-no{opacity:1;color:inherit}
.mv-cat{max-width:520px;line-height:1.5}
.mv-cat b{font-weight:600}
.mv-cat .src{opacity:.5;font-size:11px}
.mv-cat a{color:inherit;text-decoration:none;border-bottom:1px dotted rgba(148,163,184,.5)}
.mv-cat ul{margin:0;padding-left:14px}
.mv-cat li{margin:0 0 3px}
@media(max-width:700px){
  .mv-tbl thead{display:none}
  .mv-tbl, .mv-tbl tbody, .mv-tbl tr, .mv-tbl td{display:block;width:auto}
  .mv-tbl tr{border:1px solid rgba(148,163,184,.25);border-radius:9px;
    margin:0 0 8px;padding:8px 10px}
  .mv-tbl td{border:0;padding:1px 0}
  /* 數字排成一行，唔好逐個獨佔一行 */
  .mv-tbl td.mv-v{display:inline-block;margin:2px 10px 0 0}
  .mv-tbl td[data-l="判定"]{display:inline-block;margin-top:2px}
  /* 新聞標題一定要斷行，唔可以切走 */
  .mv-cat li, .mv-cat a{overflow-wrap:anywhere;word-break:break-word}
  .mv-tbl td[data-l]:not([data-l="Catalyst"])::before{content:attr(data-l) " ";
    opacity:.5;font-size:11px}
  .mv-tbl td.mv-cat{margin-top:4px;max-width:none;width:auto}
  /* 一定要夾死寬度：卡片 overflow hidden + 全部子元素 max-width 100% */
  .mv-tbl tr{overflow:hidden}
  .mv-cat, .mv-cat ul, .mv-cat li, .mv-cat a{max-width:100%;white-space:normal;
    overflow-wrap:anywhere;word-break:break-word}
  .mv-cat ul{padding-left:15px}
}
"""


def _load():
    try:
        return json.load(io.open(SRC, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _verdict(r):
    """一句講清楚點解唔係 A+（唔用 — 咁含糊）。"""
    if r.get("aplus"):
        return '<span class="mv-ap">A+</span>'
    if r.get("etf"):
        return '<span class="mv-no">ETF</span>'
    rs, ext, d52 = r.get("rs"), r.get("ext"), r.get("d52")
    if rs is None:
        return '<span class="mv-no">唔喺池</span>'
    if d52 is not None and d52 < -30:
        return '<span class="mv-no">距高位遠</span>'
    if ext is not None and ext > 4:
        return '<span class="mv-no">過熱</span>'
    if rs < 90:
        return f'<span class="mv-no">RS 未夠</span>'
    return '<span class="mv-no">未收縮</span>'


def _n(v, d=1):
    return "—" if v is None else f"{v:.{d}f}"


def build():
    d = _load()
    rows = d.get("rows") or []
    title = "Top Movers"
    if not rows:
        return title, ('<h2>Top Movers</h2><p class="mv-note">'
                       '— 未有數據（movers.py 未跑過）。唔會當 0。</p>'), base_payload()
    body = [f'<style>{CSS}</style>', '<h2>Top Movers <small>當日升幅 + catalyst</small></h2>',
            f'<p class="mv-note">{d.get("rule","")}｜{d.get("n",0)} 隻｜'
            f'資料 {d.get("generated","")}　'
            'RS／EXT／距52高 用 Scanner 同一把尺；<b>A+</b> = RS≥90、EXT 0–4、距52高 ≥−10、TIGHT ≥45。'
            '「升得多」唔等於「係 leader」——睇 A+ 一欄。</p>',
            '<div class="hscroll"><table class="mv-tbl"><thead><tr>'
            '<th>#</th><th>代號／行業</th><th>1D%</th><th>成交額</th><th>RS</th>'
            '<th>EXT</th><th>距52高</th><th>判定</th><th>Catalyst</th>'
            '</tr></thead><tbody>']
    for i, r in enumerate(rows, 1):
        etf = '<span class="mv-etf">ETF</span>' if r.get("etf") else ""
        ap = _verdict(r)
        news = r.get("news") or []
        if news:
            items = "".join(
                f'<li><a href="{n.get("link","")}" target="_blank" rel="noopener">'
                f'{n.get("title_zh") or n.get("title","")}</a> <span class="src">{n.get("at","")}</span></li>'
                for n in news)
            cat = f"<ul>{items}</ul>"
        else:
            cat = '<span class="mv-no">（Yahoo RSS 冇相關新聞）</span>'
        body.append(
            f'<tr><td class="mv-v">{i}</td>'
            f'<td><span class="mv-tk">{r["t"]}</span> {etf}'
            f'<span class="mv-nm">{r.get("name","")}</span>'
            f'<span class="mv-ind">{r.get("industry") or r.get("sector") or "—"}</span></td>'
            f'<td class="mv-v mv-up">+{_n(r.get("chg"),2)}%</td>'
            f'<td class="mv-v">${r.get("dvol_m",0)}M</td>'
            f'<td class="mv-v" data-l="RS">{_n(r.get("rs"),0)}</td>'
            f'<td class="mv-v" data-l="EXT">{_n(r.get("ext"),2)}</td>'
            f'<td class="mv-v" data-l="距52高">{_n(r.get("d52"),1)}</td>'
            f'<td data-l="判定">{ap}</td>'
            f'<td class="mv-cat" data-l="Catalyst">{cat}</td></tr>')
    body.append("</tbody></table></div>")
    return title, "".join(body), base_payload()


def base_payload():
    return {"kind": "movers", "note": "Top Movers + catalyst（movers.py）"}


if __name__ == "__main__":
    t, b, _ = build()
    print(t, len(b))
