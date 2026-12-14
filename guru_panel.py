"""guru_panel.py — FOCUS › Guru 子分頁：九個 Guru 掃描 9 欄卡（自建近似）。"""
from __future__ import annotations

import html
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "guru_scans.json")

CSS = """
.guru-wrap{margin-top:8px}
.guru-grid{display:grid;grid-template-columns:repeat(9,minmax(150px,1fr));gap:6px;overflow-x:auto;padding-bottom:6px}
.guru-col{background:#0a0e14;border:1px solid #1c2430;border-radius:6px;overflow:hidden}
.guru-hd{background:#e8b923;color:#111;font-weight:800;font-size:10.5px;padding:5px 7px;display:flex;justify-content:space-between;align-items:center}
.guru-hd b{font-weight:800}
.guru-list{display:flex;flex-direction:column}
.guru-it{display:flex;justify-content:space-between;align-items:center;gap:5px;padding:4px 7px;
 border-top:1px solid #141c27;text-decoration:none;font-size:11px;color:#dbe4ef}
.guru-it:hover{background:#101823}
.guru-tk{font-weight:700;letter-spacing:.02em;color:#e8eef6}
.guru-chg{font-variant-numeric:tabular-nums;font-size:10px;font-weight:700}
.guru-up{color:#3ddc97}.guru-dn{color:#ff6b6b}
.guru-bd{display:flex;gap:3px}
.guru-bd span{font-size:7.5px;border:1px solid #2a3646;border-radius:3px;padding:1px 3px;color:#8fa1b6;
 font-variant-numeric:tabular-nums}
.guru-note{font-size:10px;opacity:.55;margin:8px 0 0;line-height:1.5}
@media(max-width:760px){.guru-grid{grid-template-columns:repeat(9,minmax(132px,1fr))}}
"""


def html_block():
    try:
        d = json.load(io.open(DATA, encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        return f'<p class="guru-note">Guru 掃描未載入：{type(e).__name__}</p>'
    cols = []
    for b in d.get("buckets") or []:
        rows = []
        for r in b.get("items") or []:
            ch = r.get("chg")
            cls = "guru-up" if (ch or 0) >= 0 else "guru-dn"
            chs = f"{ch:+.1f}%" if ch is not None else "—"
            ext = r.get("ext")
            rs = r.get("rs")
            st = (r.get("stage") or "")[:3]
            bd = (f'<span>{ext:+.1f}</span>' if ext is not None else "")
            bd += f"<span>{int(rs)}</span>" if rs is not None else ""
            if st:
                bd += f"<span>{html.escape(st)}</span>"
            rows.append(f'<a class="guru-it" href="https://www.tradingview.com/chart/?symbol={r["t"]}" '
                        f'target="_blank" rel="noopener"><span><span class="guru-tk">{html.escape(r["t"])}</span> '
                        f'<span class="guru-chg {cls}">{chs}</span></span>'
                        f'<span class="guru-bd">{bd}</span></a>')
        if not rows:
            rows.append('<div class="guru-it" style="opacity:.5">— 今日冇</div>')
        cols.append(f'<div class="guru-col"><div class="guru-hd"><span>{html.escape(b["name"])}</span>'
                    f'<b>{b.get("n", 0)}</b></div><div class="guru-list">{"".join(rows)}</div></div>')
    return (f'<style>{CSS}</style><div class="guru-wrap">'
            f'<div class="guru-grid">{"".join(cols)}</div>'
            f'<p class="guru-note">自建近似掃描（池 {d.get("pool", "—")} 隻流動股，{d.get("as_of", "—")}）：'
            f'Qullamaggie／Minervini／Stockbee 9M・4% Daily・20% Weekly／O\'Neil CANSLIM／'
            f'Liquid Growth (TML)／97 Club／Highest Volume。門檻跟公開原則近似，'
            f'並非原作者官方掃描；徽章 = EXT（距 50MA ATR）／RS／Stage。</p></div>')
