import io
import py_compile
import re

p = 'jsrs_panel.py'
s = io.open(p, encoding='utf-8').read()

# ---- 1) 顏色改用 class（解決淺色主題字睇唔到）----
start = s.index('def _pct_cell(')
end = s.index('def _hist(')
s = s[:start] + '''def _pct_cell(v):
    if v is None:
        return '<td class="n">—</td>'
    lvl = min(int(abs(v) / 8 * 5) + 1, 6)
    cls = f"p{'u' if v >= 0 else 'd'}{lvl}"
    return f'<td class="{cls}">{v:+.1f}%</td>'


def _score_cell(v):
    if v is None:
        return '<td class="n">—</td>'
    cls = "sc-hi" if v >= 60 else ("sc-lo" if v < 40 else "sc-mid")
    return f'<td class="{cls}">{v:.1f}%</td>'


''' + s[end:]

# ---- 2) 1M Chart 改為 SVG 分叉柱（似原圖：中線上下對稱）----
hs = s.index('def _hist(')
he = s.index('def html_block():')
s = s[:hs] + '''def _hist(vals):
    """21 日相對回報，中線上下分叉柱（同原圖一致）。"""
    if not vals:
        return '<td class="n">—</td>'
    W, H, mid, step = 66, 16, 8.0, 3.1
    bars = []
    for i, v in enumerate(vals[-21:]):
        h = min(abs(v) * 2.4, 7.2)
        x = i * step + 0.6
        if v >= 0:
            bars.append(f'<rect x="{x:.1f}" y="{mid-h:.1f}" width="1.9" height="{h:.1f}" fill="#22c55e"/>')
        else:
            bars.append(f'<rect x="{x:.1f}" y="{mid:.1f}" width="1.9" height="{h:.1f}" fill="#ef4444"/>')
    return (f'<td class="hc"><svg class="jrsv" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<line x1="0" y1="{mid}" x2="{W}" y2="{mid}" stroke="currentColor" stroke-opacity=".25" '
            f'stroke-width=".6"/>{"".join(bars)}</svg></td>')


''' + s[he:]

# ---- 3) CSS：強度 class + 淺色主題覆寫 ----
css_old = """.jrs td.n{{color:#3f4c5e}}
.jrs td.hc{{width:92px}}
.jrs .hh{{display:inline-flex;align-items:center;gap:.7px;height:12px}}
.jrs .hh i{{width:2.2px;border-radius:1px;display:block}}"""
u = "\n".join(f'.jrs td.pu{i}{{background:rgba(34,197,94,{0.10+i*0.075:.2f});color:#e8fbef}}' for i in range(1, 7))
d = "\n".join(f'.jrs td.pd{i}{{background:rgba(239,68,68,{0.10+i*0.075:.2f});color:#fdeaea}}' for i in range(1, 7))
u_l = "\n".join(f'html[data-theme="light"] .jrs td.pu{i}{{background:rgba(34,197,94,{0.06+i*0.055:.2f});color:#14532d}}' for i in range(1, 7))
d_l = "\n".join(f'html[data-theme="light"] .jrs td.pd{i}{{background:rgba(239,68,68,{0.06+i*0.055:.2f});color:#7f1d1d}}' for i in range(1, 7))

css_new = """.jrs td.n{{color:#3f4c5e}}
.jrs td.hc{{width:70px}}
.jrs svg.jrsv{{display:block;color:#94a3b8}}
.jrs td.sc-hi{{color:#22c55e;font-weight:600}}
.jrs td.sc-mid{{color:#94a3b8;font-weight:600}}
.jrs td.sc-lo{{color:#ef4444;font-weight:600}}
""" + u + "\n" + d + """
html[data-theme="light"] .jrs td.sc-hi{{color:#15803d}}
html[data-theme="light"] .jrs td.sc-mid{{color:#475569}}
html[data-theme="light"] .jrs td.sc-lo{{color:#b91c1c}}
html[data-theme="light"] .jrs td.n{{color:#94a3b8}}
""" + u_l + "\n" + d_l

s = s.replace(css_old, css_new, 1)
io.open(p, 'w', encoding='utf-8').write(s)
py_compile.compile(p, doraise=True)

import importlib
import jsrs_panel as jp
importlib.reload(jp)
h = jp.html_block()
print('classes:', h.count('class="pu'), h.count('class="pd'), '| svg:', h.count('jrsv'), '| keeppct:', 'style="background:' not in h)
